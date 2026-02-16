# Subscription API Implementation Guide

## Overview

The Ohospital Payment Platform provides a comprehensive subscription payment system that allows merchants to pay platform subscription fees using multiple payment methods. This guide covers all subscription-related API endpoints, request/response formats, and implementation flows.

---

## Base URL

```
https://your-domain.com/api/accounts/subscriptions/
```

## Authentication

All subscription endpoints require JWT authentication via the `Authorization` header:

```
Authorization: Bearer <jwt_token>
```

---

## 1. Process Subscription Payment

### Endpoint

```
POST /api/accounts/subscriptions/payment/
```

### Description

Process subscription payment using wallet balance, M-Pesa STK Push, or card payment methods.

### Request Payload

#### Required Fields

```json
{
  "subscription_id": "string",
  "amount": "decimal"
}
```

#### Optional Fields

```json
{
  "subscription_id": "string",
  "amount": "decimal",
  "payment_method": "wallet|mpesa|card",
  "phone_number": "string",
  "description": "string"
}
```

### Field Descriptions

| Field             | Type    | Required | Description                                                                |
| ----------------- | ------- | -------- | -------------------------------------------------------------------------- |
| `subscription_id` | string  | Yes      | Unique identifier for the subscription                                     |
| `amount`          | decimal | Yes      | Payment amount (must be positive)                                          |
| `payment_method`  | string  | No       | Payment method: `wallet`, `mpesa`, or `card` (default: `wallet`)           |
| `phone_number`    | string  | Yes\*    | Phone number for M-Pesa payments (required if `payment_method` is `mpesa`) |
| `description`     | string  | No       | Payment description (default: "Subscription payment")                      |

### Response Examples

#### Wallet Payment Success

```json
{
  "status": "success",
  "message": "Subscription payment processed successfully using wallet",
  "data": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "subscription_id": "sub_12345",
    "amount": 5000.0,
    "payment_method": "wallet",
    "remaining_balance": 15000.0
  }
}
```

#### M-Pesa Payment Initiated

```json
{
  "status": "success",
  "message": "M-Pesa payment initiated successfully. Please check your phone for the payment prompt.",
  "data": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "subscription_id": "sub_12345",
    "amount": 5000.0,
    "payment_method": "mpesa",
    "checkout_request_id": "ws_CO_123456789",
    "merchant_request_id": "12345-12345678-1",
    "response_code": "0",
    "response_description": "Success. Request accepted for processing",
    "customer_message": "Success. Request accepted for processing"
  }
}
```

#### Card Payment Initiated

```json
{
  "status": "success",
  "message": "Card payment initiated successfully",
  "data": {
    "transaction_id": "SUB_sub_12345_1705312200",
    "subscription_id": "sub_12345",
    "amount": 5000.0,
    "payment_method": "card",
    "note": "Card payment processing is not yet implemented"
  }
}
```

### Error Responses

#### Missing Required Fields

```json
{
  "error": "Missing required fields: subscription_id, amount"
}
```

#### Invalid Payment Method

```json
{
  "error": "Invalid payment method. Supported methods: wallet, mpesa, card"
}
```

#### Missing Phone Number for M-Pesa

```json
{
  "error": "Phone number is required for M-Pesa payments"
}
```

#### Invalid Amount

```json
{
  "error": "Amount must be positive"
}
```

#### Insufficient Wallet Balance

```json
{
  "error": "Insufficient wallet balance",
  "current_balance": 1000.0,
  "required_amount": 5000.0
}
```

#### Wallet Account Not Found

```json
{
  "error": "Wallet account not found"
}
```

---

## 2. Get Subscription Payment History

### Endpoint

```
GET /api/accounts/subscriptions/history/
```

### Description

Retrieve subscription payment history for the authenticated user.

### Query Parameters

| Parameter        | Type    | Required | Description                                                |
| ---------------- | ------- | -------- | ---------------------------------------------------------- |
| `page`           | integer | No       | Page number for pagination (default: 1)                    |
| `page_size`      | integer | No       | Number of items per page (default: 20, max: 100)           |
| `status`         | string  | No       | Filter by payment status: `completed`, `pending`, `failed` |
| `payment_method` | string  | No       | Filter by payment method: `wallet`, `mpesa`, `card`        |
| `start_date`     | string  | No       | Filter payments from this date (YYYY-MM-DD)                |
| `end_date`       | string  | No       | Filter payments until this date (YYYY-MM-DD)               |

### Response Example

```json
{
  "status": "success",
  "message": "Subscription payment history retrieved successfully",
  "data": {
    "payments": [
      {
        "transaction_id": "SUB_sub_12345_1705312200",
        "subscription_id": "sub_12345",
        "amount": "5000.00",
        "currency": "KES",
        "payment_method": "mpesa",
        "status": "completed",
        "description": "Subscription payment via M-Pesa - QK123456789",
        "created_at": "2024-01-15T10:29:45Z",
        "completed_at": "2024-01-15T10:30:00Z",
        "mpesa_receipt_number": "QK123456789",
        "phone_number": "254700123456"
      },
      {
        "transaction_id": "SUB_sub_12346_1705225800",
        "subscription_id": "sub_12346",
        "amount": "3000.00",
        "currency": "KES",
        "payment_method": "wallet",
        "status": "completed",
        "description": "Subscription payment using wallet",
        "created_at": "2024-01-14T09:30:00Z",
        "completed_at": "2024-01-14T09:30:00Z"
      }
    ],
    "pagination": {
      "current_page": 1,
      "total_pages": 3,
      "total_items": 45,
      "page_size": 20,
      "has_next": true,
      "has_previous": false
    },
    "summary": {
      "total_payments": 45,
      "total_amount": "225000.00",
      "completed_payments": 42,
      "pending_payments": 2,
      "failed_payments": 1
    }
  }
}
```

---

## 3. Calculate Subscription Fees

### Endpoint

```
GET /api/accounts/subscriptions/fees/
```

### Description

Calculate subscription fees and charges for a given amount.

### Query Parameters

| Parameter        | Type    | Required | Description                                            |
| ---------------- | ------- | -------- | ------------------------------------------------------ |
| `amount`         | decimal | Yes      | Base amount for fee calculation                        |
| `payment_method` | string  | No       | Payment method for fee calculation (default: `wallet`) |

### Response Example

```json
{
  "status": "success",
  "message": "Subscription fees calculated successfully",
  "data": {
    "base_amount": "5000.00",
    "payment_method": "mpesa",
    "fee_breakdown": {
      "platform_fee": "0.00",
      "mpesa_fee": "25.00",
      "total_fees": "25.00"
    },
    "total_amount": "5025.00",
    "currency": "KES",
    "fee_percentage": "0.5",
    "notes": [
      "Platform subscription payments have no platform fees",
      "M-Pesa charges apply for mobile payments"
    ]
  }
}
```

---

## 4. Payment Flow Diagrams

### Wallet Payment Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as Payment API
    participant DB as Database
    participant PW as Platform Webhook

    U->>API: POST /subscriptions/payment/
    Note over API: {subscription_id, amount, payment_method: "wallet"}

    API->>DB: Check wallet balance
    alt Sufficient balance
        API->>DB: Deduct amount from wallet
        API->>DB: Create transaction record
        API->>PW: Send platform webhook notification
        API-->>U: Payment successful response
    else Insufficient balance
        API-->>U: Insufficient balance error
    end
```

### M-Pesa Payment Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as Payment API
    participant MP as M-Pesa API
    participant DB as Database
    participant PW as Platform Webhook

    U->>API: POST /subscriptions/payment/
    Note over API: {subscription_id, amount, payment_method: "mpesa", phone_number}

    API->>DB: Create pending transaction
    API->>MP: Initiate STK Push
    MP-->>API: STK Push response
    API-->>U: Payment initiated response

    Note over U,MP: User enters M-Pesa PIN

    MP->>API: STK Push callback
    API->>DB: Update transaction to completed
    API->>PW: Send platform webhook notification
    API-->>U: Payment completed (via webhook)
```

---

## 5. Platform Webhook Integration

### Webhook Notification

When a subscription payment is successful, the platform automatically sends a webhook notification to the configured platform webhook URL.

### Webhook Payload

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

### Webhook Headers

```
Content-Type: application/json
User-Agent: Ohospital-Payment-Platform/1.0
X-Platform-ID: ohospital_payment
X-Notification-Signature: <hmac-sha256-signature>
X-Notification-Timestamp: <unix-timestamp>
```

---

## 6. Implementation Examples

### Python Example (Requests)

```python
import requests
import json

# Configuration
BASE_URL = "https://your-domain.com/api/accounts/subscriptions"
JWT_TOKEN = "your_jwt_token"

headers = {
    "Authorization": f"Bearer {JWT_TOKEN}",
    "Content-Type": "application/json"
}

# Process subscription payment
def process_subscription_payment(subscription_id, amount, payment_method="wallet", phone_number=None):
    payload = {
        "subscription_id": subscription_id,
        "amount": str(amount),
        "payment_method": payment_method
    }

    if payment_method == "mpesa" and phone_number:
        payload["phone_number"] = phone_number

    response = requests.post(
        f"{BASE_URL}/payment/",
        headers=headers,
        json=payload
    )

    return response.json()

# Get payment history
def get_payment_history(page=1, page_size=20):
    params = {
        "page": page,
        "page_size": page_size
    }

    response = requests.get(
        f"{BASE_URL}/history/",
        headers=headers,
        params=params
    )

    return response.json()

# Calculate fees
def calculate_fees(amount, payment_method="wallet"):
    params = {
        "amount": str(amount),
        "payment_method": payment_method
    }

    response = requests.get(
        f"{BASE_URL}/fees/",
        headers=headers,
        params=params
    )

    return response.json()

# Usage examples
if __name__ == "__main__":
    # Process wallet payment
    result = process_subscription_payment("sub_12345", 5000.00, "wallet")
    print("Wallet payment result:", result)

    # Process M-Pesa payment
    result = process_subscription_payment("sub_12346", 3000.00, "mpesa", "254700123456")
    print("M-Pesa payment result:", result)

    # Get payment history
    history = get_payment_history()
    print("Payment history:", history)

    # Calculate fees
    fees = calculate_fees(5000.00, "mpesa")
    print("Fee calculation:", fees)
```

### JavaScript Example (Fetch)

```javascript
// Configuration
const BASE_URL = "https://your-domain.com/api/accounts/subscriptions";
const JWT_TOKEN = "your_jwt_token";

const headers = {
  Authorization: `Bearer ${JWT_TOKEN}`,
  "Content-Type": "application/json",
};

// Process subscription payment
async function processSubscriptionPayment(
  subscriptionId,
  amount,
  paymentMethod = "wallet",
  phoneNumber = null
) {
  const payload = {
    subscription_id: subscriptionId,
    amount: amount.toString(),
    payment_method: paymentMethod,
  };

  if (paymentMethod === "mpesa" && phoneNumber) {
    payload.phone_number = phoneNumber;
  }

  const response = await fetch(`${BASE_URL}/payment/`, {
    method: "POST",
    headers: headers,
    body: JSON.stringify(payload),
  });

  return await response.json();
}

// Get payment history
async function getPaymentHistory(page = 1, pageSize = 20) {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });

  const response = await fetch(`${BASE_URL}/history/?${params}`, {
    method: "GET",
    headers: headers,
  });

  return await response.json();
}

// Calculate fees
async function calculateFees(amount, paymentMethod = "wallet") {
  const params = new URLSearchParams({
    amount: amount.toString(),
    payment_method: paymentMethod,
  });

  const response = await fetch(`${BASE_URL}/fees/?${params}`, {
    method: "GET",
    headers: headers,
  });

  return await response.json();
}

// Usage examples
async function main() {
  try {
    // Process wallet payment
    const walletResult = await processSubscriptionPayment(
      "sub_12345",
      5000.0,
      "wallet"
    );
    console.log("Wallet payment result:", walletResult);

    // Process M-Pesa payment
    const mpesaResult = await processSubscriptionPayment(
      "sub_12346",
      3000.0,
      "mpesa",
      "254700123456"
    );
    console.log("M-Pesa payment result:", mpesaResult);

    // Get payment history
    const history = await getPaymentHistory();
    console.log("Payment history:", history);

    // Calculate fees
    const fees = await calculateFees(5000.0, "mpesa");
    console.log("Fee calculation:", fees);
  } catch (error) {
    console.error("Error:", error);
  }
}

main();
```

### cURL Examples

#### Process Wallet Payment

```bash
curl -X POST "https://your-domain.com/api/accounts/subscriptions/payment/" \
  -H "Authorization: Bearer your_jwt_token" \
  -H "Content-Type: application/json" \
  -d '{
    "subscription_id": "sub_12345",
    "amount": "5000.00",
    "payment_method": "wallet"
  }'
```

#### Process M-Pesa Payment

```bash
curl -X POST "https://your-domain.com/api/accounts/subscriptions/payment/" \
  -H "Authorization: Bearer your_jwt_token" \
  -H "Content-Type: application/json" \
  -d '{
    "subscription_id": "sub_12345",
    "amount": "5000.00",
    "payment_method": "mpesa",
    "phone_number": "254700123456"
  }'
```

#### Get Payment History

```bash
curl -X GET "https://your-domain.com/api/accounts/subscriptions/history/?page=1&page_size=20" \
  -H "Authorization: Bearer your_jwt_token"
```

#### Calculate Fees

```bash
curl -X GET "https://your-domain.com/api/accounts/subscriptions/fees/?amount=5000.00&payment_method=mpesa" \
  -H "Authorization: Bearer your_jwt_token"
```

---

## 7. Error Handling

### Common Error Codes

| HTTP Status | Error Code               | Description                                   |
| ----------- | ------------------------ | --------------------------------------------- |
| 400         | `MISSING_FIELDS`         | Required fields are missing                   |
| 400         | `INVALID_PAYMENT_METHOD` | Unsupported payment method                    |
| 400         | `INVALID_AMOUNT`         | Amount is invalid or negative                 |
| 400         | `INSUFFICIENT_BALANCE`   | Insufficient wallet balance                   |
| 400         | `WALLET_NOT_FOUND`       | User wallet account not found                 |
| 400         | `MPESA_ERROR`            | M-Pesa service error                          |
| 401         | `UNAUTHORIZED`           | Invalid or missing JWT token                  |
| 403         | `FORBIDDEN`              | User not authorized for subscription payments |
| 404         | `SUBSCRIPTION_NOT_FOUND` | Subscription ID not found                     |
| 500         | `INTERNAL_ERROR`         | Internal server error                         |

### Error Response Format

```json
{
  "error": "Error code or message",
  "message": "Detailed error description",
  "details": {
    "field": "Additional error details"
  }
}
```

---

## 8. Best Practices

### 1. Payment Processing

- Always validate payment amounts before processing
- Implement proper error handling for all payment methods
- Use idempotent operations to prevent duplicate payments
- Log all payment attempts for audit purposes

### 2. Security

- Always use HTTPS for API communication
- Validate JWT tokens on every request
- Implement rate limiting to prevent abuse
- Sanitize all input data

### 3. Webhook Handling

- Verify webhook signatures to ensure authenticity
- Implement idempotent webhook processing
- Return appropriate HTTP status codes
- Log webhook processing for debugging

### 4. Error Handling

- Implement comprehensive error handling
- Provide meaningful error messages
- Log errors for monitoring and debugging
- Implement retry logic for transient failures

### 5. Testing

- Test all payment methods thoroughly
- Test error scenarios and edge cases
- Verify webhook notifications
- Test with different amounts and currencies

---

## 9. Rate Limits

The subscription API implements rate limiting to prevent abuse:

- **Payment Processing**: 10 requests per minute per user
- **History Retrieval**: 60 requests per minute per user
- **Fee Calculation**: 120 requests per minute per user

Rate limit headers are included in responses:

```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 9
X-RateLimit-Reset: 1642234567
```

---

## 10. Monitoring and Support

### Health Check

```http
GET /api/health
```

### API Status

```http
GET /api/status
```

### Support Information

For subscription API support:

- Check API documentation and examples
- Review error logs and response codes
- Contact platform support with transaction IDs
- Monitor webhook delivery status

---

_This guide provides comprehensive documentation for implementing subscription payments with the Ohospital Payment Platform. Ensure proper testing and security measures are implemented for production use._
