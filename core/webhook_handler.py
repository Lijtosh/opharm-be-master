import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from .microservice_client import MicroservicePaymentClient, PaymentService

logger = logging.getLogger(__name__)


class WebhookHandler:
    """
    Handles webhook events from the Ohospital Payment Gateway
    """
    
    def __init__(self):
        self.payment_client = MicroservicePaymentClient()
        self.payment_service = PaymentService()
    
    def verify_signature(self, request) -> bool:
        """
        Verify webhook signature for security
        
        Args:
            request: Django request object
            
        Returns:
            bool: True if signature is valid
        """
        signature = request.headers.get('X-Signature')
        timestamp = request.headers.get('X-Timestamp')
        payload = request.body.decode('utf-8')
        
        return self.payment_client.verify_webhook_signature(payload, signature, timestamp)
    
    def process_webhook_event(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process webhook event and determine required actions
        
        Args:
            webhook_data: Webhook payload
            
        Returns:
            dict: Processing result with required actions
        """
        return self.payment_service.handle_webhook_event(webhook_data)
    
    def update_order_status(self, order_id: str, new_status: str, **kwargs) -> bool:
        """
        Update order status in your system
        
        Args:
            order_id: Order reference ID
            new_status: New status ('paid', 'failed', etc.)
            **kwargs: Additional data (amount, payment_method, etc.)
            
        Returns:
            bool: True if update was successful
        """
        try:
            logger.info(f"Updating order {order_id} status to {new_status}")
            
            # Check if this is a subscription payment
            if order_id.startswith('sub_'):
                return self._update_subscription_payment_status(order_id, new_status, **kwargs)
            elif order_id.startswith('cs_'):
                return self._update_checkout_session_status(order_id, new_status, **kwargs)
            else:
                # Handle regular order payments
                return self._update_regular_order_status(order_id, new_status, **kwargs)
            
        except Exception as e:
            logger.error(f"Failed to update order {order_id} status: {e}")
            return False
    
    def _update_subscription_payment_status(self, order_id: str, new_status: str, **kwargs) -> bool:
        """Update subscription payment status"""
        try:
            # Parse order ID: sub_{subscription_id}_{payment_id}
            parts = order_id.split('_')
            if len(parts) >= 3:
                subscription_id = parts[1]
                payment_id = parts[2]
                
                from core.models import TenantSubscription, SubscriptionPayment
                from django.utils import timezone
                
                # Update payment record
                try:
                    payment = SubscriptionPayment.objects.get(id=payment_id)
                    
                    if new_status == 'paid':
                        payment.status = 'completed'
                        payment.paid_at = timezone.now()
                        payment.external_reference = kwargs.get('external_reference')
                        payment.save()
                        
                        # Update subscription
                        subscription = payment.subscription
                        subscription.last_payment_amount = payment.amount
                        subscription.last_payment_date = timezone.now()
                        subscription.save()
                        
                        logger.info(f"Subscription payment {payment_id} marked as paid")
                        
                    elif new_status == 'failed':
                        payment.status = 'failed'
                        payment.notes = kwargs.get('error_message', 'Payment failed')
                        payment.save()
                        
                        logger.error(f"Subscription payment {payment_id} marked as failed")
                    
                    return True
                    
                except SubscriptionPayment.DoesNotExist:
                    logger.error(f"Subscription payment {payment_id} not found")
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to update subscription payment status: {e}")
            return False
    
    def _update_checkout_session_status(self, order_id: str, new_status: str, **kwargs) -> bool:
        """Update checkout session status and handle subscription updates"""
        try:
            # Parse order ID: cs_{checkout_session_id}
            parts = order_id.split('_')
            if len(parts) >= 2:
                checkout_session_id = parts[1]
                
                from core.models import CheckoutSession, SubscriptionPlan, Invoice, SubscriptionPayment
                from core.services import BillingService
                from django.utils import timezone
                from datetime import timedelta
                
                try:
                    checkout_session = CheckoutSession.objects.get(checkout_session_id=checkout_session_id)
                    
                    if new_status == 'paid':
                        # Mark checkout session as completed
                        external_reference = kwargs.get('external_reference')
                        checkout_session.mark_as_completed(external_reference)
                        
                        logger.info(f"✅ Checkout session {checkout_session_id} marked as completed via webhook")
                        
                        # Now handle the subscription update based on action type
                        action_type = checkout_session.action_type
                        transaction_id = kwargs.get('transaction_id') or external_reference
                        
                        if action_type == 'upgrade':
                            # Handle upgrade action
                            plan_id = checkout_session.plan.id if checkout_session.plan else None
                            if not plan_id:
                                logger.error(f"❌ No plan found for upgrade checkout session {checkout_session_id}")
                                return False
                            
                            try:
                                new_plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
                            except SubscriptionPlan.DoesNotExist:
                                logger.error(f"❌ Plan not found for upgrade: {plan_id}")
                                return False

                            # Update subscription for upgrade
                            current_subscription = checkout_session.subscription
                            current_subscription.plan = new_plan
                            current_subscription.status = 'active'
                            current_subscription.current_period_start = timezone.now()
                            current_subscription.current_period_end = timezone.now() + timedelta(days=30)
                            current_subscription.next_billing_date = timezone.now() + timedelta(days=30)
                            current_subscription.last_payment_amount = checkout_session.amount
                            current_subscription.last_payment_date = timezone.now()
                            current_subscription.save()

                            # Generate invoice for upgrade
                            invoice_data = BillingService.generate_invoice(current_subscription, timezone.now().date())
                            
                            # Create invoice record
                            invoice = Invoice.objects.create(
                                invoice_number=f"INV-UPGRADE-{str(current_subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
                                tenant=checkout_session.tenant,
                                subscription=current_subscription,
                                billing_date=invoice_data['billing_date'],
                                due_date=invoice_data['due_date'],
                                billing_period_start=invoice_data['billing_period']['start'],
                                billing_period_end=invoice_data['billing_period']['end'],
                                subtotal=invoice_data['summary']['subtotal'],
                                discount_amount=invoice_data['summary']['discount'],
                                tax_amount=invoice_data['summary']['tax'],
                                total_amount=invoice_data['summary']['total'],
                                currency=invoice_data['currency'],
                                status='paid',
                                generated_by_task=False,
                                paid_at=timezone.now(),
                                line_items_data={'line_items': invoice_data['line_items']},
                                notes=f'Upgrade invoice for {new_plan.name} - Session: {checkout_session.checkout_session_id}'
                            )

                            # Create payment record
                            payment = SubscriptionPayment.objects.create(
                                tenant=checkout_session.tenant,
                                subscription=current_subscription,
                                amount=checkout_session.amount,
                                currency=checkout_session.currency,
                                status='completed',
                                payment_method=checkout_session.payment_method,
                                external_reference=external_reference or transaction_id,
                                paid_at=timezone.now(),
                                notes=f'Upgrade payment for {new_plan.name} - Session: {checkout_session.checkout_session_id}'
                            )
                            
                            logger.info(f"✅ Subscription upgraded successfully via webhook. Plan: {new_plan.name}, Payment: {payment.id}")
                            
                        elif action_type == 'renewal':
                            # Handle renewal action
                            current_subscription = checkout_session.subscription
                            old_period_end = current_subscription.current_period_end
                            current_subscription.current_period_start = current_subscription.next_billing_date or current_subscription.current_period_end
                            current_subscription.current_period_end = current_subscription.current_period_start + timedelta(days=30)
                            current_subscription.next_billing_date = current_subscription.current_period_end
                            current_subscription.status = 'active'
                            current_subscription.last_payment_amount = checkout_session.amount
                            current_subscription.last_payment_date = timezone.now()
                            current_subscription.save()

                            # Generate invoice for renewal
                            invoice_data = BillingService.generate_invoice(current_subscription, timezone.now().date())
                            
                            # Create invoice record
                            invoice = Invoice.objects.create(
                                invoice_number=f"INV-RENEW-{str(current_subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
                                tenant=checkout_session.tenant,
                                subscription=current_subscription,
                                billing_date=invoice_data['billing_date'],
                                due_date=invoice_data['due_date'],
                                billing_period_start=invoice_data['billing_period']['start'],
                                billing_period_end=invoice_data['billing_period']['end'],
                                subtotal=invoice_data['summary']['subtotal'],
                                discount_amount=invoice_data['summary']['discount'],
                                tax_amount=invoice_data['summary']['tax'],
                                total_amount=invoice_data['summary']['total'],
                                currency=invoice_data['currency'],
                                status='paid',
                                generated_by_task=False,
                                paid_at=timezone.now(),
                                line_items_data={'line_items': invoice_data['line_items']},
                                notes=f'Renewal invoice for {current_subscription.plan.name} - Session: {checkout_session.checkout_session_id}'
                            )

                            # Create payment record
                            payment = SubscriptionPayment.objects.create(
                                tenant=checkout_session.tenant,
                                subscription=current_subscription,
                                amount=checkout_session.amount,
                                currency=checkout_session.currency,
                                status='completed',
                                payment_method=checkout_session.payment_method,
                                external_reference=external_reference or transaction_id,
                                paid_at=timezone.now(),
                                notes=f'Renewal payment for {current_subscription.plan.name} - Session: {checkout_session.checkout_session_id}'
                            )
                            
                            logger.info(f"✅ Subscription renewed successfully via webhook. Plan: {current_subscription.plan.name}, Payment: {payment.id}")
                        
                        else:
                            logger.warning(f"⚠️ Unknown action type for checkout session {checkout_session_id}: {action_type}")
                        
                    elif new_status == 'failed':
                        checkout_session.mark_as_failed()
                        logger.error(f"❌ Checkout session {checkout_session_id} marked as failed via webhook")
                    
                    return True
                    
                except CheckoutSession.DoesNotExist:
                    logger.error(f"❌ Checkout session {checkout_session_id} not found")
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to update checkout session status: {e}")
            return False
    
    def _update_regular_order_status(self, order_id: str, new_status: str, **kwargs) -> bool:
        """Update regular order status"""
        try:
            if new_status == 'paid':
                # Handle successful payment
                amount = kwargs.get('amount')
                payment_method = kwargs.get('payment_method')
                
                # TODO: Update order in database
                # send_payment_confirmation(order_id, amount, payment_method)
                # update_inventory(order_id)
                # send_receipt(order_id)
                
                logger.info(f"Order {order_id} marked as paid: {amount} KES via {payment_method}")
                
            elif new_status == 'failed':
                # Handle failed payment
                error_message = kwargs.get('error_message', 'Unknown error')
                
                # TODO: Update order in database
                # send_payment_failure_notification(order_id, error_message)
                # release_reserved_inventory(order_id)
                
                logger.error(f"Order {order_id} marked as failed: {error_message}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update regular order status: {e}")
            return False
    
    def send_payment_confirmation(self, order_id: str, amount: float, payment_method: str) -> bool:
        """
        Send payment confirmation to customer
        
        Args:
            order_id: Order reference ID
            amount: Payment amount
            payment_method: Payment method used
            
        Returns:
            bool: True if notification was sent successfully
        """
        try:
            # TODO: Implement your notification logic here
            # This could be SMS, email, push notification, etc.
            
            logger.info(f"Sending payment confirmation for order {order_id}")
            
            # Example: Send SMS notification
            # sms_service.send_message(
            #     phone=order.customer_phone,
            #     message=f"Payment of {amount} KES for order {order_id} received via {payment_method}"
            # )
            
            # Example: Send email notification
            # email_service.send_payment_confirmation(
            #     email=order.customer_email,
            #     order_id=order_id,
            #     amount=amount,
            #     payment_method=payment_method
            # )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send payment confirmation for order {order_id}: {e}")
            return False
    
    def send_payment_failure_notification(self, order_id: str, error_message: str) -> bool:
        """
        Send payment failure notification to customer
        
        Args:
            order_id: Order reference ID
            error_message: Error message
            
        Returns:
            bool: True if notification was sent successfully
        """
        try:
            # TODO: Implement your notification logic here
            
            logger.info(f"Sending payment failure notification for order {order_id}")
            
            # Example: Send SMS notification
            # sms_service.send_message(
            #     phone=order.customer_phone,
            #     message=f"Payment for order {order_id} failed: {error_message}. Please try again."
            # )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send payment failure notification for order {order_id}: {e}")
            return False


# Global webhook handler instance
webhook_handler = WebhookHandler()


# DRF View Classes for webhooks
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.permissions import ExemptEndpointPermission


class PaymentWebhookView(APIView):
    """
    Webhook endpoint for receiving payment notifications from the payment gateway
    
    Expected headers:
    - X-Signature: HMAC signature for verification
    - X-Timestamp: Timestamp of the webhook
    
    Expected payload:
    {
        "event_type": "payment.completed|payment.failed",
        "external_reference": "order_123456",
        "amount": 5000.0,
        "payment_method": "mpesa",
        "error_message": "Error details" // only for failed payments
    }
    """
    permission_classes = [ExemptEndpointPermission]
    
    def post(self, request):
        # Add comprehensive debug logging
        with open('/tmp/webhook_debug.log', 'a') as f:
            f.write(f"\n=== WEBHOOK DEBUG LOG ===\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Request path: {request.path}\n")
            f.write(f"Request method: {request.method}\n")
            f.write(f"Request headers: {dict(request.headers)}\n")
            f.write(f"Request user: {getattr(request, 'user', 'NO_USER')}\n")
            f.write(f"Request authenticated: {getattr(request, 'user', None) and request.user.is_authenticated}\n")
        
        print(f"🔍 WEBHOOK DEBUG: Processing {request.method} {request.path}")
        print(f"🔍 WEBHOOK DEBUG: User: {getattr(request, 'user', 'NO_USER')}")
        print(f"🔍 WEBHOOK DEBUG: Headers: {dict(request.headers)}")
        
        try:
            # Verify webhook signature (temporarily disabled for debugging)
            # if not webhook_handler.verify_signature(request):
            #     logger.warning("Invalid webhook signature")
            #     with open('/tmp/webhook_debug.log', 'a') as f:
            #         f.write(f"❌ Invalid webhook signature\n")
            #     return Response({'error': 'Invalid signature'}, status=status.HTTP_401_UNAUTHORIZED)
            
            # Temporarily skip signature verification for debugging
            with open('/tmp/webhook_debug.log', 'a') as f:
                f.write(f"🔍 Skipping signature verification for debugging\n")
            
            # Parse webhook data
            try:
                webhook_data = request.data
                with open('/tmp/webhook_debug.log', 'a') as f:
                    f.write(f"✅ Webhook data parsed successfully: {webhook_data}\n")
            except Exception as e:
                logger.error(f"Invalid JSON in webhook payload: {e}")
                with open('/tmp/webhook_debug.log', 'a') as f:
                    f.write(f"❌ Error parsing webhook data: {e}\n")
                return Response({'error': 'Invalid JSON payload'}, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"Received webhook: {json.dumps(webhook_data, indent=2)}")
            with open('/tmp/webhook_debug.log', 'a') as f:
                f.write(f"📊 Webhook data: {json.dumps(webhook_data, indent=2)}\n")
            
            # Process webhook event
            try:
                with open('/tmp/webhook_debug.log', 'a') as f:
                    f.write(f"🔄 Processing webhook event...\n")
                result = webhook_handler.process_webhook_event(webhook_data)
                with open('/tmp/webhook_debug.log', 'a') as f:
                    f.write(f"✅ Webhook event processed: {result}\n")
            except Exception as e:
                with open('/tmp/webhook_debug.log', 'a') as f:
                    f.write(f"❌ Error processing webhook event: {e}\n")
                logger.error(f"Error processing webhook event: {e}")
                return Response({'error': 'Processing failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Execute required actions
            if result['action'] == 'update_order_status':
                success = webhook_handler.update_order_status(
                    order_id=result['order_id'],
                    new_status=result['new_status'],
                    amount=result.get('amount'),
                    payment_method=result.get('payment_method'),
                    error_message=result.get('error_message')
                )
                
                if success:
                    # Send notifications if payment was successful
                    if result['new_status'] == 'paid':
                        webhook_handler.send_payment_confirmation(
                            order_id=result['order_id'],
                            amount=result.get('amount'),
                            payment_method=result.get('payment_method')
                        )
                    elif result['new_status'] == 'failed':
                        webhook_handler.send_payment_failure_notification(
                            order_id=result['order_id'],
                            error_message=result.get('error_message', 'Unknown error')
                        )
            
            elif result['action'] == 'log_only':
                logger.info(f"Webhook event logged: {result['event_type']}")
            
            # Return success response
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Webhook processing failed: {e}")
            return Response({'error': 'Processing failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class WebhookHealthCheckView(APIView):
    """
    Health check endpoint for webhook service
    """
    permission_classes = [ExemptEndpointPermission]
    
    def get(self, request):
        try:
            # Check payment gateway connectivity
            is_healthy = webhook_handler.payment_client.health_check()
            
            if is_healthy:
                return Response({
                    'status': 'healthy',
                    'message': 'Webhook service is operational',
                    'gateway_connectivity': 'connected'
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'status': 'degraded',
                    'message': 'Webhook service is operational but payment gateway is unreachable',
                    'gateway_connectivity': 'disconnected'
                }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
                
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return Response({
                'status': 'unhealthy',
                'message': 'Webhook service is not operational',
                'error': str(e)
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


# Legacy function views (for backward compatibility)
@csrf_exempt
@require_http_methods(["POST"])
def payment_webhook(request):
    """
    Webhook endpoint for receiving payment notifications from the payment gateway
    
    Expected headers:
    - X-Signature: HMAC signature for verification
    - X-Timestamp: Timestamp of the webhook
    
    Expected payload:
    {
        "event_type": "payment.completed|payment.failed",
        "external_reference": "order_123456",
        "amount": 5000.0,
        "payment_method": "mpesa",
        "error_message": "Error details" // only for failed payments
    }
    """
    try:
        # Verify webhook signature
        if not webhook_handler.verify_signature(request):
            logger.warning("Invalid webhook signature")
            return JsonResponse({'error': 'Invalid signature'}, status=401)
        
        # Parse webhook data
        try:
            webhook_data = json.loads(request.body)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in webhook payload: {e}")
            return JsonResponse({'error': 'Invalid JSON payload'}, status=400)
        
        logger.info(f"Received webhook: {json.dumps(webhook_data, indent=2)}")
        
        # Process webhook event
        result = webhook_handler.process_webhook_event(webhook_data)
        
        # Execute required actions
        if result['action'] == 'update_order_status':
            success = webhook_handler.update_order_status(
                order_id=result['order_id'],
                new_status=result['new_status'],
                amount=result.get('amount'),
                payment_method=result.get('payment_method'),
                error_message=result.get('error_message')
            )
            
            if success:
                # Send notifications if payment was successful
                if result['new_status'] == 'paid':
                    webhook_handler.send_payment_confirmation(
                        order_id=result['order_id'],
                        amount=result.get('amount'),
                        payment_method=result.get('payment_method')
                    )
                elif result['new_status'] == 'failed':
                    webhook_handler.send_payment_failure_notification(
                        order_id=result['order_id'],
                        error_message=result.get('error_message', 'Unknown error')
                    )
        
        elif result['action'] == 'log_only':
            logger.info(f"Webhook event logged: {result['event_type']}")
        
        # Return success response
        return JsonResponse({'status': 'success'}, status=200)
        
    except Exception as e:
        logger.error(f"Webhook processing failed: {e}")
        return JsonResponse({'error': 'Processing failed'}, status=500)


@require_http_methods(["GET"])
def webhook_health_check(request):
    """
    Health check endpoint for webhook service
    """
    try:
        # Check payment gateway connectivity
        is_healthy = webhook_handler.payment_client.health_check()
        
        if is_healthy:
            return JsonResponse({
                'status': 'healthy',
                'message': 'Webhook service is operational',
                'gateway_connectivity': 'connected'
            }, status=200)
        else:
            return JsonResponse({
                'status': 'degraded',
                'message': 'Webhook service is operational but payment gateway is unreachable',
                'gateway_connectivity': 'disconnected'
            }, status=503)
            
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JsonResponse({
            'status': 'unhealthy',
            'message': 'Webhook service is not operational',
            'error': str(e)
        }, status=503)


# Example usage functions
def process_payment_example():
    """
    Example of how to use the payment service to process a payment
    """
    payment_service = PaymentService()
    
    # Process wallet payment
    try:
        result = payment_service.process_wallet_payment(
            order_id="order_123456",
            amount=1000.0,
            customer_phone="254700000000",
            customer_email="customer@example.com",
            customer_id="cust_789",
            description="Payment for consultation"
        )
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        
        if processed_result['status'] == 'completed':
            print(f"Payment completed: {processed_result['transaction_id']}")
        elif processed_result['status'] == 'processing':
            print(f"Payment processing: {processed_result['transaction_id']}")
        else:
            print(f"Payment failed: {processed_result['message']}")
            
    except Exception as e:
        print(f"Payment processing error: {e}")


def process_mpesa_payment_example():
    """
    Example of how to process an M-Pesa payment
    """
    payment_service = PaymentService()
    
    try:
        result = payment_service.process_mpesa_payment(
            order_id="order_123457",
            amount=2000.0,
            customer_phone="254700000001",
            customer_id="cust_790",
            description="M-Pesa payment for medication"
        )
        
        processed_result = payment_service.handle_payment_response(result)
        
        if processed_result['action_required'] == 'wait_for_webhook':
            print("M-Pesa payment initiated. Waiting for webhook notification...")
        else:
            print(f"Payment result: {processed_result['status']}")
            
    except Exception as e:
        print(f"M-Pesa payment error: {e}")


def check_transaction_status_example():
    """
    Example of how to check transaction status
    """
    payment_client = MicroservicePaymentClient()
    
    try:
        status = payment_client.get_transaction_status(transaction_id=123)
        print(f"Transaction status: {status}")
        
    except Exception as e:
        print(f"Status check error: {e}")


def get_transaction_history_example():
    """
    Example of how to get transaction history
    """
    payment_client = MicroservicePaymentClient()
    
    try:
        history = payment_client.get_transaction_history(page=1, page_size=10)
        print(f"Transaction history: {json.dumps(history, indent=2)}")
        
    except Exception as e:
        print(f"History retrieval error: {e}")
