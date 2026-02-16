# Store Header Configuration

This document explains the store header configuration and how to use the `X-Store-Code` header in the Pharmacy Management System API.

## Overview

The system uses a store context mechanism to handle multi-store operations. The `X-Store-Code` header allows clients to specify which store they want to operate within for API requests.

## Configuration Settings

### Store Context Settings

The following settings are available in `backend/settings.py`:

```python
# Store Context Configuration
STORE_CONTEXT_HEADER = 'X-Store-Code'  # Header name for store context
STORE_CONTEXT_CACHE_TIMEOUT = 3600     # Cache timeout in seconds (1 hour)
STORE_CONTEXT_EXEMPT_ENDPOINTS = [     # Endpoints that DON'T require store context
    # Authentication and setup endpoints
    '/api/v1/signup/',
    '/api/v1/auth/status/',
    '/api/v1/user/profile/',

    # Core management endpoints (tenant-level operations)
    '/api/v1/tenants/',
    '/api/v1/roles/',
    '/api/v1/subscription-plans/',
    '/api/v1/tenant-subscriptions/',
    '/api/v1/subscription-payments/',
    '/api/v1/store-context/',

    # User management endpoints (tenant-level operations)
    '/api/v1/users/users/',
    '/api/v1/users/roles/',
    '/api/v1/users/invitations/',

    # Supplier management endpoints (tenant-level operations)
    '/api/v1/suppliers/',
    '/api/v1/purchase-orders/',
    '/api/v1/purchase-order-items/',

    # Schema and documentation endpoints
    '/api/schema/',
    '/swagger/',
    '/redoc/',
    '/admin/',
]
```

### CORS Configuration

The `x-store-code` header is already configured in CORS settings:

```python
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'x-store-code',  # Store context header
    'x-tenant-id',
]
```

## Middleware

### StoreContextMiddleware

Handles the `X-Store-Code` header and sets the current store context for the user.

**Features:**

- Automatically processes the `X-Store-Code` header
- Sets store context in cache for the user
- Attaches current store to request object
- Handles invalid store codes

### StoreContextValidationMiddleware

Validates store context for endpoints that require it.

**Features:**

- Uses a whitelist approach - only exempt endpoints don't require store context
- Returns appropriate error messages for missing context
- Validates store codes and returns errors for invalid codes

## Usage

### Setting Store Context

Include the `X-Store-Code` header in your API requests:

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
     -H "X-Store-Code: MAIN001" \
     -H "Content-Type: application/json" \
     https://api.example.com/api/v1/inventory/medicines/
```

### Available Store Codes

Store codes are unique identifiers for each store in the system. Common examples:

- `MAIN001` - Main store
- `BRANCH001` - Branch store
- `DOWN001` - Downtown location

### Error Responses

#### Missing Store Context

```json
{
  "error": "Store context required",
  "message": "Please include X-Store-Code header",
  "code": "STORE_CONTEXT_REQUIRED"
}
```

#### Invalid Store Code

```json
{
  "error": "Invalid store code",
  "message": "The provided store code does not exist or is not active",
  "code": "INVALID_STORE_CODE"
}
```

## API Endpoints

### Store Context Required (Default)

By default, **ALL endpoints require the `X-Store-Code` header** except for the exempt endpoints listed below.

### Exempt Endpoints (No Store Context Required)

The following endpoints **DO NOT require** the `X-Store-Code` header:

#### Authentication and Setup

- `/api/v1/signup/` - User registration and tenant setup
- `/api/v1/auth/status/` - Authentication status check
- `/api/v1/user/profile/` - User profile information

#### Core Management (Tenant-Level Operations)

- `/api/v1/tenants/` - Tenant management
- `/api/v1/roles/` - Role management
- `/api/v1/subscription-plans/` - Subscription plan management
- `/api/v1/tenant-subscriptions/` - Tenant subscription management
- `/api/v1/subscription-payments/` - Payment management
- `/api/v1/store-context/` - Store context management

#### User Management (Tenant-Level Operations)

- `/api/v1/users/users/` - User management
- `/api/v1/users/roles/` - User role management
- `/api/v1/users/invitations/` - Staff invitation management

#### Supplier Management (Tenant-Level Operations)

- `/api/v1/suppliers/` - Supplier management
- `/api/v1/purchase-orders/` - Purchase order management
- `/api/v1/purchase-order-items/` - Purchase order item management

#### Documentation and Admin

- `/api/schema/` - API schema
- `/swagger/` - Swagger documentation
- `/redoc/` - ReDoc documentation
- `/admin/` - Django admin

### Store Context Required Endpoints

All other endpoints require the `X-Store-Code` header, including:

- **Inventory Management**: `/api/v1/inventory/`

  - Medicine management
  - Batch tracking
  - Stock transfers
  - Inventory alerts

- **Sales Operations**: `/api/v1/sales/`

  - Point-of-sale transactions
  - Returns processing
  - Payment processing

- **Alert System**: `/api/v1/alerts/`
  - Low stock warnings
  - Expiry notifications
  - System alerts

## Store Context Management

### Setting Store Context

```python
from core.store_context import StoreContext

# Set current store for user
store = StoreContext.set_current_store(user_id, store_code)
```

### Getting Current Store

```python
# Get current store for user
store = StoreContext.get_current_store(user_id)
```

### Clearing Store Context

```python
# Clear current store for user
StoreContext.clear_current_store(user_id)
```

## Best Practices

1. **Always include store context** for inventory and sales operations
2. **Use consistent store codes** across your application
3. **Handle error responses** appropriately in your client code
4. **Cache store context** on the client side to reduce API calls
5. **Validate store codes** before making requests

## Migration Notes

The store header functionality is backward compatible. Existing endpoints that don't require store context will continue to work without the header.

For new development, always include the `X-Store-Code` header for multi-store operations to ensure proper data isolation and context management.
