# Tenant Subscription Frontend Implementation Plan

## 🎯 **Overview**

This document outlines the complete subscription system implementation for the tenant frontend, including all API endpoints, data structures, and user flows.

---

## 📋 **1. Subscription Plans Management**

### **1.1 View Available Plans**

**Endpoint:** `GET /api/v1/public/subscription-plans/`

**Description:** Display all available subscription plans to tenants (no authentication required)

**Use Cases:**

- Pricing page for new tenants
- Plan comparison for existing tenants
- Plan upgrade/downgrade selection

**Response:**

```json
[
  {
    "id": "d03d13ee-4302-4f06-87d5-39ced95df34f",
    "name": "Basic Pharmacy",
    "tier": "tier1",
    "price_per_month": "29.99",
    "included_users": 1,
    "included_stores": 1,
    "extra_user_price": "9.99",
    "extra_store_price": "19.99",
    "features": {
      "basic_inventory": true,
      "sales_tracking": true,
      "basic_reports": "monthly",
      "email_support": true
    },
    "description": "Perfect for small independent pharmacies"
  }
]
```

---

## 🏢 **2. Current Subscription Management**

### **2.1 View Current Subscription**

**Endpoint:** `GET /api/v1/tenant-subscriptions/`

**Description:** Get the tenant's current subscription details

**Use Cases:**

- Dashboard showing current plan
- Subscription status monitoring
- Usage tracking

**Response:**

```json
{
  "id": "3fa14007-c4b3-45a7-b08b-7311e37eada7",
  "tenant": "f8aaf19e-8650-420c-b3bf-86e424570e49",
  "tenant_name": "Test Pharmacy Chain",
  "plan": {
    "id": "7557c862-af0e-442a-89fd-c5fd4319d877",
    "name": "Premium Pharmacy",
    "tier": "tier3",
    "price_per_month": "99.99"
  },
  "status": "active",
  "current_period_start": "2025-08-13T00:00:00Z",
  "current_period_end": "2025-09-12T00:00:00Z",
  "users_limit": 10,
  "stores_limit": 5,
  "extra_users": 0,
  "extra_stores": 0,
  "next_billing_date": "2025-09-12T00:00:00Z",
  "last_payment_amount": "99.99",
  "last_payment_date": "2025-08-13T00:00:00Z"
}
```

### **2.2 Update Subscription**

**Endpoint:** `PUT /api/v1/tenant-subscriptions/{id}/`

**Description:** Change the tenant's subscription plan

**Use Cases:**

- Plan upgrades/downgrades
- Adding extra users/stores
- Changing billing cycle

**Request Body:**

```json
{
  "plan_id": "7557c862-af0e-442a-89fd-c5fd4319d877",
  "extra_users": 2,
  "extra_stores": 1,
  "next_billing_date": "2025-09-12T00:00:00Z"
}
```

### **2.3 Cancel Subscription**

**Endpoint:** `DELETE /api/v1/tenant-subscriptions/{id}/`

**Description:** Cancel the current subscription

**Use Cases:**

- Account cancellation
- Service termination
- Plan changes

---

## 💰 **3. Payment Management**

### **3.1 View Payment History**

**Endpoint:** `GET /api/v1/subscription-payments/`

**Description:** Get all payment records for the tenant

**Use Cases:**

- Payment history page
- Invoice tracking
- Financial reporting

**Response:**

```json
[
  {
    "id": "2f966aff-b677-4fc2-a40e-c81197aae3c",
    "amount": "99.99",
    "currency": "USD",
    "status": "completed",
    "payment_method": "stripe",
    "paid_at": "2025-08-13T10:30:00Z",
    "external_reference": "pi_3OqK8v2eZvKYlo2C1gQ12345",
    "notes": "Monthly subscription payment"
  }
]
```

### **3.2 Create Payment**

**Endpoint:** `POST /api/v1/subscription-payments/`

**Description:** Record a new payment (for manual payments or adjustments)

**Use Cases:**

- Manual payment entry
- Payment adjustments
- Credit applications

**Request Body:**

```json
{
  "amount": "99.99",
  "currency": "USD",
  "payment_method": "manual",
  "external_reference": "INVOICE-001",
  "notes": "Manual payment for August"
}
```

---

## 📊 **4. Usage Monitoring**

### **4.1 Current Usage Status**

**Endpoint:** `GET /api/v1/tenant-subscriptions/{id}/usage/`

**Description:** Get current usage vs limits for users and stores

**Use Cases:**

- Usage dashboard
- Limit warnings
- Upgrade prompts

**Response:**

```json
{
  "subscription_id": "3fa14007-c4b3-45a7-b08b-7311e37eada7",
  "current_usage": {
    "users": {
      "used": 8,
      "limit": 10,
      "extra": 0,
      "total_limit": 10,
      "percentage": 80
    },
    "stores": {
      "used": 4,
      "limit": 5,
      "extra": 0,
      "total_limit": 5,
      "percentage": 80
    }
  },
  "limits": {
    "users_limit": 10,
    "stores_limit": 5,
    "extra_users": 0,
    "extra_stores": 0
  },
  "status": "within_limits"
}
```

---

## 🔄 **5. Subscription Workflows**

### **5.1 Plan Upgrade Flow**

1. **Display current plan** → `GET /api/v1/tenant-subscriptions/`
2. **Show available plans** → `GET /api/v1/public/subscription-plans/`
3. **Calculate new pricing** → Frontend calculation
4. **Confirm upgrade** → `PUT /api/v1/tenant-subscriptions/{id}/`
5. **Process payment** → `POST /api/v1/subscription-payments/`

### **5.2 Plan Downgrade Flow**

1. **Display current plan** → `GET /api/v1/tenant-subscriptions/`
2. **Show downgrade options** → `GET /api/v1/public/subscription-plans/`
3. **Warn about data loss** → Frontend validation
4. **Confirm downgrade** → `PUT /api/v1/tenant-subscriptions/{id}/`
5. **Schedule change** → Set next billing date

### **5.3 Add Extra Users/Stores**

1. **Check current usage** → `GET /api/v1/tenant-subscriptions/{id}/usage/`
2. **Calculate additional cost** → Frontend calculation
3. **Confirm addition** → `PUT /api/v1/tenant-subscriptions/{id}/`
4. **Process payment** → `POST /api/v1/subscription-payments/`

---

## 🎨 **6. Frontend Components**

### **6.1 Subscription Dashboard**

- Current plan display
- Usage meters (users/stores)
- Next billing date
- Payment status
- Quick actions (upgrade/downgrade)

### **6.2 Pricing Page**

- Plan comparison table
- Feature highlights
- Pricing calculator
- Upgrade/downgrade buttons

### **6.3 Payment History**

- Payment list with filters
- Invoice downloads
- Payment status indicators
- Payment method management

### **6.4 Usage Monitoring**

- Real-time usage meters
- Limit warnings
- Upgrade suggestions
- Usage analytics

---

## 🔐 **7. Authentication & Permissions**

### **7.1 Required Headers**

```http
Authorization: Bearer <jwt_token>
Content-Type: application/json
X-Store-Code: <store_code>  # For store-specific operations
```

### **7.2 Permission Levels**

- **Tenant Owner**: Full access to all subscription operations
- **Tenant Admin**: Can view and modify subscription settings
- **Regular User**: Can view current subscription and usage

---

## 📱 **8. User Experience Flows**

### **8.1 New Tenant Onboarding**

1. **Sign up** → Create tenant account
2. **Choose plan** → Select from available plans
3. **Set up payment** → Configure payment method
4. **Activate subscription** → Start using the service

### **8.2 Existing Tenant Management**

1. **Dashboard view** → Monitor current usage
2. **Plan optimization** → Review and adjust plans
3. **Payment management** → Handle billing and payments
4. **Usage monitoring** → Track resource utilization

---

## 🚨 **9. Error Handling**

### **9.1 Common Error Responses**

```json
{
  "error": "Subscription limit exceeded",
  "message": "You have reached your user limit. Please upgrade your plan.",
  "code": "SUBSCRIPTION_LIMIT_EXCEEDED"
}
```

### **9.2 Error Scenarios**

- **403 Forbidden**: Insufficient permissions
- **400 Bad Request**: Invalid subscription data
- **404 Not Found**: Subscription not found
- **402 Payment Required**: Payment processing failed

---

## 🔧 **10. Integration Points**

### **10.1 Payment Providers**

- **Stripe**: Primary payment processor
- **PayPal**: Alternative payment method
- **Manual**: For offline payments

### **10.2 Notification System**

- **Email alerts**: Billing reminders, usage warnings
- **In-app notifications**: Limit approaching, payment due
- **SMS alerts**: Critical billing issues

### **10.3 Analytics Integration**

- **Usage tracking**: Monitor resource utilization
- **Billing analytics**: Revenue and payment metrics
- **User behavior**: Plan selection patterns

---

## 📈 **11. Monitoring & Alerts**

### **11.1 Usage Alerts**

- **80% usage warning**: Notify when approaching limits
- **95% usage critical**: Urgent upgrade prompts
- **Limit exceeded**: Immediate action required

### **11.2 Billing Alerts**

- **Payment due**: Remind before billing date
- **Payment failed**: Immediate notification
- **Subscription expiring**: Renewal reminders

---

## 🎯 **12. Implementation Priority**

### **Phase 1: Core Functionality**

1. ✅ Public subscription plans endpoint
2. 🔄 Current subscription viewing
3. 🔄 Basic payment history
4. 🔄 Usage monitoring

### **Phase 2: Management Features**

1. 🔄 Plan upgrades/downgrades
2. 🔄 Payment processing
3. 🔄 Usage alerts
4. 🔄 Billing management

### **Phase 3: Advanced Features**

1. 🔄 Analytics dashboard
2. 🔄 Advanced notifications
3. 🔄 Multi-payment methods
4. 🔄 Usage optimization

---

## 📋 **13. Testing Checklist**

### **13.1 API Testing**

- [ ] Public plans endpoint accessibility
- [ ] Subscription CRUD operations
- [ ] Payment processing
- [ ] Usage calculations
- [ ] Error handling

### **13.2 Frontend Testing**

- [ ] Plan comparison display
- [ ] Usage meter accuracy
- [ ] Payment flow completion
- [ ] Responsive design
- [ ] User permission levels

### **13.3 Integration Testing**

- [ ] Payment provider integration
- [ ] Email notification delivery
- [ ] Usage limit enforcement
- [ ] Billing cycle accuracy

---

This implementation plan provides a complete roadmap for building a robust subscription management system for tenant frontends. 🚀
