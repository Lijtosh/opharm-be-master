# Frontend Subscription & Billing Implementation Guide

## Overview

Complete implementation guide for the subscription and billing system, covering trial to upgrade to renewal with automatic invoice generation 10 days before expiry.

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

- **Endpoint**: `GET /api/v1/subscription-plans/`
- **Purpose**: Retrieve all available subscription plans for display
- **Authentication**: Required
- **Response**: List of subscription plans with pricing, features, and limits
- **Limitations**: Only returns active plans

### **2. Get Current Subscription**

- **Endpoint**: `GET /api/v1/tenant-subscriptions/current/`
- **Purpose**: Get current tenant's subscription details and usage
- **Authentication**: Required
- **Response**: Current subscription status, plan details, usage metrics, billing dates
- **Limitations**: Returns 404 if no subscription exists

### **3. Get Upgrade Options**

- **Endpoint**: `GET /api/v1/subscription/upgrade-options/`
- **Purpose**: Get available upgrade options for current subscription
- **Authentication**: Required
- **Response**: Available plans with pricing breakdown, usage analysis, cost calculations
- **Limitations**: Only shows plans higher than current tier

### **4. Check Renewal Status**

- **Endpoint**: `GET /api/v1/checkout/renewal-status/`
- **Purpose**: Check if renewal is currently allowed (only when invoice exists)
- **Authentication**: Required
- **Response**: Renewal eligibility, days to expiry, renewal invoice details
- **Limitations**:
  - Renewals only allowed 10 days before expiry
  - Requires renewal invoice to exist (generated automatically)
  - Returns specific reason if renewal not allowed

### **5. Create Checkout Session**

- **Endpoint**: `POST /api/v1/checkout/create-session/`
- **Purpose**: Create a checkout session for upgrade or renewal
- **Authentication**: Required
- **Request Payload**:
  - `action_type`: "upgrade" or "renewal"
  - `plan_id`: Required for upgrade, not needed for renewal
  - `billing_cycle`: "monthly" or "annual"
  - `coupon_code`: Optional discount code
  - `renewal_type`: "standard" or "early" (for renewals)
- **Response**: Checkout session details, pricing breakdown, invoice preview
- **Limitations**:
  - Session expires in 1 hour
  - Renewal sessions only created if renewal is allowed
  - One active session per subscription

### **6. Get Checkout Session Details**

- **Endpoint**: `GET /api/v1/checkout/session-details/?checkout_session_id={id}`
- **Purpose**: Get details of a specific checkout session
- **Authentication**: Required
- **Response**: Session status, payment details, metadata
- **Limitations**: Only returns sessions for current tenant

### **7. Confirm Payment**

- **Endpoint**: `POST /api/v1/checkout/confirm-payment/`
- **Purpose**: Confirm payment completion for checkout session
- **Authentication**: Required
- **Request Payload**:
  - `checkout_session_id`: Session ID
  - `payment_intent_id`: Payment gateway reference
  - `payment_method`: Payment method used
  - `transaction_reference`: Optional external reference
- **Response**: Payment confirmation, subscription update details
- **Limitations**: Session must be in "pending" status

### **8. Get Payment History**

- **Endpoint**: `GET /api/v1/subscription-payments/history/`
- **Purpose**: Get payment history for current subscription
- **Authentication**: Required
- **Response**: List of payments with status, amounts, dates
- **Limitations**: Paginated results, only shows payments for current tenant

### **9. Cancel Subscription**

- **Endpoint**: `POST /api/v1/subscription/cancel/`
- **Purpose**: Cancel current subscription
- **Authentication**: Required
- **Request Payload**:
  - `reason`: Optional cancellation reason
  - `immediate`: Boolean for immediate vs end-of-period cancellation
- **Response**: Cancellation confirmation, effective date
- **Limitations**: Cannot cancel already canceled subscriptions

## 🔄 **Implementation Flows**

### **1. Trial to Paid Plan Upgrade Flow**

**Step 1: Display Available Plans**

- Call `GET /api/v1/subscription-plans/` to show all plans
- Call `GET /api/v1/tenant-subscriptions/current/` to get current trial status
- Show upgrade options with current usage

**Step 2: User Selects Plan**

- Call `GET /api/v1/subscription/upgrade-options/` to get pricing breakdown
- Display plan comparison with current usage and costs
- Allow user to select billing cycle (monthly/annual)

**Step 3: Create Checkout Session**

- Call `POST /api/v1/checkout/create-session/` with:
  - `action_type: "upgrade"`
  - `plan_id`: Selected plan ID
  - `billing_cycle`: User's choice
- Handle any validation errors (insufficient funds, plan restrictions)

**Step 4: Process Payment**

- Integrate with payment gateway (Stripe, M-Pesa, etc.)
- Collect payment method and process transaction
- Get payment intent ID from gateway

**Step 5: Confirm Payment**

- Call `POST /api/v1/checkout/confirm-payment/` with payment details
- Handle success: Show confirmation, update UI
- Handle failure: Show error, allow retry

**Step 6: Update Subscription Display**

- Refresh subscription data
- Show new plan details and billing information

### **2. Renewal Flow**

**Step 1: Check Renewal Eligibility**

- Call `GET /api/v1/checkout/renewal-status/` to check if renewal is allowed
- If not allowed, show reason and expected availability date
- If allowed, show renewal invoice details

**Step 2: User Initiates Renewal**

- Call `POST /api/v1/checkout/create-session/` with:
  - `action_type: "renewal"`
  - `billing_cycle`: User's choice
- System validates renewal eligibility again

**Step 3: Process Renewal Payment**

- Same payment processing as upgrade flow
- Payment amount comes from pre-generated renewal invoice

**Step 4: Confirm Renewal**

- Call `POST /api/v1/checkout/confirm-payment/` with payment details
- System marks renewal invoice as paid
- Subscription period is extended

**Step 5: Update Display**

- Refresh subscription data
- Show new expiry date and next billing information

### **3. Subscription Status Monitoring**

**Daily Checks**

- Call `GET /api/v1/tenant-subscriptions/current/` to get current status
- For trial subscriptions: Check if expiring within 7 days
- For active subscriptions: Call `GET /api/v1/checkout/renewal-status/` to check renewal availability

**User Notifications**

- Trial expiring soon: Show upgrade prompts
- Renewal available: Show renewal button with invoice amount
- Renewal not available: Show countdown to renewal availability
- Subscription expired: Show reactivation options

## 🚨 **Error Scenarios & Limitations**

### **Renewal Restrictions**

- **Early Renewal Attempt**: Renewals only allowed 10 days before expiry
- **No Renewal Invoice**: Invoices generated automatically by Celery task
- **Expired Subscription**: Cannot renew expired subscriptions
- **Inactive Subscription**: Must be active to renew

### **Upgrade Restrictions**

- **Plan Downgrade**: Cannot downgrade through upgrade endpoint
- **Insufficient Payment**: Payment must cover upgrade cost
- **Usage Limits**: Cannot exceed plan limits without payment

### **Payment Limitations**

- **Session Expiry**: Checkout sessions expire in 1 hour
- **Duplicate Sessions**: Only one active session per subscription
- **Payment Methods**: Limited to configured payment gateways

### **General Limitations**

- **Authentication Required**: All endpoints require valid authentication
- **Tenant Isolation**: Users can only access their own subscription data
- **Rate Limiting**: API calls may be rate limited
- **Data Consistency**: Subscription changes may take time to propagate

## 📱 **User Experience Guidelines**

### **Trial Users**

- Show clear upgrade path with plan comparison
- Display trial expiry countdown
- Provide upgrade incentives (discounts, features)

### **Active Subscribers**

- Show current usage vs limits
- Display renewal availability clearly
- Provide billing history and payment methods

### **Expiring Subscriptions**

- Clear renewal timeline (10 days before expiry)
- Automatic invoice generation notification
- Grace period handling for expired subscriptions

### **Error Handling**

- Clear error messages for all scenarios
- Retry mechanisms for failed payments
- Support contact for complex issues

## 🔧 **Integration Requirements**

### **Payment Gateway Integration**

- Support for multiple payment methods (Stripe, M-Pesa, Wallet)
- Secure payment processing
- Webhook handling for payment confirmations

### **Authentication**

- JWT token-based authentication
- Token refresh mechanisms
- Session management

### **Real-time Updates**

- WebSocket or polling for subscription status changes
- Real-time usage updates
- Payment status notifications

### **Analytics & Tracking**

- Conversion tracking for upgrades
- Renewal rate monitoring
- Payment success/failure tracking

## 📊 **Response Data Structures**

### **Subscription Plan Response**

- Plan ID, name, tier, pricing
- Included users/stores limits
- Extra usage pricing
- Feature list and descriptions
- Active status

### **Current Subscription Response**

- Subscription ID and status
- Current plan details
- Usage metrics (current vs limits)
- Billing period dates
- Payment history summary

### **Upgrade Options Response**

- Available plans with pricing
- Usage breakdown analysis
- Cost calculations for upgrades
- Discount opportunities
- Billing cycle options

### **Renewal Status Response**

- Renewal eligibility boolean
- Days until expiry
- Renewal invoice details (if available)
- Reason for ineligibility (if applicable)
- Expected availability date

### **Checkout Session Response**

- Session ID and expiry time
- Action type (upgrade/renewal)
- Pricing breakdown
- Invoice preview
- Payment requirements

### **Payment Confirmation Response**

- Payment success status
- Subscription update details
- New billing information
- Invoice number
- Next billing date

## 🎯 **Key Implementation Points**

### **Renewal System Logic**

- Renewals are **ONLY** allowed when a renewal invoice exists
- Renewal invoices are generated automatically 10 days before expiry
- Users cannot renew early or after expiry
- Clear messaging about renewal availability timeline

### **Payment Flow Security**

- All payment operations require valid checkout sessions
- Sessions expire after 1 hour for security
- Payment confirmations must match session details
- Webhook validation for payment gateway callbacks

### **Error Handling Strategy**

- Specific error messages for each failure scenario
- Graceful degradation when services are unavailable
- Retry mechanisms for transient failures
- Clear user guidance for resolution

### **Performance Considerations**

- Cache subscription data where appropriate
- Implement pagination for large data sets
- Use efficient polling for status updates
- Optimize API calls to minimize latency

This implementation guide provides the complete roadmap for building the frontend subscription and billing system, with clear endpoints, payloads, responses, and user flows while respecting the controlled renewal system that only allows renewals when invoices are generated 10 days before expiry.
