# Frontend Checkout Implementation Guide

> **SYSTEM-WIDE MEMORY NOTE**: When creating frontend implementation guides, include ONLY endpoints, data examples, responses, and expected flows. DO NOT include frontend code (JavaScript, React, etc.).

## Overview

This guide provides frontend developers with all the necessary API endpoints, request payloads, and response types to implement the checkout session system for subscription payments, upgrades, and renewals.

## 🔐 Authentication

All endpoints require Bearer token authentication:

```javascript
headers: {
  'Authorization': 'Bearer YOUR_ACCESS_TOKEN',
  'Content-Type': 'application/json'
}
```

## 📋 API Endpoints

### 1. **Get Available Subscription Plans**

**Endpoint:** `GET /api/v1/public/subscription-plans/`
**Authentication:** Not required
**Purpose:** Get available subscription plans for display

**Request:**

```javascript
GET /api/v1/public/subscription-plans/
```

**Response:**

```javascript
[
  {
    id: "550e8400-e29b-41d4-a716-446655440000",
    name: "Basic Plan",
    tier: "tier1",
    price_per_month: "9.99",
    included_users: 1,
    included_stores: 1,
    extra_user_price: "5.00",
    extra_store_price: "10.00",
    features: {
      inventory_management: true,
      sales_tracking: true,
      basic_reporting: true,
    },
    description: "Perfect for small pharmacies",
  },
  {
    id: "550e8400-e29b-41d4-a716-446655440001",
    name: "Professional Plan",
    tier: "tier2",
    price_per_month: "29.99",
    included_users: 5,
    included_stores: 2,
    extra_user_price: "5.00",
    extra_store_price: "10.00",
    features: {
      inventory_management: true,
      sales_tracking: true,
      advanced_reporting: true,
      multi_store_support: true,
    },
    description: "Ideal for growing pharmacies",
  },
];
```

### 2. **Get Current Subscription**

**Endpoint:** `GET /api/v1/tenant-subscriptions/`
**Authentication:** Required
**Purpose:** Get current tenant's subscription details

**Request:**

```javascript
GET /api/v1/tenant-subscriptions/
```

**Response:**

```javascript
{
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "tenant_name": "City Pharmacy",
      "plan": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "Basic Plan",
        "tier": "tier1",
        "price_per_month": "9.99",
        "included_users": 1,
        "included_stores": 1
      },
      "status": "active",
      "current_period_start": "2024-01-01T00:00:00Z",
      "current_period_end": "2024-02-01T00:00:00Z",
      "users_limit": 1,
      "stores_limit": 1,
      "extra_users": 0,
      "extra_stores": 0,
      "next_billing_date": "2024-02-01T00:00:00Z",
      "last_payment_amount": "9.99",
      "last_payment_date": "2024-01-01T10:30:00Z"
    }
  ]
}
```

### 3. **Get Upgrade Options**

**Endpoint:** `GET /api/v1/subscription/upgrade-options/`
**Authentication:** Required
**Purpose:** Get available upgrade options for current subscription

**Request:**

```javascript
GET /api/v1/subscription/upgrade-options/
```

**Response:**

```javascript
{
  "current_plan": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Basic Plan",
    "price_per_month": "9.99",
    "included_users": 1,
    "included_stores": 1
  },
  "available_plans": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "Professional Plan",
      "price_per_month": "29.99",
      "included_users": 5,
      "included_stores": 2,
      "features": [
        "inventory_management",
        "sales_tracking",
        "advanced_reporting",
        "multi_store_support"
      ]
    }
  ],
  "current_usage": {
    "users": 2,
    "stores": 1,
    "users_limit": 1,
    "stores_limit": 1
  }
}
```

### 4. **Create Checkout Session**

**Endpoint:** `POST /api/v1/checkout/create-session/`
**Authentication:** Required
**Purpose:** Create checkout session for upgrade or renewal

**Request (Upgrade):**

```javascript
{
  "action_type": "upgrade",
  "plan_id": "550e8400-e29b-41d4-a716-446655440001",
  "billing_cycle": "monthly",
  "payment_method": "stripe",
  "coupon_code": "WELCOME10"
}
```

**Request (Renewal):**

```javascript
{
  "action_type": "renewal",
  "billing_cycle": "annual",
  "payment_method": "stripe",
  "auto_renew": true
}
```

**Request Parameters:**

- `action_type` (required): `"upgrade"` or `"renewal"`
- `plan_id` (required for upgrade): UUID of the new plan
- `billing_cycle` (optional): `"monthly"` or `"annual"` (default: `"monthly"`)
- `payment_method` (optional): Payment method (default: `"stripe"`)
- `auto_renew` (optional): Boolean for auto-renewal (default: `true`)
- `coupon_code` (optional): Discount coupon code
- `renewal_type` (optional): `"standard"` or `"early"` (default: `"standard"`)

**Response (Upgrade):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "client_secret": "pi_1234567890abcdef_secret_12345678",
  "amount": "26.99",
  "currency": "USD",
  "action_type": "upgrade",
  "plan_name": "Professional Plan",
  "billing_cycle": "monthly",
  "payment_url": "https://checkout.stripe.com/pay/cs_1234567890abcdef",
  "expires_at": "2024-01-15T11:30:00Z",
  "pricing_breakdown": {
    "base_plan_cost": "29.99",
    "extra_users_cost": "5.00",
    "extra_stores_cost": "0.00",
    "subtotal": "34.99",
    "discount_amount": "8.00",
    "total_amount": "26.99",
    "currency": "USD",
    "billing_cycle": "monthly",
    "coupon_code": "WELCOME10",
    "usage_breakdown": {
      "current_users": 2,
      "current_stores": 1,
      "included_users": 5,
      "included_stores": 2,
      "extra_users": 0,
      "extra_stores": 0
    }
  },
  "invoice_preview": {
    "invoice_number": "INV-UPGRADE-550e8400-20240115",
    "billing_date": "2024-01-15",
    "due_date": "2024-02-14",
    "line_items": [
      {
        "description": "Professional Plan - Base Plan",
        "quantity": 1,
        "unit_price": "29.99",
        "total": "29.99",
        "type": "base_plan"
      },
      {
        "description": "Extra Users (1 user)",
        "quantity": 1,
        "unit_price": "5.00",
        "total": "5.00",
        "type": "extra_users"
      }
    ],
    "summary": {
      "subtotal": "34.99",
      "discount": "8.00",
      "tax": "0.00",
      "total": "26.99"
    }
  }
}
```

**Response (Renewal):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "client_secret": "pi_1234567890abcdef_secret_12345678",
  "amount": "287.90",
  "currency": "USD",
  "action_type": "renewal",
  "plan_name": "Basic Plan",
  "billing_cycle": "annual",
  "payment_url": "https://checkout.stripe.com/pay/cs_1234567890abcdef",
  "expires_at": "2024-01-15T11:30:00Z",
  "pricing_breakdown": {
    "base_plan_cost": "287.90",
    "extra_users_cost": "0.00",
    "extra_stores_cost": "0.00",
    "subtotal": "287.90",
    "discount_amount": "0.00",
    "total_amount": "287.90",
    "currency": "USD",
    "billing_cycle": "annual"
  },
  "invoice_preview": {
    "invoice_number": "INV-RENEW-550e8400-20240115",
    "billing_date": "2024-01-15",
    "due_date": "2024-02-14",
    "line_items": [
      {
        "description": "Basic Plan - Annual Renewal",
        "quantity": 1,
        "unit_price": "287.90",
        "total": "287.90",
        "type": "renewal"
      }
    ],
    "summary": {
      "subtotal": "287.90",
      "discount": "0.00",
      "tax": "0.00",
      "total": "287.90"
    }
  }
}
```

### 5. **Get Checkout Session Details**

**Endpoint:** `GET /api/v1/checkout/session-details/`
**Authentication:** Required
**Purpose:** Get checkout session details by ID

**Request:**

```javascript
GET /api/v1/checkout/session-details/?checkout_session_id=cs_1234567890abcdef
```

**Query Parameters:**

- `checkout_session_id` (required): Checkout session ID

**Response:**

```javascript
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "checkout_session_id": "cs_1234567890abcdef",
  "tenant_name": "City Pharmacy",
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "action_type": "upgrade",
  "plan_name": "Professional Plan",
  "amount": "26.99",
  "currency": "USD",
  "status": "pending",
  "payment_intent_id": "",
  "external_reference": "",
  "expires_at": "2024-01-15T11:30:00Z",
  "is_expired": false,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "metadata": {
    "billing_cycle": "monthly",
    "coupon_code": "WELCOME10",
    "renewal_type": "standard"
  }
}
```

### 6. **Process Payment**

**Endpoint:** `POST /api/v1/checkout/process-payment/`
**Authentication:** Required
**Purpose:** Process payment for checkout session using payment gateway

**Request (Stripe/Card):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "stripe",
  "payment_data": {}
}
```

**Request (M-Pesa):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "mpesa",
  "payment_data": {
    "phone_number": "+254700000000"
  }
}
```

**Request (Wallet):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "wallet",
  "payment_data": {}
}
```

**Request Parameters:**

- `checkout_session_id` (required): Checkout session ID
- `payment_method` (required): Payment method (`stripe`, `mpesa`, `card`, `wallet`)
- `payment_data` (optional): Payment method specific data
  - **M-Pesa**: `phone_number` (required) - Phone number in international format
  - **Stripe/Card/Wallet**: No additional data required

**Response:**

```javascript
{
  "status": "success",
  "data": {
    "transaction_id": "tx_1234567890",
    "payment_status": "processing",
    "external_reference": "cs_1234567890abcdef",
    "amount": "99.99",
    "currency": "USD",
    "payment_method": "stripe",
    "checkout_request_id": "ws_CO_1234567890",
    "merchant_request_id": "12345-12345678-1",
    "main_transaction_id": "tx_1234567890"
  },
  "message": "Payment processed successfully"
}
```

### 7. **Manual Payment Status Check**

**Endpoint:** `POST /api/v1/checkout/check-payment-status/`
**Authentication:** Required
**Purpose:** Manually check payment status with payment gateway when webhooks fail or are delayed

**Request:**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "transaction_id": "tx_1234567890"  // Optional if stored in session metadata
}
```

**Request Parameters:**

- `checkout_session_id` (required): Checkout session ID
- `transaction_id` (optional): Transaction ID from payment gateway (if not provided, will use ID stored in session metadata)

**Response (Success):**

```javascript
{
  "status": "success",
  "payment_status": "completed",
  "transaction_id": "tx_1234567890",
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "mpesa",
  "amount": "29.99",
  "currency": "USD",
  "message": "Payment completed successfully. Status: completed",
  "microservice_response": {
    "data": {
      "status": "completed",
      "transaction_id": "tx_1234567890",
      "amount": "29.99"
    }
  }
}
```

**Response (Pending):**

```javascript
{
  "status": "pending",
  "payment_status": "processing",
  "transaction_id": "tx_1234567890",
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "mpesa",
  "amount": "29.99",
  "currency": "USD",
  "message": "Payment is still processing. Status: processing",
  "microservice_response": {
    "data": {
      "status": "processing",
      "transaction_id": "tx_1234567890"
    }
  }
}
```

**Response (Failed):**

```javascript
{
  "error": "Failed to check payment status with payment gateway",
  "details": "Microservice connection timeout",
  "transaction_id": "tx_1234567890"
}
```

### 8. **Confirm Payment (Updated)**

**Endpoint:** `POST /api/v1/checkout/confirm-payment/`
**Authentication:** Required
**Purpose:** Final verification and subscription update. This endpoint now serves as a "manual webhook" that:

- Verifies payment status with payment gateway
- Updates subscription (upgrade/renewal) if payment is confirmed
- Completes the checkout process

**Request (Upgrade):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "transaction_id": "tx_1234567890",
  "action_type": "upgrade",
  "plan_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

**Request (Renewal):**

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "transaction_id": "tx_1234567890",
  "action_type": "renewal"
}
```

**Request Parameters:**

- `checkout_session_id` (required): Checkout session ID
- `transaction_id` (required): Transaction ID from payment gateway response
- `action_type` (required): `"upgrade"` or `"renewal"`
- `plan_id` (required for upgrade): UUID of the new plan
- `external_reference` (optional): External transaction reference

**Response (Upgrade):**

```javascript
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "action_type": "upgrade",
  "plan_name": "Professional Plan",
  "status": "active",
  "next_billing_date": "2024-02-15T00:00:00Z",
  "amount_paid": "26.99",
  "currency": "USD",
  "invoice_number": "INV-UPGRADE-550e8400-20240115103000",
  "message": "Subscription upgraded successfully"
}
```

**Response (Renewal):**

```javascript
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "action_type": "renewal",
  "plan_name": "Basic Plan",
  "status": "active",
  "next_billing_date": "2025-01-15T00:00:00Z",
  "amount_paid": "287.90",
  "currency": "USD",
  "invoice_number": "INV-RENEW-550e8400-20240115103000",
  "message": "Subscription renewed successfully"
}
```

**Response (Payment Not Completed):**

```javascript
{
  "error": "Payment not completed. Current status: processing",
  "payment_status": "processing",
  "transaction_id": "tx_1234567890",
  "microservice_response": {
    "data": {
      "status": "processing",
      "transaction_id": "tx_1234567890"
    }
  }
}
```

### 9. **Get WebSocket Connection Info**

**Endpoint:** `GET /api/v1/checkout/{checkout_session_id}/websocket-info/`
**Authentication:** Required
**Purpose:** Get WebSocket connection information for real-time updates

**Request:**

```javascript
GET /api/v1/checkout/cs_1234567890abcdef/websocket-info/
```

**Response:**

```javascript
{
  "websocket_url": "ws://localhost:8001/ws/checkout/cs_1234567890abcdef/",
  "checkout_session_id": "cs_1234567890abcdef",
  "status": "pending",
  "expires_at": "2024-01-15T10:30:00Z"
}
```

### 10. **Get Payment History**

**Endpoint:** `GET /api/v1/subscription-payments/history/`
**Authentication:** Required
**Purpose:** Get subscription payment history

**Request:**

```javascript
GET /api/v1/subscription-payments/history/?page=1&page_size=20&status=completed&payment_method=mpesa
```

**Query Parameters:**

- `page` (optional): Page number (default: 1)
- `page_size` (optional): Items per page, max 100 (default: 20)
- `status` (optional): Filter by status (`completed`, `pending`, `failed`)
- `payment_method` (optional): Filter by method (`wallet`, `mpesa`, `card`)
- `start_date` (optional): Filter from date (YYYY-MM-DD)
- `end_date` (optional): Filter to date (YYYY-MM-DD)

**Response:**

```javascript
{
  "status": "success",
  "message": "Subscription payment history retrieved successfully",
  "data": {
    "payments": [
      {
        "transaction_id": "SUB_sub_12345_1705312200",
        "subscription_id": "sub_12345",
        "amount": "26.99",
        "currency": "USD",
        "payment_method": "stripe",
        "status": "completed",
        "description": "Subscription upgrade payment - Session: cs_1234567890abcdef",
        "created_at": "2024-01-15T10:29:45Z",
        "completed_at": "2024-01-15T10:30:00Z",
        "external_reference": "txn_123456789"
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
      "total_amount": "1250.00",
      "completed_payments": 42,
      "pending_payments": 2,
      "failed_payments": 1
    }
  }
}
```

## 🚨 Error Responses

### Payment Processing Errors

**Payment Gateway Errors:**

```javascript
{
  "status": "error",
  "message": "Payment processing failed: insufficient_balance"
}
```

**Payment Method Specific Errors:**

```javascript
// M-Pesa phone number missing
{
  "error": "phone_number is required for M-Pesa payments"
}

// Invalid payment method
{
  "error": "Invalid payment_method. Must be stripe, mpesa, card, or wallet"
}

// Insufficient wallet balance
{
  "error": "Insufficient wallet balance",
  "current_balance": "1000.00",
  "required_amount": "5000.00"
}
```

### Common Error Formats

**400 Bad Request:**

```javascript
{
  "error": "Invalid action_type. Must be upgrade or renewal"
}
```

**401 Unauthorized:**

```javascript
{
  "error": "Authentication required"
}
```

**403 Forbidden:**

```javascript
{
  "error": "Unauthorized access to checkout session"
}
```

**404 Not Found:**

```javascript
{
  "error": "Checkout session not found"
}
```

**500 Internal Server Error:**

```javascript
{
  "error": "Internal server error"
}
```

### Specific Error Cases

**Session Expired:**

```javascript
{
  "error": "Checkout session expired"
}
```

**Invalid Payment Method:**

```javascript
{
  "error": "Invalid payment method: invalid_method"
}
```

**Plan Not Found:**

```javascript
{
  "error": "Plan not found or inactive"
}
```

**Insufficient Balance:**

```javascript
{
  "error": "Insufficient wallet balance",
  "current_balance": "1000.00",
  "required_amount": "5000.00"
}
```

**Manual Status Check Errors:**

```javascript
// Transaction ID required
{
  "error": "Transaction ID required for manual status check of mpesa payment",
  "payment_method": "mpesa",
  "requires_transaction_id": true
}

// Payment not completed
{
  "error": "Payment not completed. Current status: processing",
  "payment_status": "processing",
  "transaction_id": "tx_1234567890",
  "microservice_response": {
    "data": {
      "status": "processing",
      "transaction_id": "tx_1234567890"
    }
  }
}

// Microservice error
{
  "error": "Failed to verify payment status with payment gateway",
  "details": "Microservice connection timeout",
  "transaction_id": "tx_1234567890"
}
```

## 🔄 Expected Implementation Flow

### **Complete Payment Flow Overview**

The checkout process follows a **two-step approach** with optional manual status checking:

1. **Step 1: Process Payment** - Send payment to gateway and get transaction ID
2. **Step 2: [Optional] Manual Status Check** - Verify payment status when webhooks fail
3. **Step 3: Confirm Payment** - Use transaction ID to update subscription

**Flow Diagram:**

```
Create Session → Process Payment → [Manual Status Check] → Confirm Payment → Success
     ↓              ↓                        ↓                    ↓
  Session ID   Transaction ID      Completed/Processing    Update Subscription
```

**Payment Status Handling:**

- **`completed`** (Wallet payments): Immediately proceed to confirmation
- **`processing`** (M-Pesa payments): Wait for webhook or use manual status check
- **`failed`**: Show error and allow retry

**Manual Status Check Scenarios:**

- **Webhook Failure**: When payment gateway doesn't send webhook confirmation
- **Delayed Webhooks**: When webhooks are delayed and user needs immediate confirmation
- **Admin Intervention**: When manual verification is needed for troubleshooting

### **WebSocket Integration Flow**

**Real-time Updates:**

1. **Connect to WebSocket** using URL from `/api/v1/checkout/{session_id}/websocket-info/`
2. **Receive Status Updates** for payment processing
3. **Handle Completion** when payment is confirmed
4. **Handle Errors** for failed payments

**WebSocket Message Types:**

- `connection_established`: WebSocket connection confirmed
- `initial_status`: Current session status
- `payment_status_update`: Real-time payment status updates
- `checkout_completed`: Final completion notification
- `checkout_failed`: Payment failure notification

### **Payment Method Specific Flows**

**Stripe/Card Payments:**

1. Create session with `payment_method: "stripe"`
2. Process payment (immediate response)
3. If `payment_status: "completed"`, confirm immediately
4. If `payment_status: "processing"`, wait for webhook

**M-Pesa Payments:**

1. Create session with `payment_method: "mpesa"`
2. Process payment with phone number in `payment_data.phone_number`
3. Receive `payment_status: "processing"`
4. **Option A**: Wait for webhook notification (automatic)
5. **Option B**: Use manual status check if webhook fails or is delayed
6. Confirm payment when status becomes "completed"

**Manual Status Check for M-Pesa:**

- Call `/api/v1/checkout/check-payment-status/` with transaction ID
- Retry with exponential backoff if payment still processing
- Proceed to confirmation when status is "completed"

**Wallet Payments:**

1. Create session with `payment_method: "wallet"`
2. Process payment (immediate completion)
3. Receive `payment_status: "completed"`
4. Confirm payment immediately

### **Error Handling Flow**

**Payment Failures:**

1. Display error message from response
2. Provide retry option
3. Allow payment method change
4. Show specific guidance for error type

**Manual Status Check Failures:**

1. **Transaction ID Missing**: Prompt user to provide transaction ID
2. **Payment Still Processing**: Continue polling with exponential backoff
3. **Microservice Errors**: Show retry option with delay
4. **Payment Not Found**: Verify transaction ID and session details

**Session Expiration:**

1. Check session expiry before processing
2. Create new session if expired
3. Update UI with new session details

**Network Errors:**

1. Implement retry mechanism
2. Show offline status
3. Queue operations for retry
4. Provide manual refresh option

## 🔧 TypeScript Types

```typescript
// Subscription Plan
interface SubscriptionPlan {
  id: string;
  name: string;
  tier: "tier1" | "tier2" | "tier3";
  price_per_month: string;
  included_users: number;
  included_stores: number;
  extra_user_price: string;
  extra_store_price: string;
  features: Record<string, boolean>;
  description: string;
}

// Checkout Session
interface CheckoutSession {
  checkout_session_id: string;
  client_secret: string;
  amount: string;
  currency: string;
  action_type: "upgrade" | "renewal";
  plan_name: string;
  billing_cycle: "monthly" | "annual";
  payment_url: string;
  expires_at: string;
  pricing_breakdown: PricingBreakdown;
  invoice_preview: InvoicePreview;
}

// Pricing Breakdown
interface PricingBreakdown {
  base_plan_cost: string;
  extra_users_cost: string;
  extra_stores_cost: string;
  subtotal: string;
  discount_amount: string;
  total_amount: string;
  currency: string;
  billing_cycle: string;
  coupon_code?: string;
  usage_breakdown?: UsageBreakdown;
}

// Payment Processing Response
interface PaymentProcessingResponse {
  status: "success" | "error";
  data: {
    transaction_id: string;
    payment_status: "completed" | "processing" | "failed";
    external_reference: string;
    amount: string;
    currency: string;
    payment_method: string;
    checkout_request_id?: string;
    merchant_request_id?: string;
    main_transaction_id?: string;
  };
  message: string;
}

// Payment Confirmation
interface PaymentConfirmation {
  subscription_id: string;
  action_type: "upgrade" | "renewal";
  plan_name: string;
  status: string;
  next_billing_date: string;
  amount_paid: string;
  currency: string;
  invoice_number: string;
  message: string;
}

// Manual Payment Status Check
interface ManualStatusCheckRequest {
  checkout_session_id: string;
  transaction_id?: string;
}

interface ManualStatusCheckResponse {
  status: "success" | "pending";
  payment_status: "completed" | "processing" | "failed";
  transaction_id: string;
  checkout_session_id: string;
  payment_method: string;
  amount: string;
  currency: string;
  message: string;
  microservice_response: {
    data: {
      status: string;
      transaction_id: string;
      amount?: string;
    };
  };
}

interface ManualStatusCheckError {
  error: string;
  details?: string;
  transaction_id?: string;
  payment_method?: string;
  requires_transaction_id?: boolean;
  payment_status?: string;
  microservice_response?: any;
}

// Error Response
interface ErrorResponse {
  error: string;
  [key: string]: any;
}

// WebSocket Message
interface WebSocketMessage {
  type: string;
  checkout_session_id: string;
  timestamp: string;
  [key: string]: any;
}
```

This comprehensive guide provides everything needed to implement the checkout session system, including all endpoints, payloads, responses, error handling, and expected flows.
