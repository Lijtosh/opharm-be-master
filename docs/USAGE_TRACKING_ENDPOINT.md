# Usage Tracking Endpoint

## Overview

The usage tracking endpoint provides comprehensive analytics and monitoring for tenant subscription usage, including user limits, store limits, sales performance, and inventory health.

## Endpoint Details

**URL:** `GET /api/v1/usage/tracking/`  
**Authentication:** Required (OAuth2 Bearer token)  
**Content-Type:** `application/json`  
**Store Context:** Not required (tenant-level operation)

## Response Structure

```json
{
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_name": "City Pharmacy",
  "subscription": {
    "plan_name": "Professional Plan",
    "status": "active",
    "current_period": {
      "start": "2024-01-01T00:00:00Z",
      "end": "2024-02-01T00:00:00Z"
    }
  },
  "usage": {
    "users": {
      "current": 3,
      "limit": 5,
      "extra": 0,
      "percentage": 60.0,
      "status": "within_limits"
    },
    "stores": {
      "current": 2,
      "limit": 2,
      "extra": 0,
      "percentage": 100.0,
      "status": "at_limit"
    },
    "sales": {
      "current_month": 150,
      "last_month": 120,
      "growth_percentage": 25.0
    },
    "inventory": {
      "total_products": 500,
      "low_stock_items": 15,
      "expiring_soon": 8
    }
  },
  "limits": {
    "users_limit": 5,
    "stores_limit": 2,
    "extra_users": 0,
    "extra_stores": 0
  },
  "next_billing": "2024-02-01T00:00:00Z",
  "last_updated": "2024-01-15T10:30:00Z"
}
```

## Response Fields

### Top Level

- **tenant_id**: UUID of the tenant
- **tenant_name**: Name of the pharmacy/business
- **subscription**: Subscription plan information
- **usage**: Detailed usage analytics
- **limits**: Current subscription limits
- **next_billing**: Next billing date
- **last_updated**: Timestamp of when data was last calculated

### Subscription Information

- **plan_name**: Name of the current subscription plan
- **status**: Subscription status (active, trial, past_due, canceled, expired)
- **current_period**: Billing period start and end dates

### Usage Analytics

#### User Usage

- **current**: Number of active users
- **limit**: Base user limit from plan
- **extra**: Additional users purchased
- **percentage**: Usage percentage (current / total_limit)
- **status**: Usage status indicator

#### Store Usage

- **current**: Number of active stores
- **limit**: Base store limit from plan
- **extra**: Additional stores purchased
- **percentage**: Usage percentage (current / total_limit)
- **status**: Usage status indicator

#### Sales Analytics

- **current_month**: Number of sales in current month
- **last_month**: Number of sales in previous month
- **growth_percentage**: Month-over-month growth rate

#### Inventory Analytics

- **total_products**: Total number of active products
- **low_stock_items**: Items with quantity ≤ 10
- **expiring_soon**: Items expiring within 30 days

### Limits Information

- **users_limit**: Base user limit from subscription plan
- **stores_limit**: Base store limit from subscription plan
- **extra_users**: Additional users purchased
- **extra_stores**: Additional stores purchased

## Usage Status Logic

The endpoint provides status indicators for usage levels:

- **within_limits**: < 80% of total limit
- **approaching_limit**: 80-100% of total limit
- **at_limit**: 100% of total limit

## Error Responses

### 401 Unauthorized

```json
{
  "error": "Authentication required"
}
```

### 404 Not Found

```json
{
  "error": "No tenant associated with user"
}
```

or

```json
{
  "error": "No subscription found for tenant"
}
```

## Implementation Details

### Database Queries

The endpoint performs the following real-time queries:

1. **User Count**: Active users for the tenant
2. **Store Count**: Active stores for the tenant
3. **Sales Analytics**: Monthly sales counts with growth calculation
4. **Inventory Analytics**: Product counts, low stock items, expiring items

### Performance Considerations

- All queries are optimized with proper filtering
- Usage percentages are calculated in real-time
- Data is fresh on each request (no caching)

## Use Cases

### 1. Dashboard Widgets

Display usage metrics on admin dashboard:

```javascript
const usageData = await fetch("/api/v1/usage/tracking/");
const { usage } = await usageData.json();

// Display user usage
console.log(
  `Users: ${usage.users.current}/${usage.users.limit} (${usage.users.percentage}%)`
);

// Display store usage
console.log(
  `Stores: ${usage.stores.current}/${usage.stores.limit} (${usage.stores.percentage}%)`
);
```

### 2. Limit Warnings

Alert users when approaching limits:

```javascript
if (usage.users.status === "approaching_limit") {
  showWarning("You are approaching your user limit");
}

if (usage.stores.status === "at_limit") {
  showUpgradePrompt("You have reached your store limit");
}
```

### 3. Performance Monitoring

Track business performance:

```javascript
const { sales, inventory } = usage;

// Sales growth
if (sales.growth_percentage > 0) {
  console.log(`Sales growing by ${sales.growth_percentage}%`);
}

// Inventory health
if (inventory.low_stock_items > 0) {
  console.log(`${inventory.low_stock_items} items need restocking`);
}
```

### 4. Billing Preparation

Prepare usage data for billing:

```javascript
const { limits, usage } = await fetch("/api/v1/usage/tracking/").json();

const billingData = {
  baseUsers: limits.users_limit,
  extraUsers: usage.users.extra,
  baseStores: limits.stores_limit,
  extraStores: usage.stores.extra,
  totalUsers: usage.users.current,
  totalStores: usage.stores.current,
};
```

## Integration Examples

### Frontend Dashboard

```javascript
async function loadUsageDashboard() {
  try {
    const response = await fetch("/api/v1/usage/tracking/", {
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
    });

    const data = await response.json();

    // Update dashboard widgets
    updateUserUsageWidget(data.usage.users);
    updateStoreUsageWidget(data.usage.stores);
    updateSalesWidget(data.usage.sales);
    updateInventoryWidget(data.usage.inventory);
  } catch (error) {
    console.error("Failed to load usage data:", error);
  }
}
```

### Usage Status Helper

```javascript
function getUsageStatusColor(status) {
  switch (status) {
    case "within_limits":
      return "green";
    case "approaching_limit":
      return "orange";
    case "at_limit":
      return "red";
    default:
      return "gray";
  }
}

function getUsageStatusMessage(status, current, limit) {
  switch (status) {
    case "within_limits":
      return `You have ${limit - current} remaining`;
    case "approaching_limit":
      return `You are approaching your limit (${limit - current} remaining)`;
    case "at_limit":
      return "You have reached your limit";
    default:
      return "Unknown status";
  }
}
```

## Related Endpoints

- **Profile Endpoint**: `/api/v1/user/profile/` - Basic subscription info
- **Subscription Management**: `/api/v1/tenant-subscriptions/` - Manage subscriptions
- **User Management**: `/api/v1/users/` - Manage users
- **Store Management**: `/api/v1/stores/` - Manage stores

## Testing

Use the provided test script to verify the endpoint:

```bash
python test_usage_tracking.py
```

## Benefits

1. **Comprehensive Analytics**: Single endpoint for all usage data
2. **Real-time Data**: Live counts from database
3. **Smart Status Indicators**: Clear usage status with thresholds
4. **Performance Metrics**: Sales growth and inventory health
5. **Billing Ready**: All data needed for usage-based billing
6. **Dashboard Friendly**: Structured data perfect for UI widgets

## Future Enhancements

Potential additions to consider:

- Historical usage trends
- API call tracking
- Feature usage analytics
- Custom date range filtering
- Export functionality
- Usage alerts and notifications
