# Frontend Subscription & Billing Implementation Guide

## Overview

This guide provides the essential API endpoints and data structures for implementing the subscription and billing system frontend. The system covers the complete lifecycle from trial to upgrade to renewal with automatic invoice generation 10 days before expiry.

## 🔄 **Complete Subscription Lifecycle**

```mermaid
graph TD
    A[User Signs Up] --> B[Trial Subscription]
    B --> C{Trial Expires}
    C -->|Paid Plan| D[Upgrade to Paid Plan]
    C -->|No Payment| E[Subscription Expired]
    D --> F[Active Paid Subscription]
    F --> G[10 Days Before Expiry]
    G --> H[Renewal Invoice Generated]
    H --> I[Renewal Available]
    I --> J[User Renews]
    J --> K[Subscription Extended]
    I --> L[No Renewal]
    L --> M[Subscription Expires]
```

## 📋 **API Endpoints Reference**

### **1. Get Available Plans**

```http
GET /api/v1/subscription-plans/
```

**Purpose**: Retrieve all available subscription plans for display

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response Data**:

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Basic Plan",
      "tier": "tier1",
      "price_per_month": "29.99",
      "included_users": 5,
      "included_stores": 2,
      "extra_user_price": "5.00",
      "extra_store_price": "10.00",
      "features": {
        "reports": "monthly",
        "support": "email"
      },
      "is_active": true,
      "description": "Perfect for small pharmacies"
    }
  ]
}
```

### **2. Get Current Subscription**

```http
GET /api/v1/tenant-subscriptions/current/
```

**Purpose**: Get current tenant's subscription details with usage information

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response Data**:

```json
{
  "subscription": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "status": "active",
    "current_period_start": "2024-01-01T00:00:00Z",
    "current_period_end": "2024-02-01T00:00:00Z",
    "users_limit": 5,
    "stores_limit": 2,
    "extra_users": 0,
    "extra_stores": 0,
    "next_billing_date": "2024-02-01T00:00:00Z",
    "last_payment_amount": "29.99",
    "last_payment_date": "2024-01-01T00:00:00Z",
    "plan": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Basic Plan",
      "tier": "tier1",
      "price_per_month": "29.99",
      "included_users": 5,
      "included_stores": 2
    },
    "tenant": {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "name": "City Pharmacy"
    }
  },
  "usage": {
    "current_users": 3,
    "current_stores": 1,
    "user_usage_percentage": 60.0,
    "store_usage_percentage": 50.0
  }
}
```

### **3. Get Upgrade Options**

```http
GET /api/v1/subscription/upgrade-options/
```

**Purpose**: Get available upgrade options for current subscription

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response Data**:

```json
{
  "current_subscription": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "status": "active",
    "plan": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Basic Plan",
      "tier": "tier1"
    }
  },
  "available_plans": [
    {
      "plan": {
        "id": "550e8400-e29b-41d4-a716-446655440003",
        "name": "Pro Plan",
        "tier": "tier2",
        "price_per_month": "49.99",
        "included_users": 10,
        "included_stores": 5
      },
      "pricing": {
        "base_plan_cost": "49.99",
        "extra_users_cost": "0.00",
        "extra_stores_cost": "0.00",
        "subtotal": "49.99",
        "discount_amount": "0.00",
        "total_amount": "49.99",
        "currency": "USD",
        "billing_cycle": "monthly",
        "usage_breakdown": {
          "current_users": 3,
          "current_stores": 1,
          "included_users": 10,
          "included_stores": 5,
          "extra_users": 0,
          "extra_stores": 0
        }
      }
    }
  ],
  "current_usage": {
    "users": 3,
    "stores": 1
  }
}
```

### **4. Check Renewal Status**

```http
GET /api/v1/checkout/renewal-status/
```

**Purpose**: Check if renewal is currently allowed (only when invoice exists)

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response Data**:

```json
{
  "renewal_allowed": true,
  "reason": "Renewal invoice available",
  "days_to_expiry": 8,
  "subscription_status": "active",
  "current_period_end": "2024-02-01T00:00:00Z",
  "renewal_invoice": {
    "invoice_number": "INV-RENEWAL-550e8400-20240122",
    "amount": "29.99",
    "due_date": "2024-02-21",
    "billing_date": "2024-01-22"
  }
}
```

### **5. Create Checkout Session**

```http
POST /api/v1/checkout/create-session/
```

**Purpose**: Create a checkout session for upgrade or renewal

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Payload**:

```json
{
  "action_type": "upgrade",
  "plan_id": "550e8400-e29b-41d4-a716-446655440003",
  "billing_cycle": "monthly",
  "coupon_code": "WELCOME10",
  "renewal_type": "standard"
}
```

**Response Data**:

```json
{
  "checkout_session_id": "cs_1234567890abcdef",
  "client_secret": "pi_1234567890abcdef_secret_12345678",
  "amount": "49.99",
  "currency": "USD",
  "action_type": "upgrade",
  "plan_name": "Pro Plan",
  "billing_cycle": "monthly",
  "payment_url": "https://checkout.stripe.com/pay/cs_1234567890abcdef",
  "expires_at": "2024-01-23T10:30:00Z",
  "pricing_breakdown": {
    "base_plan_cost": "49.99",
    "extra_users_cost": "0.00",
    "extra_stores_cost": "0.00",
    "subtotal": "49.99",
    "discount_amount": "5.00",
    "total_amount": "44.99",
    "currency": "USD",
    "billing_cycle": "monthly",
    "usage_breakdown": {
      "current_users": 3,
      "current_stores": 1,
      "included_users": 10,
      "included_stores": 5,
      "extra_users": 0,
      "extra_stores": 0
    }
  },
  "invoice_preview": {
    "invoice_number": "INV-UPGRADE-550e8400-20240122",
    "billing_date": "2024-01-22",
    "due_date": "2024-02-21",
    "line_items": [
      {
        "description": "Pro Plan - Base Plan",
        "quantity": 1,
        "unit_price": "49.99",
        "total": "49.99",
        "type": "base_plan"
      },
      {
        "description": "Welcome Discount",
        "quantity": 1,
        "unit_price": "-5.00",
        "total": "-5.00",
        "type": "discount"
      }
    ],
    "summary": {
      "subtotal": "49.99",
      "discount": "5.00",
      "tax": "0.00",
      "total": "44.99"
    }
  }
}
```

### **6. Get Checkout Session Details**

```http
GET /api/v1/checkout/session-details/?checkout_session_id=cs_1234567890abcdef
```

**Purpose**: Get details of a specific checkout session

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response Data**:

```json
{
  "session": {
    "id": "550e8400-e29b-41d4-a716-446655440004",
    "checkout_session_id": "cs_1234567890abcdef",
    "tenant_name": "City Pharmacy",
    "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
    "action_type": "upgrade",
    "plan_name": "Pro Plan",
    "amount": "44.99",
    "currency": "USD",
    "status": "pending",
    "payment_intent_id": "pi_1234567890abcdef",
    "external_reference": "",
    "expires_at": "2024-01-23T10:30:00Z",
    "created_at": "2024-01-22T10:30:00Z",
    "updated_at": "2024-01-22T10:30:00Z",
    "is_expired": false,
    "metadata": {
      "plan_id": "550e8400-e29b-41d4-a716-446655440003",
      "billing_cycle": "monthly"
    }
  }
}
```

### **7. Process Checkout Session Payment**

```http
POST /api/v1/checkout/process-payment/
```

**Purpose**: Process payment for a checkout session through the payment gateway

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Payload**:

```json
{
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_method": "mpesa",
  "phone_number": "254700000000",
  "description": "Payment for Pro Plan upgrade"
}
```

**Response Data**:

```json
{
  "status": "processing",
  "message": "Payment initiated successfully",
  "data": {
    "transaction_id": "cs_1234567890abcdef",
    "payment_intent_id": "pi_1234567890abcdef",
    "amount": "44.99",
    "currency": "USD",
    "payment_method": "mpesa",
    "external_reference": "ws_CO_123456789",
    "action_required": "wait_for_webhook"
  }
}
```

### **8. Confirm Payment**

```http
POST /api/v1/checkout/confirm-payment/
```

**Purpose**: Confirm payment completion for checkout session

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Payload**:

```json
{
  "checkout_session_id": "cs_1234567890abcdef",
  "payment_intent_id": "pi_1234567890abcdef",
  "payment_method": "stripe",
  "transaction_reference": "txn_1234567890abcdef"
}
```

**Response Data**:

```json
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "action_type": "upgrade",
  "plan_name": "Pro Plan",
  "status": "completed",
  "next_billing_date": "2024-02-22T00:00:00Z",
  "amount_paid": "44.99",
  "currency": "USD",
  "invoice_number": "INV-UPGRADE-550e8400-20240122",
  "message": "Payment confirmed successfully. Your subscription has been upgraded to Pro Plan."
}
```

### **9. Get Payment History**

```http
GET /api/v1/subscription-payments/history/?page=1&page_size=20
```

**Purpose**: Get payment history for current subscription

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Query Parameters**:

- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `status`: Filter by status (optional)
- `payment_method`: Filter by payment method (optional)

**Response Data**:

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440005",
      "amount": "29.99",
      "currency": "USD",
      "status": "completed",
      "payment_method": "stripe",
      "external_reference": "pi_1234567890abcdef",
      "paid_at": "2024-01-15T10:30:00Z",
      "created_at": "2024-01-15T10:29:45Z",
      "notes": "Monthly subscription payment",
      "invoice_number": "INV-550e8400-20240115"
    }
  ]
}
```

### **11. Cancel Subscription**

```http
POST /api/v1/subscription/cancel/
```

**Purpose**: Cancel current subscription

**Request Headers**:

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Payload**:

```json
{
  "reason": "Switching to different service",
  "immediate": false
}
```

**Response Data**:

```json
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "status": "canceled",
  "cancel_at_period_end": true,
  "canceled_at": "2024-01-22T10:30:00Z",
  "message": "Your subscription has been canceled and will end on 2024-02-01. You can continue using the service until then."
}
```

## 🔄 **Implementation Flows**

### **1. Trial to Paid Plan Upgrade Flow (Checkout Session)**

1. **Get Current Subscription** → `GET /api/v1/tenant-subscriptions/current/`
2. **Get Upgrade Options** → `GET /api/v1/subscription/upgrade-options/`
3. **Create Checkout Session** → `POST /api/v1/checkout/create-session/`
4. **Process Payment** → `POST /api/v1/checkout/process-payment/`
5. **Wait for Webhook** → Payment gateway processes payment
6. **Confirm Payment** → `POST /api/v1/checkout/confirm-payment/`
7. **Update UI** → Refresh subscription data

### **2. Renewal Flow (Checkout Session)**

1. **Check Renewal Status** → `GET /api/v1/checkout/renewal-status/`
2. **Create Renewal Session** → `POST /api/v1/checkout/create-session/`
3. **Process Payment** → `POST /api/v1/checkout/process-payment/`
4. **Wait for Webhook** → Payment gateway processes payment
5. **Confirm Payment** → `POST /api/v1/checkout/confirm-payment/`
6. **Update UI** → Refresh subscription data

### **3. Subscription Status Monitoring**

1. **Get Current Subscription** → `GET /api/v1/tenant-subscriptions/current/`
2. **Check Renewal Status** → `GET /api/v1/checkout/renewal-status/`
3. **Display Status** → Show appropriate UI based on status
4. **Handle Actions** → Enable/disable upgrade/renewal buttons

## 📋 **Payment Processing Flow**

### **Checkout Session Flow (All Payments)**

- **Use for**: Plan upgrades, renewals, all subscription payments
- **Endpoints**: Create session → Process payment → Confirm payment
- **Benefits**: Invoice preview, pricing breakdown, better user experience
- **Flow**: Endpoints 5, 6, 7, 8

## 💳 **How Checkout Session Payment Works**

### **Step-by-Step Process:**

1. **Create Checkout Session** → Get session details and payment URL
2. **Process Payment** → Send payment request to payment gateway
3. **Payment Gateway Processing** → External service handles payment
4. **Webhook Notification** → Payment gateway sends status update
5. **Confirm Payment** → Update subscription and create invoice

### **Payment Methods Supported:**

- **Wallet**: Immediate processing
- **M-Pesa**: Async processing with webhook
- **Card**: Async processing with webhook

### **Payment Flow Types:**

- **Synchronous**: Wallet payments complete immediately
- **Asynchronous**: M-Pesa/Card payments require webhook confirmation

## 🎨 **UI/UX Requirements**

### **1. Subscription Dashboard**

- Display current subscription status
- Show usage statistics
- Display renewal information
- Provide upgrade/renewal actions

### **2. Upgrade Plans Page**

- List available plans
- Show pricing comparison
- Display current usage
- Handle plan selection

### **3. Payment Processing**

- Show payment form
- Display order summary
- Handle payment confirmation
- Show success/error states

### **4. Payment History**

- List payment records
- Show payment details
- Provide filtering options
- Handle pagination

## 🔧 **Error Handling**

### **Common Error Responses**

#### **Authentication Error (401)**

```json
{
  "error": "Authentication required"
}
```

#### **Validation Error (400)**

```json
{
  "error": "payment_method is required"
}
```

#### **Not Found Error (404)**

```json
{
  "error": "No subscription found for tenant"
}
```

#### **Payment Processing Error (400)**

```json
{
  "error": "Payment processing failed",
  "error_code": "INSUFFICIENT_FUNDS"
}
```

#### **Server Error (500)**

```json
{
  "error": "Internal server error"
}
```

### **Error Response Format**

- `error`: Error message
- `error_code`: Error code (optional)
- `details`: Additional details (optional)

## 📱 **Mobile Responsive Requirements**

### **Design Considerations**

- Responsive grid layouts
- Mobile-first navigation
- Touch-friendly buttons
- Readable typography
- Optimized forms

## 🔄 **State Management**

### **Required State**

- Current subscription data
- Available plans
- Checkout session data
- Payment processing status
- Error states
- Loading states

## 🧪 **Testing Requirements**

### **Test Scenarios**

- Subscription upgrade flow
- Renewal process
- Payment processing
- Error handling
- Mobile responsiveness
- Data validation

## 📊 **Analytics & Tracking**

### **Key Events**

- Subscription upgrades
- Renewals
- Payment completions
- Plan selections
- Error occurrences

### **Metrics**

- Conversion rates
- Payment success rates
- User engagement
- Error rates
- Performance metrics

## 🚀 **Implementation Checklist**

### **Phase 1: Core Subscription Management**

- [ ] Implement subscription dashboard
- [ ] Add current subscription display
- [ ] Create usage statistics component
- [ ] Implement subscription status monitoring

### **Phase 2: Upgrade Flow**

- [ ] Build upgrade plans page
- [ ] Implement checkout session creation
- [ ] Add payment processing for upgrades
- [ ] Create payment confirmation flow

### **Phase 3: Renewal Flow**

- [ ] Add renewal status checking
- [ ] Implement renewal checkout session
- [ ] Create renewal payment processing
- [ ] Add renewal confirmation

### **Phase 4: Payment History**

- [ ] Build payment history page
- [ ] Add filtering and pagination
- [ ] Implement payment details view
- [ ] Create payment export functionality

### **Phase 5: Error Handling & UX**

- [ ] Implement comprehensive error handling
- [ ] Add loading states
- [ ] Create success/error notifications
- [ ] Add mobile responsive design

## 📚 **Additional Resources**

### **Backend Documentation**

- API Schema: `/api/schema/`
- Swagger UI: `/swagger/`
- ReDoc: `/redoc/`

### **Payment Gateway Integration**

- Webhook URL: `/api/v1/webhooks/payments/`
- Health Check: `/api/v1/webhooks/health/`

### **Testing Endpoints**

- Test data creation commands available
- Sample payment scenarios documented
- Webhook testing tools provided
