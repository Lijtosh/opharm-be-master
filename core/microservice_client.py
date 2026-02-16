import requests
import os
import json
import hmac
import hashlib
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import time
from functools import wraps

logger = logging.getLogger(__name__)


class PaymentGatewayError(Exception):
    """Custom exception for payment gateway errors"""
    pass


def handle_payment_errors(response: Dict[str, Any]) -> str:
    """
    Handle payment errors and return user-friendly messages
    
    Args:
        response: Error response from payment gateway
        
    Returns:
        str: User-friendly error message
    """
    error_messages = {
        'user_not_found': 'Customer not found in our system',
        'wallet_not_found': 'Customer wallet not found',
        'insufficient_balance': 'Insufficient wallet balance',
        'missing_phone': 'Phone number required for M-Pesa payment',
        'invalid_payment_method': 'Unsupported payment method',
        'payment_failed': 'Payment processing failed',
        'payment_processing_error': 'Payment processing failed',
        'invalid_amount': 'Amount must be a positive number',
        'transaction_not_found': 'Transaction not found',
        'internal_error': 'An internal error occurred'
    }

    error_type = response.get('error')
    default_message = response.get('message', 'Unknown error')

    user_message = error_messages.get(error_type, default_message)

    # Log error for debugging
    logger.error(f"Payment error: {error_type} - {default_message}")

    # Return user-friendly message
    return user_message


class MicroservicePaymentClient:
    """
    Microservice client for consuming the Ohospital Payment Gateway API
    Follows the integration guide specifications
    """
    
    def __init__(self, api_key: Optional[str] = None, webhook_secret: Optional[str] = None, base_url: Optional[str] = None):
        """
        Initialize the payment gateway client
        
        Args:
            api_key: Payment gateway API key (from environment if not provided)
            webhook_secret: Webhook secret for signature verification (from environment if not provided)
            base_url: Payment gateway base URL (from environment if not provided)
        """
        self.api_key = api_key or os.getenv('OPAY_API_KEY')
        self.webhook_secret = webhook_secret or os.getenv('OPAY_WEBHOOK_SECRET')
        self.base_url = base_url or os.getenv('OPAY_BASE_URL', 'https://payment-gateway.com')
        
        if not self.api_key:
            raise ValueError("API key is required. Set OPAY_API_KEY environment variable or pass api_key parameter.")
        
        if not self.webhook_secret:
            logger.warning("Webhook secret not provided. Webhook signature verification will be disabled.")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests"""
        return {
            'X-API-Key': self.api_key,
            'Content-Type': 'application/json'
        }
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make HTTP request to payment gateway
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request data for POST requests
            
        Returns:
            dict: Response data
            
        Raises:
            PaymentGatewayError: If request fails
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        
        try:
            logger.debug(f"Making {method} request to {url}")
            if data:
                logger.debug(f"Request data: {json.dumps(data, indent=2)}")
            
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=data if data else None,
                timeout=30
            )
            
            logger.debug(f"Response status: {response.status_code}")
            logger.debug(f"Response headers: {dict(response.headers)}")
            
            # Try to parse JSON response
            try:
                response_data = response.json()
            except json.JSONDecodeError:
                response_data = {'error': 'Invalid JSON response', 'raw_response': response.text}
            
            logger.debug(f"Response data: {json.dumps(response_data, indent=2)}")
            
            # Handle HTTP errors
            if response.status_code >= 400:
                user_message = handle_payment_errors(response_data)
                error_type = response_data.get('error', 'request_failed')
                raise PaymentGatewayError(f"{error_type}: {user_message}")
            
            return response_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise PaymentGatewayError(f"Request failed: {str(e)}")
    
    def process_payment(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a payment through the payment gateway
        
        Args:
            payment_data: Payment data according to integration guide
            
        Returns:
            dict: Payment processing result
            
        Example payment_data:
        {
            "amount": 5000.0,
            "currency": "KES",
            "external_reference": "order_123456",
            "customer_id": "cust_789",
            "payment_method": "wallet",
            "customer_phone": "254700000000",
            "customer_email": "customer@example.com",
            "description": "Payment for services",
            "metadata": {
                "order_id": "order_123456",
                "service_type": "consultation"
            }
        }
        """
        required_fields = ['amount', 'currency', 'external_reference', 'customer_id', 'payment_method']
        
        # Validate required fields
        for field in required_fields:
            if field not in payment_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate payment method
        valid_methods = ['wallet', 'mpesa', 'card']
        if payment_data['payment_method'] not in valid_methods:
            raise ValueError(f"Invalid payment_method. Must be one of: {valid_methods}")
        
        # Validate phone number for M-Pesa
        if payment_data['payment_method'] == 'mpesa':
            if 'customer_phone' not in payment_data:
                raise ValueError("customer_phone is required for M-Pesa payments")
        
        return self._make_request('POST', '/microservices/api/payment/process/', payment_data)
    
    def get_transaction_status(self, transaction_id: int) -> Dict[str, Any]:
        """
        Get transaction status from payment gateway
        
        Args:
            transaction_id: Transaction ID
            
        Returns:
            dict: Transaction status information
        """
        return self._make_request('GET', f'/microservices/api/transaction/{transaction_id}/status/')
    
    def get_transaction_history(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """
        Get transaction history from payment gateway
        
        Args:
            page: Page number (default: 1)
            page_size: Number of transactions per page (default: 10)
            
        Returns:
            dict: Transaction history with pagination
        """
        params = f'?page={page}&page_size={page_size}'
        return self._make_request('GET', f'/microservices/api/transactions/{params}')
    
    def verify_webhook_signature(self, payload: str, signature: str, timestamp: str) -> bool:
        """
        Verify webhook signature for security
        
        Args:
            payload: Raw webhook payload
            signature: Webhook signature from X-Signature header
            timestamp: Webhook timestamp from X-Timestamp header
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        if not self.webhook_secret:
            logger.warning("Webhook secret not configured. Skipping signature verification.")
            return True
        
        if not signature or not timestamp or not payload:
            logger.error("Missing required webhook verification data")
            return False
        
        # Create expected signature
        expected_signature = hmac.new(
            self.webhook_secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Compare signatures
        return hmac.compare_digest(signature, expected_signature)
    
    def health_check(self) -> bool:
        """
        Check payment gateway connectivity
        
        Returns:
            bool: True if gateway is accessible, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/health/", timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False


def retry_on_failure(max_retries: int = 3, delay: int = 1):
    """
    Decorator for retrying failed requests with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    sleep_time = delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"Request failed (attempt {attempt + 1}/{max_retries}), retrying in {sleep_time}s: {e}")
                    time.sleep(sleep_time)
            return None
        return wrapper
    return decorator


class PaymentService:
    """
    High-level payment service that uses the microservice client
    """
    
    def __init__(self):
        self.client = MicroservicePaymentClient()
    
    @retry_on_failure(max_retries=3, delay=1)
    def process_wallet_payment(self, order_id: str, amount: float, customer_phone: str, 
                              customer_email: str, customer_id: str, description: str = None) -> Dict[str, Any]:
        """
        Process wallet payment
        
        Args:
            order_id: Order reference ID
            amount: Payment amount
            customer_phone: Customer phone number
            customer_email: Customer email
            customer_id: Customer ID
            description: Payment description
            
        Returns:
            dict: Payment result
        """
        payment_data = {
            "amount": amount,
            "currency": "KES",
            "external_reference": order_id,
            "customer_id": customer_id,
            "payment_method": "wallet",
            "customer_phone": customer_phone,
            "customer_email": customer_email,
            "description": description or f"Payment for order {order_id}",
            "metadata": {
                "order_id": order_id,
                "service_type": "wallet_payment"
            }
        }
        
        result = self.client.process_payment(payment_data)
        
        # Log payment event
        log_payment_event('payment_initiated', {
            'external_reference': order_id,
            'amount': amount,
            'payment_method': 'wallet',
            'status': result.get('status', 'unknown')
        })
        
        return result
    
    @retry_on_failure(max_retries=3, delay=1)
    def process_mpesa_payment(self, order_id: str, amount: float, customer_phone: str,
                             customer_id: str, description: str = None) -> Dict[str, Any]:
        """
        Process M-Pesa payment
        
        Args:
            order_id: Order reference ID
            amount: Payment amount
            customer_phone: Customer phone number (required for M-Pesa)
            customer_id: Customer ID
            description: Payment description
            
        Returns:
            dict: Payment result
        """
        payment_data = {
            "amount": amount,
            "currency": "KES",
            "external_reference": order_id,
            "customer_id": customer_id,
            "payment_method": "mpesa",
            "customer_phone": customer_phone,
            "description": description or f"M-Pesa payment for order {order_id}",
            "metadata": {
                "order_id": order_id,
                "service_type": "mpesa_payment"
            }
        }
        
        result = self.client.process_payment(payment_data)
        
        # Log payment event
        log_payment_event('payment_initiated', {
            'external_reference': order_id,
            'amount': amount,
            'payment_method': 'mpesa',
            'status': result.get('status', 'unknown')
        })
        
        return result
    
    @retry_on_failure(max_retries=3, delay=1)
    def process_card_payment(self, order_id: str, amount: float, customer_email: str,
                            customer_id: str, description: str = None) -> Dict[str, Any]:
        """
        Process card payment
        
        Args:
            order_id: Order reference ID
            amount: Payment amount
            customer_email: Customer email
            customer_id: Customer ID
            description: Payment description
            
        Returns:
            dict: Payment result
        """
        payment_data = {
            "amount": amount,
            "currency": "KES",
            "external_reference": order_id,
            "customer_id": customer_id,
            "payment_method": "card",
            "customer_email": customer_email,
            "description": description or f"Card payment for order {order_id}",
            "metadata": {
                "order_id": order_id,
                "service_type": "card_payment"
            }
        }
        
        result = self.client.process_payment(payment_data)
        
        # Log payment event
        log_payment_event('payment_initiated', {
            'external_reference': order_id,
            'amount': amount,
            'payment_method': 'card',
            'status': result.get('status', 'unknown')
        })
        
        return result
    
    def handle_payment_response(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle payment response and determine next steps
        
        Args:
            response_data: Response from payment gateway
            
        Returns:
            dict: Processed response with action required
        """
        if response_data.get('status') == 'success':
            transaction_id = response_data['data']['transaction_id']
            payment_status = response_data['data']['payment_status']
            
            if payment_status == 'completed':
                # Immediate completion (wallet payments)
                return {
                    'status': 'completed',
                    'message': 'Payment completed successfully',
                    'transaction_id': transaction_id,
                    'external_reference': response_data['data'].get('external_reference', 'N/A'),
                    'action_required': 'none'
                }
            elif payment_status == 'processing':
                # Asynchronous processing (M-Pesa payments)
                return {
                    'status': 'processing',
                    'message': 'Payment is being processed',
                    'transaction_id': transaction_id,
                    'external_reference': response_data['data'].get('external_reference', 'N/A'),
                    'action_required': 'wait_for_webhook'
                }
            else:
                return {
                    'status': 'unknown',
                    'message': f'Unknown payment status: {payment_status}',
                    'transaction_id': transaction_id,
                    'action_required': 'check_status'
                }
        else:
            # Handle error
            error_message = response_data.get('message', 'Unknown error')
            return {
                'status': 'failed',
                'message': f'Payment failed: {error_message}',
                'error_code': response_data.get('error'),
                'action_required': 'retry_or_contact_support'
            }
    
    def handle_webhook_event(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle webhook events from payment gateway
        
        Args:
            webhook_data: Webhook payload
            
        Returns:
            dict: Processing result
        """
        event_type = webhook_data.get('event_type')
        external_reference = webhook_data.get('external_reference')
        
        if event_type == 'payment.completed':
            # Payment completed successfully
            amount = webhook_data.get('amount')
            payment_method = webhook_data.get('payment_method')
            
            logger.info(f"Payment completed: {external_reference} - {amount} KES via {payment_method}")
            
            return {
                'status': 'success',
                'action': 'update_order_status',
                'order_id': external_reference,
                'new_status': 'paid',
                'amount': amount,
                'payment_method': payment_method
            }
            
        elif event_type == 'payment.failed':
            # Payment failed
            error_message = webhook_data.get('error_message', 'Unknown error')
            
            logger.error(f"Payment failed: {external_reference} - {error_message}")
            
            return {
                'status': 'failed',
                'action': 'update_order_status',
                'order_id': external_reference,
                'new_status': 'failed',
                'error_message': error_message
            }
            
        else:
            logger.warning(f"Unknown webhook event type: {event_type}")
            return {
                'status': 'unknown',
                'action': 'log_only',
                'event_type': event_type
            }


# Convenience functions for easy usage
def create_payment_client(api_key: str = None, webhook_secret: str = None, base_url: str = None) -> MicroservicePaymentClient:
    """Create a payment gateway client instance"""
    return MicroservicePaymentClient(api_key, webhook_secret, base_url)


def log_payment_event(event_type: str, data: Dict[str, Any]) -> None:
    """
    Log payment events for monitoring
    
    Args:
        event_type: Type of payment event
        data: Payment data
    """
    log_data = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'external_reference': data.get('external_reference'),
        'amount': data.get('amount'),
        'payment_method': data.get('payment_method'),
        'status': data.get('status')
    }

    logger.info(f"Payment event: {json.dumps(log_data)}")


def create_payment_service() -> PaymentService:
    """Create a payment service instance"""
    return PaymentService()
