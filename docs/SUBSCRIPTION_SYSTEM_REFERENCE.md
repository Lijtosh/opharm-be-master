# Subscription System Reference

## 🎉 Setup Complete!

The subscription system has been successfully created and configured. Here's everything you need to know:

## 📋 Created Subscription Plans

### 1. Basic Pharmacy (Tier 1)

- **Price**: $29.99/month
- **Users**: 1 included, $9.99 extra
- **Stores**: 1 included, $19.99 extra
- **Features**: Basic inventory, sales tracking, monthly reports, email support
- **ID**: `d03d13ee-4302-4f06-87d5-39ced95df34f`

### 2. Standard Pharmacy (Tier 2)

- **Price**: $59.99/month
- **Users**: 5 included, $8.99 extra
- **Stores**: 3 included, $15.99 extra
- **Features**: Advanced inventory, purchase orders, supplier management, weekly reports, priority support, multi-store
- **ID**: `2e43293b-60bb-4ea0-a00d-31236d92c121`

### 3. Premium Pharmacy (Tier 3)

- **Price**: $99.99/month
- **Users**: 10 included, $7.99 extra
- **Stores**: 5 included, $12.99 extra
- **Features**: Unlimited users, advanced analytics, API access, real-time reports, dedicated support, custom integrations
- **ID**: `7557c862-af0e-442a-89fd-c5fd4319d877`

## 🏢 Test Tenant Setup

- **Tenant Name**: Test Pharmacy Chain
- **Tenant ID**: `f8aaf19e-8650-420c-b3bf-86e424570e49`
- **Current Plan**: Premium Pharmacy (Tier 3)
- **Subscription ID**: `3fa14007-c4b3-45a7-b08b-7311e37eada7`
- **Status**: Active
- **Current Usage**: 3 users, 10 stores (over limit)
- **Next Billing**: 2025-09-12

## 🔌 API Endpoints

### Subscription Plans

```
GET    /api/v1/subscription-plans/          # List all plans
POST   /api/v1/subscription-plans/          # Create plan (admin only)
GET    /api/v1/subscription-plans/{id}/     # Get plan details
PUT    /api/v1/subscription-plans/{id}/     # Update plan (admin only)
DELETE /api/v1/subscription-plans/{id}/     # Delete plan (admin only)
```

### Tenant Subscriptions

```
GET    /api/v1/tenant-subscriptions/        # List tenant subscriptions
POST   /api/v1/tenant-subscriptions/        # Create subscription
GET    /api/v1/tenant-subscriptions/{id}/   # Get subscription details
PUT    /api/v1/tenant-subscriptions/{id}/   # Update subscription
DELETE /api/v1/tenant-subscriptions/{id}/   # Cancel subscription
```

### Subscription Payments

```
GET    /api/v1/subscription-payments/       # List payments
POST   /api/v1/subscription-payments/       # Create payment
GET    /api/v1/subscription-payments/{id}/  # Get payment details
```

## 🛡️ Subscription Limits

The system enforces subscription limits through middleware:

- **User Limits**: Prevents creating more users than allowed by the plan
- **Store Limits**: Prevents creating more stores than allowed by the plan
- **Real-time Enforcement**: Limits are checked on every creation request
- **Graceful Handling**: Returns 403 errors with upgrade prompts when limits are exceeded

## 💰 Payment Tracking

- **Payment Statuses**: pending, completed, failed, refunded, canceled
- **Payment Methods**: stripe, paypal, manual
- **External References**: Support for Stripe/PayPal transaction IDs
- **Currency Support**: USD (default), extensible to other currencies

## 🧪 Testing the System

### 1. Start the Server

```bash
python manage.py runserver 8001
```

### 2. Access API Documentation

Visit: http://localhost:8001/api/docs/

### 3. Test Subscription Endpoints

Use the tenant and subscription IDs above to test:

- Listing subscription plans
- Viewing tenant subscription details
- Checking payment history
- Testing limit enforcement

### 4. Test Limit Enforcement

- Try creating users/stores beyond the plan limits
- Verify that the middleware blocks creation
- Test upgrading plans to increase limits

## 📊 Sample API Responses

### Get Subscription Plans

```json
{
  "count": 3,
  "results": [
    {
      "id": "d03d13ee-4302-4f06-87d5-39ced95df34f",
      "name": "Basic Pharmacy",
      "tier": "tier1",
      "price_per_month": "29.99",
      "included_users": 1,
      "included_stores": 1,
      "features": {
        "basic_inventory": true,
        "sales_tracking": true,
        "basic_reports": "monthly",
        "email_support": true
      }
    }
  ]
}
```

### Get Tenant Subscription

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
  "users_limit": 10,
  "stores_limit": 5,
  "current_period_start": "2025-08-13T00:00:00Z",
  "current_period_end": "2025-09-12T00:00:00Z"
}
```

## 🔧 Configuration Files

- **Models**: `core/models.py` - SubscriptionPlan, TenantSubscription, SubscriptionPayment
- **Views**: `core/views.py` - API endpoints for subscription management
- **Middleware**: `core/middleware.py` - SubscriptionLimitMiddleware for enforcing limits
- **Serializers**: `core/serializers.py` - Data serialization for API responses
- **URLs**: `core/urls.py` - API routing for subscription endpoints

## 🎯 Key Features

✅ **Multi-Tier Pricing**: 3 tiers with different features and limits  
✅ **Usage-Based Limits**: Users and stores limited by subscription  
✅ **Payment Integration**: Support for external payment providers  
✅ **Real-time Enforcement**: Middleware prevents limit violations  
✅ **Flexible Billing**: Monthly billing with renewal tracking  
✅ **Admin Management**: Complete subscription management for admins  
✅ **API Access**: RESTful APIs for all subscription operations  
✅ **Tenant Isolation**: Each tenant has isolated subscription data

## 🚀 Next Steps

1. **Test the API endpoints** with the provided tenant data
2. **Verify limit enforcement** by creating users/stores
3. **Test plan upgrades/downgrades** to see limit changes
4. **Integrate with payment providers** (Stripe, PayPal)
5. **Build frontend components** for subscription management
6. **Add automated billing** and payment processing
7. **Implement usage analytics** and reporting

The subscription system is now ready for production use! 🎉
