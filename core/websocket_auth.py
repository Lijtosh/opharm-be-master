import json
import logging
from channels.middleware import BaseMiddleware
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ObjectDoesNotExist
from .models import CheckoutSession

logger = logging.getLogger(__name__)


class WebSocketAuthMiddleware(BaseMiddleware):
    """
    Custom WebSocket authentication middleware.
    
    Validates checkout session IDs for WebSocket connections.
    Simplified version that focuses on session validation.
    """
    
    async def __call__(self, scope, receive, send):
        # Extract checkout session ID from URL
        checkout_session_id = None
        if 'url_route' in scope and 'kwargs' in scope['url_route']:
            checkout_session_id = scope['url_route']['kwargs'].get('checkout_session_id')
        
        if not checkout_session_id:
            logger.warning("WebSocket connection attempt without checkout_session_id")
            scope['user'] = AnonymousUser()
            return await super().__call__(scope, receive, send)
        
        # Validate checkout session
        checkout_session = await self.get_checkout_session(checkout_session_id)
        if not checkout_session:
            logger.warning(f"WebSocket connection attempt with invalid checkout_session_id: {checkout_session_id}")
            scope['user'] = AnonymousUser()
            return await super().__call__(scope, receive, send)
        
        # Check if session is expired
        if checkout_session.is_expired:
            logger.warning(f"WebSocket connection attempt with expired checkout session: {checkout_session_id}")
            scope['user'] = AnonymousUser()
            return await super().__call__(scope, receive, send)
        
        # For WebSocket connections, we allow anonymous users if they have a valid checkout session
        scope['user'] = AnonymousUser()
        
        # Store checkout session in scope for consumer access
        scope['checkout_session'] = checkout_session
        
        logger.info(f"WebSocket connection authenticated for checkout session: {checkout_session_id}")
        return await super().__call__(scope, receive, send)
    
    @database_sync_to_async
    def get_checkout_session(self, checkout_session_id):
        """Get checkout session from database"""
        try:
            return CheckoutSession.objects.get(id=checkout_session_id)
        except ObjectDoesNotExist:
            return None 
