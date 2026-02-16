import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from .models import CheckoutSession, TenantSubscription
from .services import CheckoutSessionService

logger = logging.getLogger(__name__)


class SubscriptionCheckoutConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for subscription checkout status updates.
    
    Allows frontend clients to listen for real-time updates on checkout session status
    changes during the payment process.
    """
    
    async def connect(self):
        """Handle WebSocket connection"""
        # Get checkout session ID from URL parameters
        self.checkout_session_id = self.scope['url_route']['kwargs'].get('checkout_session_id')
        
        if not self.checkout_session_id:
            await self.close(code=4001, reason="Missing checkout_session_id")
            return
        
        # Join the room for this checkout session
        self.room_group_name = f'checkout_session_{self.checkout_session_id}'
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send initial status (will be fetched in receive method)
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'checkout_session_id': self.checkout_session_id,
            'message': 'WebSocket connection established'
        }))
        
        logger.info(f"WebSocket connected for checkout session: {self.checkout_session_id}")
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
        
        logger.info(f"WebSocket disconnected for checkout session: {getattr(self, 'checkout_session_id', 'unknown')}")
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'ping':
                # Handle ping for connection health check
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': timezone.now().isoformat()
                }))
            elif message_type == 'get_status':
                # Handle status request
                if self.checkout_session:
                    await self.send_status_update(self.checkout_session)
                else:
                    await self.send(text_data=json.dumps({
                        'type': 'error',
                        'message': 'Checkout session not found'
                    }))
            else:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': f'Unknown message type: {message_type}'
                }))
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format'
            }))
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {e}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Internal server error'
            }))
    
    async def checkout_status_update(self, event):
        """Handle checkout status updates from the channel layer"""
        await self.send(text_data=json.dumps({
            'type': 'status_update',
            'checkout_session_id': event['checkout_session_id'],
            'status': event['status'],
            'timestamp': event['timestamp'],
            'details': event.get('details', {}),
            'message': event.get('message', '')
        }))
    
    async def checkout_completed(self, event):
        """Handle checkout completion events"""
        await self.send(text_data=json.dumps({
            'type': 'checkout_completed',
            'checkout_session_id': event['checkout_session_id'],
            'subscription_id': event['subscription_id'],
            'tenant_id': event['tenant_id'],
            'amount': str(event['amount']),
            'currency': event['currency'],
            'timestamp': event['timestamp'],
            'details': event.get('details', {})
        }))
    
    async def checkout_failed(self, event):
        """Handle checkout failure events"""
        await self.send(text_data=json.dumps({
            'type': 'checkout_failed',
            'checkout_session_id': event['checkout_session_id'],
            'error_code': event.get('error_code'),
            'error_message': event.get('error_message'),
            'timestamp': event['timestamp']
        }))

    async def payment_status_update(self, event):
        """Handle payment status update events from payment gateway"""
        await self.send(text_data=json.dumps({
            'type': 'payment_status_update',
            'checkout_session_id': event['checkout_session_id'],
            'payment_status': event['payment_status'],
            'transaction_id': event.get('transaction_id'),
            'timestamp': event['timestamp'],
            'details': event.get('details', {}),
            'message': event.get('message', '')
        }))
    
    async def send_initial_status(self, checkout_session):
        """Send initial status when client connects"""
        await self.send(text_data=json.dumps({
            'type': 'initial_status',
            'checkout_session_id': checkout_session.checkout_session_id,
            'status': checkout_session.status,
            'action_type': checkout_session.action_type,
            'amount': str(checkout_session.amount),
            'currency': checkout_session.currency,
            'expires_at': checkout_session.expires_at.isoformat(),
            'created_at': checkout_session.created_at.isoformat(),
            'timestamp': timezone.now().isoformat()
        }))
    
    async def send_status_update(self, checkout_session):
        """Send status update to client"""
        await self.send(text_data=json.dumps({
            'type': 'status_update',
            'checkout_session_id': checkout_session.checkout_session_id,
            'status': checkout_session.status,
            'timestamp': timezone.now().isoformat(),
            'details': {
                'payment_intent_id': checkout_session.payment_intent_id,
                'external_reference': checkout_session.external_reference,
                'updated_at': checkout_session.updated_at.isoformat()
            }
        }))
    
    @database_sync_to_async
    def get_checkout_session(self, checkout_session_id):
        """Get checkout session from database"""
        try:
            return CheckoutSession.objects.get(checkout_session_id=checkout_session_id)
        except CheckoutSession.DoesNotExist:
            return None


class CheckoutSessionNotifier:
    """
    Utility class to send WebSocket notifications for checkout session updates.
    This can be used from other parts of the application to notify connected clients.
    """
    
    @staticmethod
    async def notify_status_update(checkout_session_id, status, details=None, message=None):
        """Notify clients about status update"""
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        await channel_layer.group_send(
            f'checkout_session_{checkout_session_id}',
            {
                'type': 'checkout_status_update',
                'checkout_session_id': checkout_session_id,
                'status': status,
                'timestamp': timezone.now().isoformat(),
                'details': details or {},
                'message': message or ''
            }
        )
    
    @staticmethod
    async def notify_completion(checkout_session_id, subscription_id, tenant_id, amount, currency, details=None):
        """Notify clients about successful completion"""
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        await channel_layer.group_send(
            f'checkout_session_{checkout_session_id}',
            {
                'type': 'checkout_completed',
                'checkout_session_id': checkout_session_id,
                'subscription_id': str(subscription_id),
                'tenant_id': str(tenant_id),
                'amount': str(amount),
                'currency': currency,
                'timestamp': timezone.now().isoformat(),
                'details': details or {}
            }
        )
    
    @staticmethod
    async def notify_failure(checkout_session_id, error_code=None, error_message=None):
        """Notify clients about failure"""
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        await channel_layer.group_send(
            f'checkout_session_{checkout_session_id}',
            {
                'type': 'checkout_failed',
                'checkout_session_id': checkout_session_id,
                'error_code': error_code,
                'error_message': error_message,
                'timestamp': timezone.now().isoformat()
            }
        )

    @staticmethod
    async def notify_payment_status_update(checkout_session_id, payment_status, details=None):
        """Notify clients about payment status update from payment gateway"""
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        await channel_layer.group_send(
            f'checkout_session_{checkout_session_id}',
            {
                'type': 'payment_status_update',
                'checkout_session_id': checkout_session_id,
                'payment_status': payment_status,
                'transaction_id': details.get('transaction_id') if details else None,
                'timestamp': timezone.now().isoformat(),
                'details': details or {},
                'message': f'Payment status updated to: {payment_status}'
            }
        )
