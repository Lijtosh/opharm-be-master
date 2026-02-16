# Profile Endpoint with Subscription Information

## Overview

The profile endpoint has been enhanced to include comprehensive subscription information when a user requests their profile. This allows frontend applications to display subscription details, billing information, and usage limits directly in the user profile.

## Endpoint Details

**URL:** `GET /api/v1/user/profile/`  
**Authentication:** Required (OAuth2 Bearer token)  
**Content-Type:** `application/json`

## Response Structure

The enhanced profile endpoint now returns:

```json
{
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "name": "John Doe"
  },
  "tenant": {
    "tenant_id": "uuid",
    "tenant_name": "City Pharmacy",
    "schema_name": "city_pharmacy_12345",
    "user_stores": [
      {
        "id": "uuid",
        "name": "Main Branch",
        "address": "123 Main St",
        "phone": "+1234567890"
      }
    ],
    "subscription": {
      "id": "uuid",
      "tenant": "uuid",
      "tenant_name": "City Pharmacy",
      "plan": {
        "id": "uuid",
        "name": "Professional Plan",
        "tier": "tier2",
        "price_per_month": "99.00",
        "included_users": 5,
        "included_stores": 2,
        "extra_user_price": "10.00",
        "extra_store_price": "20.00",
        "features": { "inventory": true, "sales": true },
        "is_active": true,
        "description": "Professional pharmacy management"
      },
      "status": "active",
      "current_period_start": "2024-01-01T00:00:00Z",
      "current_period_end": "2024-02-01T00:00:00Z",
      "users_limit": 5,
      "stores_limit": 2,
      "extra_users": 0,
      "extra_stores": 0,
      "next_billing_date": "2024-02-01T00:00:00Z",
      "last_payment_amount": "99.00",
      "last_payment_date": "2024-01-01T00:00:00Z",
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  }
}
```

## Subscription Information Included

### Plan Details

- **Plan Name & Tier**: Professional Plan (tier2)
- **Pricing**: Monthly cost and extra user/store pricing
- **Features**: Available features for the plan
- **Description**: Plan description

### Subscription Status

- **Status**: active, trial, past_due, canceled, expired
- **Billing Period**: Current period start/end dates
- **Next Billing**: Next billing date

### Usage & Limits

- **User Limits**: Total allowed users (included + extra)
- **Store Limits**: Total allowed stores (included + extra)
- **Current Usage**: Extra users/stores purchased

### Payment Information

- **Last Payment**: Amount and date of last payment
- **Payment History**: Available through subscription payments endpoint

## Implementation Details

### Files Modified

1. **`core/services.py`**

   - Enhanced `TenantService.get_tenant_info()` method
   - Added subscription data retrieval
   - Maintains backward compatibility

2. **`core/schemas.py`**
   - Updated `USER_PROFILE_RESPONSE_SCHEMA`
   - Added comprehensive subscription example
   - Updated OpenAPI documentation

### Key Features

✅ **Backward Compatible**: Existing profile functionality unchanged  
✅ **Comprehensive Data**: Full subscription plan and billing information  
✅ **Error Handling**: Gracefully handles missing subscriptions  
✅ **Performance**: Efficient database queries  
✅ **Documentation**: Complete OpenAPI schema updates

## Usage Examples

### Frontend Integration

```javascript
// Fetch user profile with subscription info
const response = await fetch("/api/v1/user/profile/", {
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
});

const profile = await response.json();

// Display subscription information
if (profile.tenant.subscription) {
  const subscription = profile.tenant.subscription;
  console.log(`Plan: ${subscription.plan.name}`);
  console.log(`Status: ${subscription.status}`);
  console.log(`Next billing: ${subscription.next_billing_date}`);
  console.log(`Users: ${subscription.users_limit}/${subscription.extra_users}`);
}
```

### Subscription Status Display

```javascript
function getSubscriptionStatus(subscription) {
  switch (subscription.status) {
    case "active":
      return "Active";
    case "trial":
      return "Trial Period";
    case "past_due":
      return "Payment Overdue";
    case "canceled":
      return "Canceled";
    case "expired":
      return "Expired";
    default:
      return "Unknown";
  }
}
```

## Error Handling

The endpoint gracefully handles cases where:

- User has no subscription (returns `null` for subscription field)
- Subscription data is incomplete
- Database connection issues

## Testing

Use the provided test script to verify the endpoint:

```bash
python test_profile_with_subscription.py
```

## Benefits

1. **Single API Call**: Get all user and subscription data in one request
2. **Real-time Data**: Always up-to-date subscription information
3. **Frontend Ready**: Structured data for easy UI integration
4. **Performance**: Reduces multiple API calls
5. **User Experience**: Immediate access to subscription details

## Future Enhancements

Potential additions to consider:

- Usage analytics (current user/store count vs limits)
- Upgrade/downgrade plan suggestions
- Payment method information
- Billing history summary
- Feature availability based on plan
