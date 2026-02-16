# Webhook Setup Guide for Ohospital Payment Platform

## Overview

The Ohospital Payment Platform provides two distinct webhook systems:

1. **Platform Webhooks** - For subscription payment notifications (single endpoint for all merchants)
2. **Merchant Webhooks** - For payment notifications to individual merchants (configurable per merchant)

---

## 1. Platform Webhooks (Subscription Payments)

### Overview

Platform webhooks are used to notify external systems when subscription payments are received. Since all merchants pay subscriptions to the platform, there is a single webhook endpoint that receives notifications for all subscription payments.

### Configuration

#### Environment Variables

Add these to your Django settings:

```python
# Platform Webhook Configuration
PLATFORM_WEBHOOK_ENABLED = True
PLATFORM_WEBHOOK_URL = 'https://your-external-system.com/webhooks/ohospital-subscriptions'
PLATFORM_WEBHOOK_SECRET = 'your-secret-key-for-signature-verification'
PLATFORM_WEBHOOK_TIMEOUT = 30  # seconds
PLATFORM_WEBHOOK_MAX_RETRIES = 3
PLATFORM_WEBHOOK_RETRY_DELAY = 5  # seconds
PLATFORM_ID = 'ohospital_payment'
```

### API Endpoints

#### 1. Configure Platform Webhook

```http
POST /api/platform-webhooks/configure/
Authorization: Bearer <admin_jwt_token>
Content-Type: application/json

{
  "webhook_url": "https://your-external-system.com/webhooks/ohospital-subscriptions",
  "webhook_secret": "your-secret-key",
  "webhook_enabled": true,
  "timeout": 30,
  "max_retries": 3,
  "retry_delay": 5
}
```

**Response:**

```json
{
  "status": "success",
  "message": "Platform webhook settings updated successfully",
  "settings": {
    "webhook_url": "https://your-external-system.com/webhooks/ohospital-subscriptions",
    "webhook_enabled": true,
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 5
  }
}
```

#### 2. Get Platform Webhook Settings

```http
GET /api/platform-webhooks/settings/
Authorization: Bearer <admin_jwt_token>
```

**Response:**

```json
{
  "settings": {
    "webhook_url": "https://your-external-system.com/webhooks/ohospital-subscriptions",
    "webhook_enabled": true,
    "timeout": 30,
    "max_retries": 3,
    "retry_delay": 5
  }
}
```

#### 3. Test Platform Webhook

```http
POST /api/platform-webhooks/test/
Authorization: Bearer <admin_jwt_token>
```

**Response:**

```json
{
  "status": "success",
  "message": "Test notification sent successfully",
  "test_result": {
    "success": true,
    "status_code": 200,
    "response": "OK",
    "webhook_url": "https://your-external-system.com/webhooks/ohospital-subscriptions"
  }
}
```

#### 4. Get Platform Webhook Status

```http
GET /api/platform-webhooks/status/
Authorization: Bearer <admin_jwt_token>
```

**Response:**

```json
{
  "status": "active",
  "webhook_enabled": true,
  "webhook_url": "https://your-external-system.com/webhooks/ohospital-subscriptions",
  "last_test": "2024-01-15T10:30:00Z",
  "health_status": "healthy"
}
```

### Subscription Payment Notification Payload

When a subscription payment is successful, the platform sends a webhook notification to your configured URL:

**Headers:**

```
Content-Type: application/json
User-Agent: Ohospital-Payment-Platform/1.0
X-Platform-ID: ohospital_payment
X-Notification-Signature: <hmac-sha256-signature>
X-Notification-Timestamp: <unix-timestamp>
```

**Payload:**

```json
{
  "notification_type": "subscription_payment_received",
  "timestamp": "2024-01-15T10:30:00Z",
  "platform_id": "ohospital_payment",
  "platform_name": "Ohospital Payment System",
  "subscription_id": "sub_12345",
  "payment": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "amount": "5000.00",
    "currency": "KES",
    "status": "completed",
    "description": "Subscription payment via M-Pesa - QK123456789",
    "payment_type": "subscription_payment",
    "completed_at": "2024-01-15T10:30:00Z",
    "created_at": "2024-01-15T10:29:45Z",
    "from_account": "WAL_123456789",
    "to_account": "PLAT_SUB_001",
    "from_user": "user_123",
    "to_user": null,
    "mpesa_transaction_id": "mpesa_txn_456",
    "mpesa_receipt_number": "QK123456789",
    "phone_number": "254700123456",
    "external_reference": "ext_ref_789",
    "transaction_metadata": {
      "subscription_id": "sub_12345",
      "payment_method": "mpesa",
      "platform_payment": true
    }
  },
  "user": {
    "user_id": "user_123",
    "username": "merchant_pharmacy",
    "email": "pharmacy@example.com",
    "phone_number": "254700123456",
    "first_name": "John",
    "last_name": "Doe"
  },
  "metadata": {
    "subscription_id": "sub_12345",
    "payment_method": "mpesa",
    "mpesa_receipt_number": "QK123456789"
  }
}
```

### Signature Verification

To verify the webhook signature:

```python
import hmac
import hashlib
import json

def verify_webhook_signature(payload, signature, secret_key):
    """
    Verify webhook signature.

    Args:
        payload: Request body as string
        signature: X-Notification-Signature header value
        secret_key: Your webhook secret key

    Returns:
        bool: True if signature is valid
    """
    expected_signature = hmac.new(
        secret_key.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)
```

### Webhook Response

Your webhook endpoint should respond with:

**Success (200, 201, 202):**

```json
{
  "status": "received",
  "message": "Webhook processed successfully"
}
```

**Error (4xx, 5xx):**

```json
{
  "error": "Processing failed",
  "message": "Detailed error message"
}
```

---

## 2. Merchant Webhooks (Payment Notifications)

### Overview

Merchant webhooks are used to notify individual merchants when payments are received at their tills. Each merchant can configure their own webhook URL and settings.

### Configuration

#### 1. Configure Merchant Webhook

```http
POST /api/merchants/webhook/configure/
Authorization: Bearer <merchant_jwt_token>
Content-Type: application/json

{
  "webhook_url": "https://your-merchant-system.com/webhooks/payments",
  "api_key": "your-api-key",
  "api_secret": "your-api-secret",
  "webhook_notifications": true
}
```

**Response:**

```json
{
  "status": "success",
  "message": "Webhook configuration updated successfully",
  "webhook_settings": {
    "webhook_url": "https://your-merchant-system.com/webhooks/payments",
    "webhook_notifications": true,
    "api_key": "your-api-key",
    "api_secret": "your-api-secret"
  }
}
```

#### 2. Get Merchant Webhook Settings

```http
GET /api/merchants/webhook/settings/
Authorization: Bearer <merchant_jwt_token>
```

**Response:**

```json
{
  "webhook_settings": {
    "webhook_url": "https://your-merchant-system.com/webhooks/payments",
    "webhook_notifications": true,
    "api_key": "your-api-key",
    "api_secret": "your-api-secret"
  }
}
```

#### 3. Test Merchant Webhook

```http
POST /api/merchants/webhook/test/
Authorization: Bearer <merchant_jwt_token>
```

**Response:**

```json
{
  "status": "success",
  "message": "Test webhook sent successfully",
  "test_data": {
    "webhook_url": "https://your-merchant-system.com/webhooks/payments",
    "response_code": 200,
    "response_body": "OK"
  }
}
```

### Payment Notification Payload

When a payment is received at a merchant's till, a webhook notification is sent:

**Headers:**

```
Content-Type: application/json
User-Agent: Ohospital-Payment-Platform/1.0
X-Merchant-ID: <merchant_id>
X-Notification-Signature: <hmac-sha256-signature>
X-Notification-Timestamp: <unix-timestamp>
```

**Payload:**

```json
{
  "notification_type": "payment_received",
  "timestamp": "2024-01-15T10:30:00Z",
  "merchant_id": "merchant_123",
  "till_id": "till_456",
  "payment": {
    "transaction_id": "TXN_789012345",
    "amount": "2500.00",
    "currency": "KES",
    "status": "completed",
    "description": "Payment for pharmacy services",
    "payment_type": "till_payment",
    "completed_at": "2024-01-15T10:30:00Z",
    "created_at": "2024-01-15T10:29:45Z",
    "from_account": null,
    "to_account": "TILL_456",
    "from_user": null,
    "to_user": "merchant_123",
    "mpesa_transaction_id": "mpesa_txn_789",
    "mpesa_receipt_number": "QK987654321",
    "phone_number": "254700123456",
    "external_reference": "ext_ref_123",
    "transaction_metadata": {
      "till_id": "till_456",
      "payment_method": "mpesa",
      "customer_phone": "254700123456"
    }
  },
  "customer": {
    "phone_number": "254700123456",
    "name": "Customer Name" // If available
  },
  "metadata": {
    "till_id": "till_456",
    "payment_method": "mpesa",
    "mpesa_receipt_number": "QK987654321"
  }
}
```

---

## 3. Implementation Examples

### Python Flask Example (Platform Webhook)

```python
from flask import Flask, request, jsonify
import hmac
import hashlib
import json

app = Flask(__name__)

WEBHOOK_SECRET = "your-secret-key"

@app.route('/webhooks/ohospital-subscriptions', methods=['POST'])
def handle_subscription_webhook():
    # Verify signature
    signature = request.headers.get('X-Notification-Signature')
    if not verify_signature(request.data, signature):
        return jsonify({'error': 'Invalid signature'}), 401

    # Parse payload
    payload = request.get_json()

    # Process subscription payment
    if payload['notification_type'] == 'subscription_payment_received':
        subscription_id = payload['subscription_id']
        transaction_id = payload['payment']['transaction_id']
        amount = payload['payment']['amount']
        user_id = payload['user']['user_id']

        # Update your system
        update_subscription_status(subscription_id, 'paid')
        log_payment(transaction_id, amount, user_id)

        return jsonify({'status': 'received'}), 200

    return jsonify({'error': 'Unknown notification type'}), 400

def verify_signature(payload, signature):
    expected = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)

if __name__ == '__main__':
    app.run(debug=True)
```

### Node.js Express Example (Merchant Webhook)

```javascript
const express = require("express");
const crypto = require("crypto");
const app = express();

const WEBHOOK_SECRET = "your-api-secret";

app.use(express.json());

app.post("/webhooks/payments", (req, res) => {
  // Verify signature
  const signature = req.headers["x-notification-signature"];
  if (!verifySignature(req.body, signature)) {
    return res.status(401).json({ error: "Invalid signature" });
  }

  const payload = req.body;

  // Process payment notification
  if (payload.notification_type === "payment_received") {
    const { transaction_id, amount, till_id } = payload.payment;
    const customerPhone = payload.customer.phone_number;

    // Update your system
    updateTillBalance(till_id, amount);
    logPayment(transaction_id, amount, customerPhone);

    return res.json({ status: "received" });
  }

  res.status(400).json({ error: "Unknown notification type" });
});

function verifySignature(payload, signature) {
  const expected = crypto
    .createHmac("sha256", WEBHOOK_SECRET)
    .update(JSON.stringify(payload))
    .digest("hex");

  return crypto.timingSafeEqual(
    Buffer.from(expected, "hex"),
    Buffer.from(signature, "hex")
  );
}

app.listen(3000, () => {
  console.log("Webhook server running on port 3000");
});
```

---

## 4. Security Best Practices

### 1. Signature Verification

- Always verify webhook signatures to ensure authenticity
- Use constant-time comparison for signature verification
- Never log webhook secrets

### 2. HTTPS Only

- Always use HTTPS for webhook endpoints
- Validate webhook URLs to ensure they use HTTPS

### 3. Rate Limiting

- Implement rate limiting on your webhook endpoints
- Monitor for unusual webhook activity

### 4. Idempotency

- Make webhook processing idempotent
- Use transaction IDs to prevent duplicate processing

### 5. Error Handling

- Return appropriate HTTP status codes
- Log webhook processing errors
- Implement retry logic for failed webhooks

---

## 5. Testing

### Platform Webhook Testing

1. Configure platform webhook settings
2. Send test notification via API
3. Verify webhook payload and signature
4. Test error scenarios

### Merchant Webhook Testing

1. Configure merchant webhook settings
2. Process a test payment
3. Verify webhook notification
4. Test signature verification

---

## 6. Monitoring and Troubleshooting

### Webhook Health Monitoring

- Monitor webhook delivery success rates
- Track response times
- Set up alerts for webhook failures

### Common Issues

1. **Invalid Signature**: Check webhook secret configuration
2. **Timeout Errors**: Increase webhook timeout settings
3. **Connection Errors**: Verify webhook URL accessibility
4. **Rate Limiting**: Implement proper rate limiting

### Logging

- Log all webhook requests and responses
- Monitor webhook processing times
- Track webhook delivery failures

---

## 7. Support

For webhook-related issues:

- Check webhook configuration settings
- Verify webhook URL accessibility
- Review webhook delivery logs
- Contact platform support with transaction IDs

---

_This guide covers the complete webhook setup for both platform subscription payments and merchant payment notifications. Ensure proper security measures are implemented for production use._
