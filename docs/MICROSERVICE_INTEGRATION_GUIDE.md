# Microservice Integration Guide

## Overview

This guide provides step-by-step instructions for integrating your microservice with the Ohospital Payment System. Follow this guide to enable secure payment processing with support for M-Pesa, Wallet, and Card payments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Registration & Setup](#registration--setup)
3. [Authentication](#authentication)
4. [API Endpoints](#api-endpoints)
5. [Payment Processing](#payment-processing)
6. [Webhook Integration](#webhook-integration)
7. [Error Handling](#error-handling)
8. [Testing](#testing)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)
11. [API Reference](#api-reference)

## Prerequisites

Before integrating, ensure you have:

- ✅ A microservice with HTTPS endpoint for webhooks
- ✅ Environment variable management system
- ✅ Logging and monitoring setup
- ✅ Error handling framework
- ✅ Database for storing transaction records

## Registration & Setup

### Step 1: Register Your Microservice

Contact the payment gateway administrator to register your microservice:

```bash
# Admin command (run by payment gateway admin)
python manage.py register_microservice \
    "Your Hospital Service" \
    "healthcare" \
    "https://your-hospital.com/webhooks/payments"
```

### Step 2: Receive Credentials

You'll receive these credentials **ONCE** - save them securely:

```json
{
  "api_key": "gY1uQjlihBdhRJQPEdUjNudooWc-PnPWr2OftJnUFRWQmrvzsp5DGS7U-dVGA8S1f6hrwSHO-t8qSHUizs7tbg",
  "webhook_secret": "whsec_abc123def456ghi789jkl012mno345pqr678stu901vwx234yz"
}
```

⚠️ **CRITICAL**: These credentials are shown only once. Store them securely in environment variables.

### Step 3: Store Credentials Securely

```bash
# Environment variables
export OPAY_API_KEY="gY1uQjlihBdhRJQPEdUjNudooWc-PnPWr2OftJnUFRWQmrvzsp5DGS7U-dVGA8S1f6hrwSHO-t8qSHUizs7tbg"
export OPAY_WEBHOOK_SECRET="whsec_abc123def456ghi789jkl012mno345pqr678stu901vwx234yz"
```

## Authentication

### API Key Authentication

All API requests require the API key in the X-API-Key header:

```python
import requests
import os

headers = {
    'X-API-Key': os.getenv("OPAY_API_KEY"),
    'Content-Type': 'application/json'
}
```

## API Endpoints

### Base URL

```
https://payment-gateway.com
```

### Available Endpoints

| Endpoint                                      | Method | Description             |
| --------------------------------------------- | ------ | ----------------------- |
| `/microservices/api/payment/process/`         | POST   | Process a payment       |
| `/microservices/api/transaction/{id}/status/` | GET    | Get transaction status  |
| `/microservices/api/transactions/`            | GET    | Get transaction history |

## Payment Processing

### Step 1: Prepare Payment Request

```python
def create_payment_request(order_id, amount, customer_phone, customer_email):
    return {
        "amount": amount,
        "currency": "KES",
        "external_reference": order_id,
        "customer_id": f"cust_{order_id}",
        "payment_method": "mpesa",  # or "wallet", "card"
        "customer_phone": customer_phone,
        "customer_email": customer_email,
        "description": f"Payment for order {order_id}",
        "metadata": {
            "order_id": order_id,
            "service_type": "consultation",
            "provider_id": "dr_smith"
        }
    }
```

### Step 2: Send Payment Request

```python
import requests
import os
import json

def process_payment(payment_data):
    url = "https://payment-gateway.com/microservices/api/payment/process/"

    headers = {
        'X-API-Key': os.getenv("OPAY_API_KEY"),
        'Content-Type': 'application/json'
    }

    try:
        response = requests.post(url, headers=headers, json=payment_data)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Payment request failed: {e}")
        raise
```

### Step 3: Handle Response

```python
def handle_payment_response(response_data):
    if response_data.get('status') == 'success':
        # Payment processed successfully
        transaction_id = response_data['data']['transaction_id']
        payment_status = response_data['data']['payment_status']

        if payment_status == 'completed':
            # Immediate completion (wallet payments)
            update_order_status(response_data['data']['external_reference'], 'paid')
        elif payment_status == 'processing':
            # Asynchronous processing (M-Pesa payments)
            # Wait for webhook notification
            checkout_request_id = response_data['data'].get('checkout_request_id')
            merchant_request_id = response_data['data'].get('merchant_request_id')
            main_transaction_id = response_data['data'].get('main_transaction_id')
            # Store these IDs for tracking

        return response_data['data']
    else:
        # Handle error
        error_message = response_data.get('message', 'Unknown error')
        raise PaymentError(f"Payment failed: {error_message}")
```

## Webhook Integration

### Step 1: Create Webhook Endpoint

```python
from flask import Flask, request, jsonify
import hmac
import hashlib
import os
import json

app = Flask(__name__)

@app.route('/webhooks/payments', methods=['POST'])
def handle_payment_webhook():
    # Step 1: Verify webhook signature
    if not verify_webhook_signature(request):
        return jsonify({'error': 'Invalid signature'}), 401

    # Step 2: Parse webhook data
    webhook_data = request.json

    # Step 3: Process webhook
    try:
        process_webhook_event(webhook_data)
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        logger.error(f"Webhook processing failed: {e}")
        return jsonify({'error': 'Processing failed'}), 500
```

### Step 2: Verify Webhook Signature

```python
def verify_webhook_signature(request):
    signature = request.headers.get('X-Signature')
    timestamp = request.headers.get('X-Timestamp')
    payload = request.get_data(as_text=True)
    secret = os.getenv('OPAY_WEBHOOK_SECRET')

    if not signature or not timestamp or not secret:
        return False

    # Create expected signature
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    # Compare signatures
    return hmac.compare_digest(signature, expected_signature)
```

### Step 3: Process Webhook Events

```python
def process_webhook_event(webhook_data):
    event_type = webhook_data.get('event_type')
    external_reference = webhook_data.get('external_reference')

    if event_type == 'payment.completed':
        # Payment completed successfully
        amount = webhook_data.get('amount')
        payment_method = webhook_data.get('payment_method')

        # Update your database
        update_order_status(external_reference, 'paid')

        # Send confirmation to customer
        send_payment_confirmation(external_reference, amount, payment_method)

        logger.info(f"Payment completed: {external_reference}")

    elif event_type == 'payment.failed':
        # Payment failed
        error_message = webhook_data.get('error_message', 'Unknown error')

        # Update your database
        update_order_status(external_reference, 'failed')

        # Notify customer
        send_payment_failure_notification(external_reference, error_message)

        logger.error(f"Payment failed: {external_reference} - {error_message}")
```

## Error Handling

### Common Error Responses

```python
def handle_payment_errors(response):
    error_messages = {
        'user_not_found': 'Customer not found in our system',
        'wallet_not_found': 'Customer wallet not found',
        'insufficient_balance': 'Insufficient wallet balance',
        'missing_phone': 'Phone number required for M-Pesa payment',
        'invalid_payment_method': 'Unsupported payment method',
        'payment_failed': 'Payment processing failed'
    }

    error_type = response.get('error')
    default_message = response.get('message', 'Unknown error')

    user_message = error_messages.get(error_type, default_message)

    # Log error for debugging
    logger.error(f"Payment error: {error_type} - {default_message}")

    # Return user-friendly message
    return user_message
```

### Retry Logic

```python
import time
from functools import wraps

def retry_on_failure(max_retries=3, delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    time.sleep(delay * (2 ** attempt))  # Exponential backoff
            return None
        return wrapper
    return decorator

@retry_on_failure(max_retries=3, delay=1)
def process_payment_with_retry(payment_data):
    return process_payment(payment_data)
```

## Testing

### Test Environment Setup

```python
# Test configuration
TEST_CONFIG = {
    'api_key': 'gY1uQjlihBdhRJQPEdUjNudooWc-PnPWr2OftJnUFRWQmrvzsp5DGS7U-dVGA8S1f6hrwSHO-t8qSHUizs7tbg',
    'webhook_secret': 'whsec_test_abc123def456ghi789jkl012mno345pqr678stu901vwx234yz',
    'base_url': 'https://test-payment-gateway.com'
}
```

### Test Payment Processing

```python
def test_wallet_payment():
    """Test wallet payment processing"""
    payment_data = {
        "amount": 1000.00,
        "currency": "KES",
        "external_reference": "test_order_001",
        "customer_id": "test_cust_001",
        "payment_method": "wallet",
        "customer_phone": "254700000000",
        "customer_email": "test@example.com",
        "description": "Test payment",
        "metadata": {
            "test": True,
            "order_id": "test_order_001"
        }
    }

    response = process_payment(payment_data)

    assert response['status'] == 'success'
    assert response['data']['payment_status'] == 'completed'
    assert response['data']['amount'] == 1000.00

    print("✅ Wallet payment test passed")

def test_mpesa_payment():
    """Test M-Pesa payment processing"""
    payment_data = {
        "amount": 1000.00,
        "currency": "KES",
        "external_reference": "test_order_002",
        "customer_id": "test_cust_002",
        "payment_method": "mpesa",
        "customer_phone": "254700000000",
        "description": "Test M-Pesa payment",
        "metadata": {
            "test": True,
            "order_id": "test_order_002"
        }
    }

    response = process_payment(payment_data)

    assert response['status'] == 'success'
    assert response['data']['payment_status'] == 'processing'
    assert 'main_transaction_id' in response['data']
    assert 'checkout_request_id' in response['data']
    assert 'merchant_request_id' in response['data']

    print("✅ M-Pesa payment test passed")
```

### Test Webhook Signature

```python
def test_webhook_signature():
    """Test webhook signature verification"""
    payload = '{"test": "data"}'
    secret = 'test_secret'

    # Create signature
    signature = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    # Verify signature
    assert verify_webhook_signature_test(payload, signature, secret)
    print("✅ Webhook signature test passed")
```

## Production Deployment

### Environment Configuration

```bash
# Production environment variables
export OPAY_API_KEY="gY1uQjlihBdhRJQPEdUjNudooWc-PnPWr2OftJnUFRWQmrvzsp5DGS7U-dVGA8S1f6hrwSHO-t8qSHUizs7tbg"
export OPAY_WEBHOOK_SECRET="whsec_your_production_webhook_secret"
export OPAY_BASE_URL="https://pay.ohospital.health"
export OPAY_WEBHOOK_URL="https://your-production-domain.com/webhooks/payments"
```

### Health Checks

```python
def health_check():
    """Check payment gateway connectivity"""
    try:
        response = requests.get(
            f"{os.getenv('OPAY_BASE_URL')}/health/",
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return False
```

### Monitoring Setup

```python
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def log_payment_event(event_type, data):
    """Log payment events for monitoring"""
    log_data = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'external_reference': data.get('external_reference'),
        'amount': data.get('amount'),
        'payment_method': data.get('payment_method'),
        'status': data.get('status')
    }

    logger.info(f"Payment event: {json.dumps(log_data)}")
```

## Troubleshooting

### Common Issues

#### 1. Authentication Errors (401)

**Problem**: `{"error": "authentication_failed", "message": "Invalid API key"}`

**Solution**:

- Verify API key is correct
- Check environment variable is set
- Ensure header format: `X-API-Key: <your_api_key>`

#### 2. User Not Found (400)

**Problem**: `{"error": "payment_failed", "message": "User not found by phone or email"}`

**Solution**:

- Verify customer phone/email exists in payment system
- Check phone number format (254700000000)
- Ensure customer has registered account

#### 3. Insufficient Balance (400)

**Problem**: `{"error": "payment_failed", "message": "Insufficient wallet balance"}`

**Solution**:

- Check customer wallet balance
- Suggest alternative payment method (M-Pesa)
- Guide customer to top up wallet

#### 4. Webhook Signature Verification Failed

**Problem**: Webhook returns 401 Unauthorized

**Solution**:

- Verify webhook secret is correct
- Check signature calculation
- Ensure payload is not modified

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

def debug_response(response):
    logger.debug(f"Response Status: {response.status_code}")
    logger.debug(f"Response Headers: {response.headers}")
    logger.debug(f"Response Body: {response.text}")
```

## API Reference

### Process Payment

**Endpoint**: `POST /microservices/api/payment/process/`

**Headers**:

```
X-API-Key: <your_api_key>
Content-Type: application/json
```

**Request Body**:

```json
{
  "amount": 5000.0,
  "currency": "KES",
  "external_reference": "order_123456",
  "customer_id": "cust_789",
  "payment_method": "wallet|mpesa|card",
  "customer_phone": "254700000000",
  "customer_email": "customer@example.com",
  "description": "Payment for services",
  "metadata": {
    "order_id": "order_123456",
    "service_type": "consultation"
  }
}
```

**Success Response - Wallet Payment (200)**:

```json
{
  "status": "success",
  "message": "Payment processed successfully",
  "data": {
    "transaction_id": 1,
    "external_reference": "order_123456",
    "customer_id": "cust_789",
    "amount": 5000.0,
    "currency": "KES",
    "commission_amount": 125.0,
    "net_amount": 4875.0,
    "payment_status": "completed",
    "payment_reference": "TXN2024011510050012345678",
    "completed_at": "2024-01-15T10:05:00Z"
  }
}
```

**Success Response - M-Pesa Payment (200)**:

```json
{
  "status": "success",
  "message": "M-Pesa payment initiated successfully",
  "data": {
    "transaction_id": 2,
    "main_transaction_id": "TXN2024011510050012345679",
    "checkout_request_id": "ws_CO_123456789",
    "merchant_request_id": "12345-12345678-1",
    "payment_status": "processing",
    "payment_reference": "TXN2024011510050012345679",
    "estimated_completion": "2024-01-15T10:07:00Z"
  }
}
```

**Error Response (400)**:

```json
{
  "error": "payment_failed",
  "message": "User not found by phone or email",
  "data": {
    "transaction_id": 1,
    "external_reference": "order_123456",
    "status": "failed"
  }
}
```

### Get Transaction Status

**Endpoint**: `GET /microservices/api/transaction/{transaction_id}/status/`

**Response**:

```json
{
  "transaction_id": 1,
  "external_reference": "order_123456",
  "status": "completed|processing|failed",
  "amount": 5000.0,
  "payment_method": "mpesa",
  "created_at": "2024-01-15T10:00:00Z",
  "completed_at": "2024-01-15T10:05:00Z"
}
```

### Get Transaction History

**Endpoint**: `GET /microservices/api/transactions/?page=1&page_size=10`

**Response**:

```json
{
  "transactions": [
    {
      "transaction_id": 1,
      "external_reference": "order_123456",
      "amount": 5000.0,
      "status": "completed",
      "payment_method": "mpesa",
      "created_at": "2024-01-15T10:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 10,
    "total_count": 25,
    "total_pages": 3
  }
}
```

## Support

For technical support:

- **Email**: support@ohospital.com
- **Documentation**: https://docs.ohospital.com
- **Status Page**: https://status.ohospital.com

---

This integration guide provides everything you need to successfully integrate your microservice with the Ohospital Payment System. Follow the steps carefully and test thoroughly before going live.
