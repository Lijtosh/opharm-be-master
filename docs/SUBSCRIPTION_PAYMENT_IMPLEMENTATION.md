# Subscription Payment Implementation

This document describes the implementation of the subscription payment system for the Ohospital Pharmacy Management System.

## Overview

The subscription payment system allows merchants to pay platform subscription fees using multiple payment methods (wallet, M-Pesa, card) through an external payment service. The system **receives** webhook notifications from the external payment service to update payment statuses and provides comprehensive API endpoints for payment processing.

## Architecture

### Components

1. **SubscriptionPaymentService** - Core service for payment processing and communication with external service
2. **WebhookService** - Handles **incoming** webhook notifications from external payment service
3. **API Views** - REST API endpoints for payment operations
4. **Models** - Database models for payment tracking
5. **Settings** - Configuration for payment service and webhook security

### External Integration

- **Payment Service**: External service running on port 8005 (configurable) - handles actual payment processing
- **Webhook System**: **Receives** notifications from external payment service about payment status changes
- **Payment Methods**: Wallet, M-Pesa, Card payments (handled by external service)

## Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# Payment Service Configuration (external service)
SUBSCRIPTION_PAYMENT_SERVICE_URL=http://localhost:8005
SUBSCRIPTION_PAYMENT_SERVICE_TIMEOUT=30
PAYMENT_SERVICE_API_KEY=your_api_key
PAYMENT_SERVICE_API_SECRET=your_api_secret

# Webhook Security Configuration (for incoming webhooks)
WEBHOOK_SECRET_KEY=your-webhook-secret-key
```

## API Endpoints

### 1. Process Subscription Payment

**Endpoint**: `POST /api/v1/subscription-payments/process_payment/`

**Description**: Process subscription payment using wallet, M-Pesa, or card payment methods.

**Request Body**:

```json
{
  "subscription_id": "uuid",
  "amount": "5000.00",
  "payment_method": "wallet|mpesa|card",
  "phone_number": "254700123456", // Required for M-Pesa
  "description": "Optional payment description"
}
```

**Response**:

```json
{
  "status": "success",
  "message": "Payment processed successfully",
  "data": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "subscription_id": "sub_12345",
    "amount": "5000.00",
    "payment_method": "wallet",
    "remaining_balance": "15000.00"
  }
}
```

### 2. Get Payment History

**Endpoint**: `GET /api/v1/subscription-payments/history/`

**Description**: Retrieve subscription payment history with pagination and filtering.

**Query Parameters**:

- `page` (int): Page number (default: 1)
- `page_size` (int): Items per page, max 100 (default: 20)
- `status` (string): Filter by status (completed, pending, failed)
- `payment_method` (string): Filter by payment method (wallet, mpesa, card)
- `start_date` (string): Filter from date (YYYY-MM-DD)
- `end_date` (string): Filter to date (YYYY-MM-DD)

**Response**:

```json
{
  "status": "success",
  "message": "Payment history retrieved successfully",
  "data": {
    "payments": [...],
    "pagination": {...},
    "summary": {...}
  }
}
```

### 3. Calculate Fees

**Endpoint**: `GET /api/v1/subscription-payments/calculate_fees/`

**Description**: Calculate subscription fees for a given amount and payment method.

**Query Parameters**:

- `amount` (string): Base amount for fee calculation (required)
- `payment_method` (string): Payment method (default: wallet)

**Response**:

```json
{
  "status": "success",
  "message": "Fees calculated successfully",
  "data": {
    "base_amount": "5000.00",
    "payment_method": "mpesa",
    "fee_breakdown": {
      "platform_fee": "0.00",
      "mpesa_fee": "25.00",
      "total_fees": "25.00"
    },
    "total_amount": "5025.00",
    "currency": "KES"
  }
}
```

### 4. Webhook Endpoints

**Payment Webhook**: `POST /api/v1/payment-webhooks/receive_webhook/` - Receives notifications from external payment service

**Test Webhook**: `GET /api/v1/payment-webhooks/test/` - Test webhook endpoint

### 5. Webhook Configuration (Management Commands)

Webhook configuration is handled via Django management commands for security:

**Configure Webhook**: `python manage.py configure_webhook` - Configure webhook settings with external payment service

**Get Webhook Status**: `python manage.py webhook_status` - Get webhook status and settings

**Test Webhook**: `python manage.py test_webhook` - Test webhook configuration

## Services

### SubscriptionPaymentService

Main service for handling subscription payments:

````python
from core.services import SubscriptionPaymentService

# Initialize service
payment_service = SubscriptionPaymentService()

# Process payment
result = payment_service.process_subscription_payment(
    subscription_id="uuid",
    amount=Decimal("5000.00"),
    payment_method="mpesa",
    phone_number="254700123456",
    user=request.user
)

# Get payment history
history = payment_service.get_payment_history(
    user=request.user,
    page=1,
    page_size=20
)

# Calculate fees
fees = payment_service.calculate_fees(
    amount=Decimal("5000.00"),
    payment_method="mpesa"
)

# Configure webhook
webhook_result = payment_service.configure_webhook(
    webhook_url="https://your-domain.com/api/v1/payment-webhooks/receive_webhook/",
    webhook_secret="your-webhook-secret",
    webhook_enabled=True
)

# Get webhook settings
settings = payment_service.get_webhook_settings()

# Test webhook
test_result = payment_service.test_webhook()

# Get webhook status
status = payment_service.get_webhook_status()

### WebhookService

Service for handling incoming webhook notifications from external payment service:

```python
from core.services import WebhookService

# Verify webhook signature
is_valid = WebhookService.verify_webhook_signature(
    payload=request.body,
    signature=signature,
    secret_key=settings.WEBHOOK_SECRET_KEY
)

# Process incoming payment webhook
result = WebhookService.process_payment_webhook(payload)
````

## Models

### SubscriptionPayment

Database model for tracking subscription payments:

```python
class SubscriptionPayment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    subscription = models.ForeignKey(TenantSubscription, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='KES')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    payment_method = models.CharField(max_length=50)
    external_reference = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
```

## Webhook Configuration

### Configuring Webhooks with External Service

Webhook configuration is handled via Django management commands for security reasons. These commands should only be run by system administrators.

#### **1. Configure Webhook**

```bash
# Basic configuration
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --webhook-secret "your-webhook-secret-key"

# Configure and test
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --webhook-secret "your-webhook-secret-key" \
  --test

# Disable webhooks
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --disable
```

#### **2. Get Webhook Status**

```bash
# Basic status
python manage.py webhook_status

# Detailed status
python manage.py webhook_status --detailed
```

#### **3. Test Webhook Configuration**

```bash
# Basic test
python manage.py test_webhook

# Verbose test with detailed output
python manage.py test_webhook --verbose
```

## Webhook Handling

### Incoming Payment Webhooks

The system receives webhook notifications from the external payment service when payment status changes:

**Headers**:

```
Content-Type: application/json
X-Notification-Signature: <hmac-sha256-signature>
X-Notification-Timestamp: <unix-timestamp>
```

**Payment Completed Payload**:

```json
{
  "notification_type": "subscription_payment_completed",
  "timestamp": "2024-01-15T10:30:00Z",
  "payment": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "external_reference": "ext_ref_789",
    "amount": "5000.00",
    "currency": "KES",
    "status": "completed",
    "payment_method": "mpesa",
    "mpesa_receipt_number": "QK123456789"
  }
}
```

**Payment Failed Payload**:

```json
{
  "notification_type": "subscription_payment_failed",
  "timestamp": "2024-01-15T10:30:00Z",
  "payment": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "external_reference": "ext_ref_789",
    "amount": "5000.00",
    "currency": "KES",
    "status": "failed",
    "payment_method": "mpesa",
    "failure_reason": "Insufficient funds"
  }
}
```

### Signature Verification

Webhook signatures are verified using HMAC-SHA256:

```python
import hmac
import hashlib

def verify_signature(payload, signature, secret_key):
    expected = hmac.new(
        secret_key.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

## Error Handling

### PaymentServiceError

Custom exception for payment service errors:

```python
from core.services import PaymentServiceError

try:
    result = payment_service.process_subscription_payment(...)
except PaymentServiceError as e:
    # Handle payment service errors
    print(f"Payment error: {e}")
```

### WebhookError

Custom exception for webhook errors:

```python
from core.services import WebhookError

try:
    result = WebhookService.process_platform_webhook(payload)
except WebhookError as e:
    # Handle webhook errors
    print(f"Webhook error: {e}")
```

## Testing

Run the test script to verify the implementation:

```bash
python test_subscription_payment.py
```

The test script will:

- Verify settings configuration
- Test model creation
- Test service initialization
- Validate webhook handling

## Security Considerations

1. **API Authentication**: All endpoints require JWT authentication
2. **Webhook Signatures**: All webhooks are verified using HMAC signatures
3. **HTTPS**: All external communication should use HTTPS
4. **Rate Limiting**: Implement rate limiting for payment endpoints
5. **Input Validation**: All inputs are validated and sanitized

## Monitoring

### Logging

The system logs all payment operations and webhook processing:

```python
import logging
logger = logging.getLogger(__name__)

# Payment processing logs
logger.info(f"Payment processed: {transaction_id}")
logger.error(f"Payment failed: {error}")

# Webhook logs
logger.info(f"Webhook received: {notification_type}")
logger.error(f"Webhook processing failed: {error}")
```

### Health Checks

Monitor the following endpoints:

- Payment service connectivity
- Webhook delivery success rates
- Payment processing success rates

## Deployment

1. **Environment Setup**: Configure all required environment variables
2. **Database Migration**: Ensure all models are migrated
3. **Payment Service**: Ensure external payment service is running
4. **Webhook URLs**: Configure webhook endpoints in external systems
5. **SSL Certificates**: Install SSL certificates for HTTPS
6. **Monitoring**: Set up monitoring and alerting

## Troubleshooting

### Common Issues

1. **Payment Service Connection**: Check `SUBSCRIPTION_PAYMENT_SERVICE_URL` and network connectivity
2. **Webhook Failures**: Verify webhook URLs and signature verification
3. **Authentication Errors**: Check API keys and JWT tokens
4. **Database Errors**: Verify database connectivity and migrations

### Debug Mode

Enable debug logging for troubleshooting:

```python
import logging
logging.getLogger('core.services').setLevel(logging.DEBUG)
```

## Support

For issues related to:

- Payment processing: Check payment service logs
- Webhook delivery: Verify webhook configuration
- API errors: Review request/response logs
- Database issues: Check Django logs

## Future Enhancements

1. **Additional Payment Methods**: Support for more payment gateways
2. **Recurring Payments**: Automated subscription renewals
3. **Payment Analytics**: Detailed payment reporting and analytics
4. **Multi-currency Support**: Support for multiple currencies
5. **Payment Refunds**: Refund processing capabilities
