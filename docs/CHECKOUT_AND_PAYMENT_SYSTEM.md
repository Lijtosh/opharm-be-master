# Checkout and Payment System

## 🎯 Overview

The checkout and payment system provides a complete solution for subscription upgrades, plan changes, and payment processing. It includes checkout session creation, payment confirmation, and subscription management.

## 🔄 **Payment Flow**

### **Complete Payment Process**

```
User Action → Checkout Session → Payment Gateway → Payment Confirmation → Subscription Update
```

### **Step-by-Step Flow**

#### **1. User Initiates Upgrade**

- User selects a new plan
- System calculates pricing
- Creates checkout session

#### **2. Checkout Session Creation**

- Validates plan and pricing
- Creates payment intent
- Returns checkout URL

#### **3. Payment Processing**

- User completes payment
- Payment gateway processes transaction
- Returns payment confirmation

#### **4. Subscription Update**

- Verifies payment
- Updates subscription plan
- Creates payment record
- Activates new features

## 📋 **API Endpoints**

### **1. Create Checkout Session**

**Endpoint:** `POST /api/v1/checkout/create-session/`

**Purpose:** Create a checkout session for subscription upgrade or plan change

**Request Body:**

```json
{
  "plan_id": "550e8400-e29b-41d4-a716-446655440000",
  "payment_method": "stripe",
  "billing_cycle": "monthly",
  "auto_renew": true,
  "coupon_code": "WELCOME10"
}
```

**Response:**

```json
{
  "checkout_session_id": "cs_1234567890",
  "client_secret": "pi_1234567890_secret_abc123",
  "amount": "29.99",
  "currency": "USD",
  "plan_name": "Professional Plan",
  "billing_cycle": "monthly",
  "payment_url": "https://checkout.stripe.com/pay/cs_1234567890",
  "expires_at": "2024-01-15T11:30:00Z",
  "pricing_breakdown": {
    "base_plan_cost": "29.99",
    "extra_users_cost": "0.00",
    "extra_stores_cost": "0.00",
    "subtotal": "29.99",
    "discount_amount": "3.00",
    "total_amount": "26.99",
    "currency": "USD",
    "billing_cycle": "monthly",
    "coupon_code": "WELCOME10",
    "usage_breakdown": {
      "current_users": 1,
      "current_stores": 1,
      "included_users": 5,
      "included_stores": 3,
      "extra_users": 0,
      "extra_stores": 0
    }
  }
}
```

### **2. Confirm Payment**

**Endpoint:** `POST /api/v1/checkout/confirm-payment/`

**Purpose:** Confirm payment and activate subscription after successful checkout

**Request Body:**

```json
{
  "checkout_session_id": "cs_1234567890",
  "payment_intent_id": "pi_1234567890",
  "payment_method": "stripe",
  "external_reference": "txn_1234567890"
}
```

**Response:**

```json
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
  "plan_name": "Professional Plan",
  "status": "active",
  "next_billing_date": "2024-02-15T10:30:00Z",
  "amount_paid": "26.99",
  "currency": "USD",
  "message": "Payment confirmed and subscription activated"
}
```

### **3. Get Upgrade Options**

**Endpoint:** `GET /api/v1/subscription/upgrade-options/`

**Purpose:** Get available plans for subscription upgrade

**Response:**

```json
{
  "current_plan": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Trial Plan",
    "tier": "tier1",
    "price_per_month": "0.00",
    "status": "trial"
  },
  "available_plans": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "Basic Plan",
      "tier": "tier1",
      "price_per_month": "19.99",
      "included_users": 2,
      "included_stores": 1,
      "features": {
        "reports": "basic",
        "support": "email"
      },
      "description": "Perfect for small pharmacies"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "name": "Professional Plan",
      "tier": "tier2",
      "price_per_month": "49.99",
      "included_users": 5,
      "included_stores": 3,
      "features": {
        "reports": "advanced",
        "support": "priority"
      },
      "description": "Ideal for growing pharmacies"
    }
  ],
  "upgrade_options": {
    "monthly": {
      "discount": "0%",
      "price_multiplier": 1
    },
    "annual": {
      "discount": "20%",
      "price_multiplier": 0.8
    }
  }
}
```

### **4. Cancel Subscription**

**Endpoint:** `POST /api/v1/subscription/cancel/`

**Purpose:** Cancel subscription (effective at end of current period)

**Request Body:**

```json
{
  "reason": "Too expensive",
  "feedback": "Would like more features for the price",
  "effective_date": "end_of_period"
}
```

**Response:**

```json
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "canceled",
  "effective_date": "2024-02-15T10:30:00Z",
  "message": "Subscription will be canceled at the end of the current period"
}
```

## 💰 **Pricing Calculation**

### **Pricing Logic**

The system calculates pricing based on:

1. **Base Plan Cost**: Monthly price of the selected plan
2. **Billing Cycle**: Monthly or annual (20% discount for annual)
3. **Extra Usage**: Additional users/stores beyond plan limits
4. **Coupon Discounts**: Applied percentage or fixed amount discounts

### **Pricing Formula**

```
Base Cost = Plan Price × Billing Cycle Multiplier
Extra Users Cost = (Current Users - Included Users) × Extra User Price
Extra Stores Cost = (Current Stores - Included Stores) × Extra Store Price
Subtotal = Base Cost + Extra Users Cost + Extra Stores Cost
Discount = Apply Coupon Logic
Total = Subtotal - Discount
```

### **Billing Cycles**

- **Monthly**: Full price, billed monthly
- **Annual**: 20% discount, billed annually

### **Coupon System**

Currently supported coupons:

- **WELCOME10**: 10% discount for new customers
- **ANNUAL20**: 20% discount for annual billing

## 🔧 **Implementation Details**

### **Checkout Session Creation**

```python
def create_checkout_session(request):
    # 1. Validate user and subscription
    # 2. Get new plan details
    # 3. Calculate pricing
    # 4. Create payment intent
    # 5. Return checkout session
```

### **Payment Confirmation**

```python
def confirm_payment(request):
    # 1. Verify payment with gateway
    # 2. Update subscription plan
    # 3. Create payment record
    # 4. Activate new features
```

### **Pricing Calculation**

```python
def calculate_plan_pricing(current_subscription, new_plan, billing_cycle, coupon_code):
    # 1. Calculate base cost
    # 2. Apply billing cycle multiplier
    # 3. Calculate extra usage costs
    # 4. Apply coupon discounts
    # 5. Return pricing breakdown
```

## 🛡️ **Security Features**

### **Payment Security**

- **Payment Intent Verification**: Verify payment with payment gateway
- **Session Expiration**: Checkout sessions expire after 1 hour
- **Idempotency**: Prevent duplicate payments
- **Audit Trail**: Complete payment history tracking

### **Data Protection**

- **Encrypted Payment Data**: Sensitive data encrypted at rest
- **Secure Communication**: HTTPS for all payment endpoints
- **Token-based Authentication**: Bearer token required for all endpoints

## 🔄 **Integration Points**

### **Payment Gateways**

Currently supports:

- **Stripe**: Primary payment processor
- **PayPal**: Alternative payment method
- **Manual**: For manual payment entry

### **Future Integrations**

- **Square**: Point-of-sale integration
- **QuickBooks**: Accounting integration
- **Xero**: Alternative accounting integration

## 📊 **Usage Examples**

### **Frontend Integration**

```javascript
// 1. Get upgrade options
const upgradeOptions = await fetch("/api/v1/subscription/upgrade-options/", {
  headers: { Authorization: `Bearer ${token}` },
});

// 2. Create checkout session
const checkoutSession = await fetch("/api/v1/checkout/create-session/", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    plan_id: "550e8400-e29b-41d4-a716-446655440001",
    payment_method: "stripe",
    billing_cycle: "monthly",
    coupon_code: "WELCOME10",
  }),
});

// 3. Redirect to payment
window.location.href = checkoutSession.payment_url;

// 4. Confirm payment (after successful payment)
const confirmation = await fetch("/api/v1/checkout/confirm-payment/", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    checkout_session_id: "cs_1234567890",
    payment_intent_id: "pi_1234567890",
    payment_method: "stripe",
  }),
});
```

### **React Component Example**

```jsx
import React, { useState, useEffect } from "react";

const SubscriptionUpgrade = () => {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchUpgradeOptions();
  }, []);

  const handleUpgrade = async (planId) => {
    setLoading(true);
    try {
      const response = await fetch("/api/v1/checkout/create-session/", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          plan_id: planId,
          payment_method: "stripe",
          billing_cycle: "monthly",
        }),
      });

      const session = await response.json();
      window.location.href = session.payment_url;
    } catch (error) {
      console.error("Upgrade failed:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="upgrade-container">
      <h2>Upgrade Your Subscription</h2>
      {plans.map((plan) => (
        <div key={plan.id} className="plan-card">
          <h3>{plan.name}</h3>
          <p>${plan.price_per_month}/month</p>
          <button onClick={() => handleUpgrade(plan.id)} disabled={loading}>
            {loading ? "Processing..." : "Upgrade Now"}
          </button>
        </div>
      ))}
    </div>
  );
};
```

## 🧪 **Testing**

### **Test Scenarios**

1. **Trial to Paid Upgrade**

   ```bash
   curl -X POST "http://localhost:8001/api/v1/checkout/create-session/" \
        -H "Authorization: Bearer <token>" \
        -H "Content-Type: application/json" \
        -d '{
          "plan_id": "550e8400-e29b-41d4-a716-446655440001",
          "payment_method": "stripe",
          "billing_cycle": "monthly"
        }'
   ```

2. **Plan Change with Coupon**

   ```bash
   curl -X POST "http://localhost:8001/api/v1/checkout/create-session/" \
        -H "Authorization: Bearer <token>" \
        -H "Content-Type: application/json" \
        -d '{
          "plan_id": "550e8400-e29b-41d4-a716-446655440002",
          "payment_method": "stripe",
          "billing_cycle": "annual",
          "coupon_code": "ANNUAL20"
        }'
   ```

3. **Payment Confirmation**
   ```bash
   curl -X POST "http://localhost:8001/api/v1/checkout/confirm-payment/" \
        -H "Authorization: Bearer <token>" \
        -H "Content-Type: application/json" \
        -d '{
          "checkout_session_id": "cs_1234567890",
          "payment_intent_id": "pi_1234567890",
          "payment_method": "stripe"
        }'
   ```

## 🎯 **Benefits**

### **For Users**

- ✅ **Seamless Upgrade**: One-click plan upgrades
- ✅ **Transparent Pricing**: Clear pricing breakdown
- ✅ **Multiple Payment Methods**: Stripe, PayPal, manual
- ✅ **Coupon Support**: Discount codes for savings
- ✅ **Flexible Billing**: Monthly or annual options

### **For System**

- ✅ **Secure Payments**: Payment gateway integration
- ✅ **Audit Trail**: Complete payment history
- ✅ **Automated Billing**: Recurring payment support
- ✅ **Revenue Tracking**: Detailed payment analytics
- ✅ **Scalable**: Handles multiple payment methods

## 🔮 **Future Enhancements**

### **Planned Features**

1. **Recurring Payments**: Automatic billing setup
2. **Payment Methods**: Save payment methods for future use
3. **Invoice Generation**: Automatic invoice creation
4. **Refund Processing**: Automated refund handling
5. **Tax Calculation**: Automatic tax calculation
6. **Multi-Currency**: Support for multiple currencies

### **Advanced Features**

1. **Usage-Based Billing**: Pay-per-use pricing models
2. **Tiered Pricing**: Volume-based discounts
3. **Custom Plans**: Build-your-own plan options
4. **Affiliate System**: Referral-based discounts
5. **Loyalty Program**: Points-based rewards

## 📝 **Summary**

The checkout and payment system provides:

✅ **Complete Payment Flow**: From checkout to subscription activation
✅ **Multiple Payment Methods**: Stripe, PayPal, manual payments
✅ **Flexible Pricing**: Monthly/annual billing with discounts
✅ **Coupon System**: Support for promotional codes
✅ **Security**: Payment verification and data protection
✅ **Audit Trail**: Complete payment history tracking
✅ **Scalable**: Ready for multiple payment gateways
✅ **User-Friendly**: Simple upgrade and payment process

This comprehensive system ensures secure, transparent, and user-friendly subscription management for the pharmacy management platform.
