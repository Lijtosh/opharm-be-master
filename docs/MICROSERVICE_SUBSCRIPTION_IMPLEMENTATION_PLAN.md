# Microservice Subscription Implementation Plan

## Overview

Updated implementation plan for a microservice to process its subscription through the Ohospital Payment System, aligned with the new checkout session-based payment gateway. **The payment gateway service provides all credentials after app registration - no code generation required.**

## 1. App Registration with Payment Gateway

### Register Microservice with Payment Gateway Service

**Step 1: Contact Payment Gateway Service**

```bash
# Contact the payment gateway service to register your microservice
# Provide the following information:
- Microservice name
- Service type (api, web, mobile, etc.)
- Base URL of your microservice
- Webhook URL for payment notifications
- Contact information
```

**Step 2: Receive Credentials**

```bash
# After registration, you will receive:
{
    "client_id": "your_client_123",
    "client_secret": "your_secret_456",
    "webhook_secret": "abc123def456ghi789jkl012mno345pqr678stu901vwx234yz",  # ⚠️ SHOWN ONLY ONCE
    "webhook_url": "https://your-service.com/webhooks/payments",
    "payment_gateway_url": "https://payment-gateway.com"
}
```

**⚠️ IMPORTANT:**

- All credentials are provided by the payment gateway service
- The webhook secret is shown only once during registration
- Save all credentials securely in your environment variables
- No code generation or API key creation is required from your side

## 2. Required Endpoints

### Create Checkout Session for Subscription Payment

```http
POST /api/v1/checkout-sessions/create/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "subscription_id": "sub_123456",  // Your subscription ID
    "action_type": "upgrade",  // "upgrade" or "renewal"
    "plan_id": "plan_uuid",  // Required for upgrades
    "amount": 1000.00,
    "currency": "KES",
    "metadata": {
        "service_id": "service_123",
        "customer_id": "customer_456",
        "description": "Monthly subscription for service X"
    }
}
```

### Get Checkout Session Status

```http
GET /api/v1/checkout-sessions/{checkout_session_id}/
Authorization: Bearer <access_token>
```

### Get Payment History

```http
GET /api/v1/subscription-payments/
Authorization: Bearer <access_token>
```

### Calculate Fees

```http
GET /api/v1/subscription-payments/fees/?amount=1000&currency=KES
Authorization: Bearer <access_token>
```

## 3. Webhook Endpoint

### Receive Payment Notifications

```http
POST https://your-service.com/webhooks/payments
Content-Type: application/json
X-Notification-Signature: HMAC-SHA256 <signature>

{
    "notification_type": "subscription_payment_completed",
    "payment_intent_id": "pi_1234567890abcdef",
    "payment": {
        "external_reference": "ext_ref_123",
        "amount": 1000.00,
        "currency": "KES",
        "status": "completed"
    },
    "checkout_session": {
        "checkout_session_id": "cs_1234567890abcdef",
        "action_type": "upgrade",
        "subscription_id": "sub_123456",  // Your original subscription ID
        "metadata": {
            "service_id": "service_123",
            "customer_id": "customer_456"
        }
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

### Webhook Signature Verification

```python
import hmac
import hashlib
import os

def verify_webhook_signature(payload: str, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature"""
    expected = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected)

# Usage
webhook_secret = os.getenv('WEBHOOK_SECRET_KEY')
is_valid = verify_webhook_signature(request.body, signature, webhook_secret)
```

## 4. Implementation Flow

### Step 1: OAuth Authentication

```python
# Get access token using credentials provided by payment gateway
response = requests.post('https://payment-gateway.com/o/token/', {
    'grant_type': 'client_credentials',
    'client_id': os.getenv('CLIENT_ID'),  # Provided by payment gateway
    'client_secret': os.getenv('CLIENT_SECRET'),  # Provided by payment gateway
    'scope': 'read_payments write_payments'
})

access_token = response.json()['access_token']
```

### Step 2: Create Checkout Session

```python
# Create checkout session for subscription payment
response = requests.post(
    'https://payment-gateway.com/api/v1/checkout-sessions/create/',
    headers={'Authorization': f'Bearer {access_token}'},
    json={
        'subscription_id': 'sub_123456',  # Your subscription ID
        'action_type': 'upgrade',
        'plan_id': 'plan_uuid',
        'amount': 1000.00,
        'currency': 'KES',
        'metadata': {
            'service_id': 'service_123',
            'customer_id': 'customer_456',
            'description': 'Monthly subscription'
        }
    }
)

checkout_session = response.json()
checkout_session_id = checkout_session['checkout_session_id']
```

### Step 3: Process Payment

```python
# Process payment through checkout session
payment_response = requests.post(
    f'https://payment-gateway.com/api/v1/checkout-sessions/{checkout_session_id}/process/',
    headers={'Authorization': f'Bearer {access_token}'},
    json={
        'payment_method': 'wallet',  # "wallet", "mpesa", "card"
        'payment_details': {
            # Payment method specific details
        }
    }
)
```

### Step 4: Handle Webhooks

```python
@app.route('/webhooks/payments', methods=['POST'])
def handle_payment_webhook():
    # Verify signature using webhook secret provided by payment gateway
    signature = request.headers.get('X-Notification-Signature')
    if not verify_webhook_signature(request.data, signature, os.getenv('WEBHOOK_SECRET_KEY')):
        return 'Unauthorized', 401

    # Process webhook
    data = request.json

    if data['notification_type'] == 'subscription_payment_completed':
        # Extract your subscription ID from checkout session metadata
        checkout_session = data['checkout_session']
        subscription_id = checkout_session['metadata']['subscription_id']
        action_type = checkout_session['action_type']

        # Update subscription status using your subscription ID
        if action_type == 'upgrade':
            update_subscription_plan(subscription_id, checkout_session['plan_id'])
        elif action_type == 'renewal':
            extend_subscription_period(subscription_id)

        # Mark subscription as active
        update_subscription_status(subscription_id, 'active')

        # Log the payment
        log_subscription_payment(
            subscription_id=subscription_id,
            checkout_session_id=checkout_session['checkout_session_id'],
            amount=data['payment']['amount'],
            status=data['payment']['status'],
            external_reference=data['payment']['external_reference']
        )

    elif data['notification_type'] == 'subscription_payment_failed':
        # Handle payment failure
        checkout_session = data['checkout_session']
        subscription_id = checkout_session['metadata']['subscription_id']
        failure_reason = data.get('failure_reason', 'Payment failed')

        # Update subscription status
        update_subscription_status(subscription_id, 'past_due')

        # Log the failure
        log_payment_failure(subscription_id, failure_reason)

    return 'OK', 200
```

## 5. Environment Variables

```bash
# All credentials provided by payment gateway service after registration
CLIENT_ID=your_client_123                    # Provided by payment gateway
CLIENT_SECRET=your_secret_456                 # Provided by payment gateway
WEBHOOK_SECRET_KEY=abc123def456ghi789jkl012mno345pqr678stu901vwx234yz  # Provided by payment gateway
PAYMENT_GATEWAY_URL=https://payment-gateway.com  # Provided by payment gateway
```

## 6. Security Best Practices

1. **Use credentials provided by payment gateway** - No code generation required
2. **Store webhook secret securely** in environment variables
3. **Verify webhook signatures** for all incoming webhooks
4. **Use HTTPS** for all communications
5. **Rotate secrets** if compromised (contact payment gateway service)
6. **Log security events** for monitoring
7. **Never expose secrets** in logs or error messages
8. **Use checkout sessions** for secure payment processing

## 7. Error Handling

```python
# Handle common errors
try:
    response = requests.post(url, json=data, headers=headers)
    response.raise_for_status()
except requests.exceptions.RequestException as e:
    logger.error(f"Payment request failed: {e}")
    # Implement retry logic or fallback
```

## 8. Testing

### Test Webhook Signature

```python
# Test signature verification
test_payload = '{"test": "data"}'
test_secret = 'test_secret'
signature = generate_signature(test_payload, test_secret)
assert verify_signature(test_payload, signature, test_secret)
```

### Test Complete Payment Flow

```python
# Test complete payment flow
1. Authenticate with OAuth using provided credentials
2. Create checkout session with subscription_id
3. Process payment through checkout session
4. Verify webhook received with subscription_id in metadata
5. Check payment status and subscription updates
```

## 9. Key Changes from Previous Version

### 🔄 **New Checkout Session Flow**

- **Before**: Direct subscription payment creation
- **Now**: Create checkout session → Process payment → Handle webhook

### 🔐 **Credential Management**

- **Before**: Manual webhook key configuration
- **Now**: All credentials provided by payment gateway service after registration

### 📋 **Enhanced Webhook Payload**

- **Before**: Simple payment notification
- **Now**: Rich checkout session context with metadata

### 🛡️ **Improved Security**

- **Before**: Manual key management
- **Now**: All credentials managed by payment gateway service
- **Before**: Basic signature verification
- **Now**: Enhanced HMAC-SHA256 verification with checkout session validation

## 10. Migration Guide

### From Direct Payment API

1. **Contact payment gateway service** to register your microservice
2. **Receive credentials** from payment gateway service
3. **Update API calls** to use checkout session endpoints
4. **Modify webhook handling** to process checkout session data
5. **Update authentication** to use provided OAuth credentials
6. **Test webhook signature verification** with provided webhook secret

### From Manual Webhook Keys

1. **Contact payment gateway service** to register your microservice
2. **Receive new webhook secret** from payment gateway service
3. **Update webhook secret** in environment variables
4. **Test webhook verification** with new secret
5. **Update documentation** with new credential management procedures

## 11. Registration Process

### Step 1: Contact Payment Gateway Service

```bash
# Contact the payment gateway service with:
- Microservice name and description
- Service type (api, web, mobile, etc.)
- Base URL of your microservice
- Webhook URL for payment notifications
- Contact information for support
- Expected transaction volume
- Payment methods you want to support
```

### Step 2: Receive Credentials

```bash
# After approval, you will receive:
{
    "client_id": "your_client_123",
    "client_secret": "your_secret_456",
    "webhook_secret": "abc123def456ghi789jkl012mno345pqr678stu901vwx234yz",
    "webhook_url": "https://your-service.com/webhooks/payments",
    "payment_gateway_url": "https://payment-gateway.com",
    "api_documentation_url": "https://payment-gateway.com/docs",
    "support_contact": "support@payment-gateway.com"
}
```

### Step 3: Configure Environment

```bash
# Add credentials to your environment variables
export CLIENT_ID="your_client_123"
export CLIENT_SECRET="your_secret_456"
export WEBHOOK_SECRET_KEY="abc123def456ghi789jkl012mno345pqr678stu901vwx234yz"
export PAYMENT_GATEWAY_URL="https://payment-gateway.com"
```

## 12. Best Practices

### 🔐 **Security**

- Use credentials provided by payment gateway service
- Verify all webhook signatures
- Implement proper error handling
- Log security events

### 🔄 **Integration**

- Use checkout sessions for all payments
- Handle both upgrade and renewal flows
- Implement idempotent webhook processing
- Monitor webhook delivery status

### 📊 **Monitoring**

- Track checkout session status
- Monitor webhook delivery
- Log payment processing events
- Alert on payment failures

### 🧪 **Testing**

- Test complete payment flows
- Verify webhook signature validation
- Test error scenarios
- Validate subscription updates

### 📞 **Support**

- Contact payment gateway service for credential issues
- Use provided support channels for technical questions
- Follow payment gateway service documentation
- Report security incidents immediately
