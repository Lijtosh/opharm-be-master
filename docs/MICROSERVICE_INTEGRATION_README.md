# Microservice Integration Implementation

This document describes the implementation of the microservice integration with the Ohospital Payment Gateway, following the specifications in `MICROSERVICE_INTEGRATION_GUIDE.md`.

## Overview

The microservice integration provides a complete client implementation for consuming the Ohospital Payment Gateway API. It includes:

- **Payment Gateway Client**: Low-level client for API communication
- **Payment Service**: High-level service for payment processing
- **Webhook Handler**: Secure webhook processing with signature verification
- **Error Handling**: Comprehensive error handling and retry logic
- **Testing**: Complete test suite for integration validation

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Your App      │    │ Payment Service  │    │ Payment Gateway │
│                 │    │                  │    │                 │
│ - Order Mgmt    │───▶│ - Wallet Payment │───▶│ - Process       │
│ - Inventory     │    │ - M-Pesa Payment │    │ - Status Check  │
│ - Notifications │    │ - Card Payment   │    │ - History       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Webhook Handler │    │ Retry Logic      │    │ Webhook Events  │
│                 │    │                  │    │                 │
│ - Signature     │    │ - Exponential    │    │ - Payment       │
│ - Event Process │    │   Backoff        │    │   Completed     │
│ - Status Update │    │ - Error Handling │    │ - Payment       │
└─────────────────┘    └──────────────────┘    │   Failed        │
                                               └─────────────────┘
```

## Files Structure

```
core/
├── microservice_client.py      # Payment gateway client
├── webhook_handler.py          # Webhook processing
└── urls.py                     # URL configuration

test_microservice_integration.py  # Integration tests
MICROSERVICE_INTEGRATION_README.md # This file
```

## Quick Start

### 1. Environment Setup

Set up your environment variables:

```bash
export OPAY_API_KEY="sk_live_your_api_key_here"
export OPAY_WEBHOOK_SECRET="whsec_your_webhook_secret_here"
export OPAY_BASE_URL="https://pay.ohospital.health"
```

### 2. Basic Usage

```python
from core.microservice_client import create_payment_service

# Create payment service
payment_service = create_payment_service()

# Process a wallet payment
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
    print("Payment completed successfully!")
elif processed_result['status'] == 'processing':
    print("Payment is being processed...")
else:
    print(f"Payment failed: {processed_result['message']}")
```

### 3. Webhook Setup

The webhook endpoint is automatically available at:

- **URL**: `/api/v1/webhooks/payments/`
- **Method**: POST
- **Headers**: Requires `X-Signature` and `X-Timestamp`

## API Reference

### PaymentService

High-level service for payment processing.

#### Methods

##### `process_wallet_payment(order_id, amount, customer_phone, customer_email, customer_id, description=None)`

Process a wallet payment.

**Parameters:**

- `order_id` (str): Order reference ID
- `amount` (float): Payment amount
- `customer_phone` (str): Customer phone number
- `customer_email` (str): Customer email
- `customer_id` (str): Customer ID
- `description` (str, optional): Payment description

**Returns:** dict - Payment processing result

##### `process_mpesa_payment(order_id, amount, customer_phone, customer_id, description=None)`

Process an M-Pesa payment.

**Parameters:**

- `order_id` (str): Order reference ID
- `amount` (float): Payment amount
- `customer_phone` (str): Customer phone number (required for M-Pesa)
- `customer_id` (str): Customer ID
- `description` (str, optional): Payment description

**Returns:** dict - Payment processing result

##### `process_card_payment(order_id, amount, customer_email, customer_id, description=None)`

Process a card payment.

**Parameters:**

- `order_id` (str): Order reference ID
- `amount` (float): Payment amount
- `customer_email` (str): Customer email
- `customer_id` (str): Customer ID
- `description` (str, optional): Payment description

**Returns:** dict - Payment processing result

##### `handle_payment_response(response_data)`

Handle payment response and determine next steps.

**Parameters:**

- `response_data` (dict): Response from payment gateway

**Returns:** dict - Processed response with action required

### MicroservicePaymentClient

Low-level client for direct API communication.

#### Methods

##### `process_payment(payment_data)`

Process a payment through the payment gateway.

**Parameters:**

- `payment_data` (dict): Payment data according to integration guide

**Returns:** dict - Payment processing result

##### `get_transaction_status(transaction_id)`

Get transaction status from payment gateway.

**Parameters:**

- `transaction_id` (int): Transaction ID

**Returns:** dict - Transaction status information

##### `get_transaction_history(page=1, page_size=10)`

Get transaction history from payment gateway.

**Parameters:**

- `page` (int): Page number (default: 1)
- `page_size` (int): Number of transactions per page (default: 10)

**Returns:** dict - Transaction history with pagination

##### `verify_webhook_signature(payload, signature, timestamp)`

Verify webhook signature for security.

**Parameters:**

- `payload` (str): Raw webhook payload
- `signature` (str): Webhook signature from X-Signature header
- `timestamp` (str): Webhook timestamp from X-Timestamp header

**Returns:** bool - True if signature is valid

##### `health_check()`

Check payment gateway connectivity.

**Returns:** bool - True if gateway is accessible

## Payment Processing Flow

### 1. Wallet Payment (Immediate)

```python
# 1. Initiate payment
result = payment_service.process_wallet_payment(...)

# 2. Handle response
processed_result = payment_service.handle_payment_response(result)

# 3. Check status
if processed_result['status'] == 'completed':
    # Payment completed immediately
    update_order_status('paid')
    send_confirmation()
elif processed_result['status'] == 'failed':
    # Payment failed
    update_order_status('failed')
    send_failure_notification()
```

### 2. M-Pesa Payment (Asynchronous)

```python
# 1. Initiate payment
result = payment_service.process_mpesa_payment(...)

# 2. Handle response
processed_result = payment_service.handle_payment_response(result)

# 3. Check action required
if processed_result['action_required'] == 'wait_for_webhook':
    # Payment is being processed, wait for webhook
    # Webhook will be received at /api/v1/webhooks/payments/
    pass
```

### 3. Webhook Processing

```python
# Webhook is automatically processed by the handler
# The handler will:
# 1. Verify signature
# 2. Parse webhook data
# 3. Update order status
# 4. Send notifications
# 5. Return success response
```

## Error Handling

### Common Errors

#### Authentication Error (401)

```python
try:
    result = payment_service.process_wallet_payment(...)
except PaymentGatewayError as e:
    if "authentication_failed" in str(e):
        # Check API key configuration
        pass
```

#### User Not Found (400)

```python
try:
    result = payment_service.process_wallet_payment(...)
except PaymentGatewayError as e:
    if "user_not_found" in str(e):
        # Customer doesn't exist in payment system
        # Guide customer to register
        pass
```

#### Insufficient Balance (400)

```python
try:
    result = payment_service.process_wallet_payment(...)
except PaymentGatewayError as e:
    if "insufficient_balance" in str(e):
        # Suggest alternative payment method
        # Guide customer to top up wallet
        pass
```

### Retry Logic

The service includes automatic retry logic with exponential backoff:

```python
@retry_on_failure(max_retries=3, delay=1)
def process_wallet_payment(self, ...):
    # This method will automatically retry on failure
    pass
```

## Webhook Events

### Payment Completed

```json
{
  "event_type": "payment.completed",
  "external_reference": "order_123456",
  "amount": 5000.0,
  "payment_method": "mpesa",
  "transaction_id": 123
}
```

### Payment Failed

```json
{
  "event_type": "payment.failed",
  "external_reference": "order_123456",
  "error_message": "Insufficient balance",
  "transaction_id": 123
}
```

## Testing

### Run Integration Tests

```bash
# Set environment variables first
export OPAY_API_KEY="your_api_key"
export OPAY_WEBHOOK_SECRET="your_webhook_secret"

# Run tests
python test_microservice_integration.py
```

### Test Individual Components

```python
# Test connection
client = create_payment_client()
is_healthy = client.health_check()

# Test webhook signature
is_valid = client.verify_webhook_signature(
    payload='{"test": "data"}',
    signature="expected_signature",
    timestamp="2024-01-15T10:00:00Z"
)
```

## Security

### API Key Security

- Store API keys in environment variables
- Never commit API keys to version control
- Rotate API keys regularly

### Webhook Security

- Always verify webhook signatures
- Use HTTPS for webhook endpoints
- Validate webhook payload structure

### Data Validation

- Validate all input data before sending to gateway
- Sanitize customer information
- Log payment events for audit trail

## Monitoring

### Health Checks

```python
# Check payment gateway connectivity
client = create_payment_client()
is_healthy = client.health_check()

# Check webhook service health
# GET /api/v1/webhooks/health/
```

### Logging

```python
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)

# Payment events are automatically logged
# Check logs for payment processing events
```

## Production Deployment

### Environment Configuration

```bash
# Production environment variables
export OPAY_API_KEY="sk_live_your_production_api_key"
export OPAY_WEBHOOK_SECRET="whsec_your_production_webhook_secret"
export OPAY_BASE_URL="https://pay.ohospital.health"
export OPAY_WEBHOOK_URL="https://your-production-domain.com/api/v1/webhooks/payments/"
```

### Webhook Endpoint

Ensure your webhook endpoint is publicly accessible:

- **URL**: `https://your-domain.com/api/v1/webhooks/payments/`
- **Method**: POST
- **Headers**: X-Signature, X-Timestamp
- **Response**: 200 OK with `{"status": "success"}`

### Monitoring Setup

```python
# Monitor payment processing
def log_payment_event(event_type, data):
    logger.info(f"Payment event: {event_type} - {json.dumps(data)}")

# Monitor webhook processing
def log_webhook_event(webhook_data):
    logger.info(f"Webhook received: {json.dumps(webhook_data)}")
```

## Troubleshooting

### Common Issues

#### 1. API Key Issues

**Problem**: `authentication_failed: Invalid API key`
**Solution**:

- Verify API key is correct
- Check environment variable is set
- Ensure API key format: `ApiKey sk_live_...`

#### 2. Webhook Signature Issues

**Problem**: Webhook returns 401 Unauthorized
**Solution**:

- Verify webhook secret is correct
- Check signature calculation
- Ensure payload is not modified

#### 3. Connection Issues

**Problem**: `Request failed: Connection timeout`
**Solution**:

- Check network connectivity
- Verify payment gateway URL
- Check firewall settings

#### 4. Customer Not Found

**Problem**: `user_not_found: User not found by phone or email`
**Solution**:

- Verify customer exists in payment system
- Check phone number format (254700000000)
- Ensure customer has registered account

### Debug Mode

```python
import logging

# Enable debug logging
logging.getLogger().setLevel(logging.DEBUG)

# Log all requests and responses
def debug_request(method, url, headers, data):
    logger.debug(f"Request: {method} {url}")
    logger.debug(f"Headers: {headers}")
    logger.debug(f"Data: {data}")
```

## Support

For technical support:

- **Email**: support@ohospital.com
- **Documentation**: https://docs.ohospital.com
- **Status Page**: https://status.ohospital.com

## Changelog

### Version 1.0.0

- Initial implementation
- Support for wallet, M-Pesa, and card payments
- Webhook processing with signature verification
- Comprehensive error handling and retry logic
- Complete test suite
- Production-ready deployment guide
