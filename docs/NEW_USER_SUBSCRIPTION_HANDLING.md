# New User Subscription Handling

## 🎯 Overview

This document explains how the system handles subscriptions for new users during the signup process. The system now automatically creates a trial subscription for every new tenant, ensuring they can start using the platform immediately.

## 🔄 **New User Signup Flow**

### **Complete Signup Process**

```
OAuth Authentication → Signup Request → Tenant Creation → Subscription Assignment → Response
```

### **Step-by-Step Process**

#### **1. OAuth Authentication**

- User authenticates with external OAuth2 provider
- System validates token and extracts user information
- User data is stored in `request.oauth_user_data`

#### **2. Signup Request**

- User calls `/api/v1/signup/` endpoint
- Provides business information (name, store, address, phone)
- System validates OAuth authentication

#### **3. Tenant Creation**

- Creates tenant record in public schema
- Creates PostgreSQL schema for tenant isolation
- Runs migrations in tenant schema
- Creates admin user with tenant association

#### **4. Store Creation**

- Creates default store in tenant schema
- Assigns admin user to the store
- Generates unique store code

#### **5. Automatic Subscription Creation** ⭐ **NEW**

- Creates default trial subscription plan (if not exists)
- Assigns trial subscription to new tenant
- Sets 24-hour trial period
- Configures billing dates and limits

#### **6. Response**

- Returns complete setup information
- Includes subscription details
- Provides tenant and user information

## 🆕 **Automatic Trial Subscription**

### **Default Trial Plan**

When a new user signs up, the system automatically creates or uses a "Trial Plan" with these specifications:

```json
{
  "name": "Trial Plan",
  "tier": "tier1",
  "price_per_month": "0.00",
  "included_users": 1,
  "included_stores": 1,
  "extra_user_price": "5.00",
  "extra_store_price": "10.00",
  "features": {
    "trial_period": "24 hours",
    "basic_features": true,
    "reports": "basic",
    "support": "email"
  },
  "description": "Free trial plan for new users - 24 hours"
}
```

### **Trial Subscription Details**

```json
{
  "status": "trial",
  "current_period_start": "2024-01-15T10:30:00Z",
  "current_period_end": "2024-01-16T10:30:00Z",
  "users_limit": 1,
  "stores_limit": 1,
  "extra_users": 0,
  "extra_stores": 0,
  "next_billing_date": "2024-01-16T10:30:00Z",
  "notes": "Auto-created trial subscription for new tenant: City Pharmacy"
}
```

## 📋 **Signup API Endpoint**

### **Request**

**Endpoint:** `POST /api/v1/signup/`

**Headers:**

```bash
Authorization: Bearer <oauth_token>
Content-Type: application/json
```

**Request Body:**

```json
{
  "tenant_name": "City Pharmacy",
  "store_name": "Main Branch",
  "address": "123 Main Street, City",
  "phone": "+1234567890"
}
```

### **Response**

**Success Response (201 Created):**

```json
{
  "message": "Tenant created successfully",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "550e8400-e29b-41d4-a716-446655440001",
  "store_id": "550e8400-e29b-41d4-a716-446655440002",
  "subscription": {
    "id": "550e8400-e29b-41d4-a716-446655440003",
    "tenant": "550e8400-e29b-41d4-a716-446655440000",
    "tenant_name": "City Pharmacy",
    "plan": {
      "id": "550e8400-e29b-41d4-a716-446655440004",
      "name": "Trial Plan",
      "tier": "tier1",
      "price_per_month": "0.00",
      "included_users": 1,
      "included_stores": 1,
      "extra_user_price": "5.00",
      "extra_store_price": "10.00",
      "features": {
        "trial_period": "30 days",
        "basic_features": true,
        "reports": "basic",
        "support": "email"
      },
      "is_active": true,
      "description": "Free trial plan for new users - 30 days"
    },
    "status": "trial",
    "current_period_start": "2024-01-15T10:30:00Z",
    "current_period_end": "2024-01-16T10:30:00Z",
    "users_limit": 1,
    "stores_limit": 1,
    "extra_users": 0,
    "extra_stores": 0,
    "next_billing_date": "2024-01-16T10:30:00Z",
    "notes": "Auto-created trial subscription for new tenant: City Pharmacy",
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  },
  "tenant_info": {
    "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
    "tenant_name": "City Pharmacy",
    "schema_name": "city-pharmacy_abc12345",
    "user_stores": [
      {
        "id": "550e8400-e29b-41d4-a716-446655440002",
        "name": "Main Branch",
        "address": "123 Main Street, City",
        "phone": "+1234567890"
      }
    ],
    "subscription": {
      "id": "550e8400-e29b-41d4-a716-446655440003",
      "plan": {
        "name": "Trial Plan",
        "tier": "tier1",
        "price_per_month": "0.00"
      },
      "status": "trial",
      "current_period_end": "2024-01-16T10:30:00Z"
    }
  }
}
```

## 🔧 **Implementation Details**

### **SignupService.create_tenant_with_admin()**

The main signup method now includes subscription creation:

```python
def create_tenant_with_admin(oauth_user_data, signup_data):
    # 1. Create tenant
    tenant = Tenant.objects.create(...)

    # 2. Create schema and run migrations
    # 3. Create admin user
    # 4. Create default store
    # 5. Create default trial subscription ⭐ NEW
    subscription = SignupService.create_default_subscription(tenant)

    return {
        'tenant': tenant,
        'user': admin_user,
        'store': default_store,
        'subscription': subscription,  # ⭐ NEW
        'success': True
    }
```

### **SignupService.create_default_subscription()**

New method that handles trial subscription creation:

```python
def create_default_subscription(tenant):
    # Get or create default trial plan
    default_plan, created = SubscriptionPlan.objects.get_or_create(
        name="Trial Plan",
        defaults={
            'tier': 'tier1',
            'price_per_month': Decimal('0.00'),
            'included_users': 1,
            'included_stores': 1,
            # ... other defaults
        }
    )

    # Create trial subscription
    trial_start = timezone.now()
    trial_end = trial_start + timedelta(hours=24)

    subscription = TenantSubscription.objects.create(
        tenant=tenant,
        plan=default_plan,
        status='trial',
        current_period_start=trial_start,
        current_period_end=trial_end,
        # ... other fields
    )

    return subscription
```

## ⏰ **Trial Period Management**

### **Trial Duration**

- **24 hours** from signup date
- Automatically calculated based on signup timestamp
- No manual intervention required

### **Trial Status Tracking**

- Status: `'trial'` during trial period
- Automatic status updates via Celery tasks
- Transition to `'active'` or `'expired'` based on payment

### **Billing Schedule**

- **Next billing date**: Set to trial end date
- **First payment**: Required after trial expires
- **Grace period**: Configurable grace period after trial

## 🔄 **Post-Trial Transitions**

### **Trial Expiry Handling**

When the trial period ends, the automated billing system handles the transition:

1. **Daily Task**: `check_expiring_subscriptions` identifies expiring trials
2. **Status Update**: Subscription status changes to `'past_due'` or `'expired'`
3. **Billing Generation**: Automated invoice generation for first payment
4. **User Notification**: System can notify users about trial expiry

### **Payment Options**

After trial expiry, users can:

1. **Upgrade to Paid Plan**: Choose from available subscription plans
2. **Make Payment**: Pay for continued service
3. **Cancel**: Discontinue service (status becomes `'canceled'`)

## 📊 **Usage During Trial**

### **Trial Limitations**

- **Users**: 1 included user (can add extra for $5/month each)
- **Stores**: 1 included store (can add extra for $10/month each)
- **Features**: Basic features enabled
- **Support**: Email support only

### **Trial Features**

- Full access to core pharmacy management features
- Basic reporting capabilities
- Email support
- 24-hour evaluation period

## 🛡️ **Error Handling**

### **Signup Failures**

If subscription creation fails during signup:

1. **Rollback**: All created resources are cleaned up
2. **Schema Deletion**: Tenant schema is dropped
3. **Record Cleanup**: Tenant and user records are deleted
4. **Error Response**: Detailed error message returned

### **Common Issues**

- **Duplicate Business Name**: Validation prevents duplicate tenant names
- **Database Errors**: Automatic rollback on database failures
- **OAuth Issues**: Authentication validation before signup

## 🧪 **Testing**

### **Test Scenarios**

1. **New User Signup**

   ```bash
   curl -X POST "http://localhost:8001/api/v1/signup/" \
        -H "Authorization: Bearer <token>" \
        -H "Content-Type: application/json" \
        -d '{
          "tenant_name": "Test Pharmacy",
          "store_name": "Test Store",
          "address": "123 Test St",
          "phone": "+1234567890"
        }'
   ```

2. **Verify Subscription Creation**

   ```bash
   curl -X GET "http://localhost:8001/api/v1/user/profile/" \
        -H "Authorization: Bearer <token>"
   ```

3. **Check Trial Status**
   ```bash
   curl -X GET "http://localhost:8001/api/v1/billing/expiring/" \
        -H "Authorization: Bearer <token>"
   ```

### **Expected Results**

- ✅ Trial subscription created automatically
- ✅ 24-hour trial period set correctly
- ✅ Subscription status shows as `'trial'`
- ✅ Billing dates calculated correctly
- ✅ User can access system immediately

## 🎯 **Benefits**

### **For New Users**

- ✅ **Immediate Access**: No waiting for subscription setup
- ✅ **Risk-Free Trial**: 24 hours to evaluate the platform
- ✅ **Clear Pricing**: Transparent upgrade path after trial
- ✅ **Seamless Experience**: One-step signup process

### **For System**

- ✅ **Automatic Setup**: No manual intervention required
- ✅ **Consistent Experience**: All new users get same trial
- ✅ **Conversion Tracking**: Clear trial-to-paid conversion metrics
- ✅ **Scalable**: Handles any number of new signups

## 🔮 **Future Enhancements**

### **Planned Improvements**

1. **Flexible Trial Periods**: Configurable trial duration
2. **Trial Extensions**: Ability to extend trials for specific users
3. **Trial Analytics**: Detailed trial usage and conversion metrics
4. **Automated Onboarding**: Guided setup during trial period
5. **Trial-to-Paid Flow**: Seamless upgrade process

### **Advanced Features**

1. **Trial Segmentation**: Different trials for different user types
2. **Feature Gating**: Limited features during trial
3. **Usage Tracking**: Monitor trial usage patterns
4. **Conversion Optimization**: Optimize trial-to-paid conversion

## 📝 **Summary**

The new user subscription handling system provides:

✅ **Automatic Trial Creation**: Every new user gets a 30-day trial
✅ **Seamless Signup**: One-step process includes subscription setup
✅ **Clear Pricing**: Transparent upgrade path after trial
✅ **Automated Management**: Celery tasks handle trial expiry
✅ **Error Handling**: Robust error handling and rollback
✅ **Scalable**: Handles any number of new signups
✅ **Monitoring**: Complete trial and conversion tracking

This ensures that new users can immediately start using the pharmacy management system while providing a clear path to continued service through paid subscriptions after the 24-hour trial period.
