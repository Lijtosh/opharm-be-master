# Tenant Dashboard and POS Flows

## Overview

This document outlines the API endpoints and flows for the tenant dashboard and Point of Sale (POS) system. The system now includes a store context system that allows users to set their current working store, ensuring all operations are store-specific.

## Store Context System

### Overview

The store context system uses HTTP headers to set the current working store. All store-specific operations (products, sales, inventory, etc.) are filtered based on the store code provided in the `X-Store-Code` header.

### Store Context Headers

- **X-Store-Code**: Set the current store context (e.g., `MAIN001`, `DOWN001`)
- **X-Tenant-ID**: Set the tenant context (e.g., `tenant_123`)

### Store Context Endpoints

- **GET** `/api/v1/store-context/get_current_store/` - Get current store from header
- **GET** `/api/v1/store-context/get_available_stores/` - List available stores

**Request Example (with headers):**

```bash
curl -H "X-Store-Code: MAIN001" \
     -H "X-Tenant-ID: tenant_123" \
     -H "Authorization: Bearer <token>" \
     https://api.example.com/api/v1/products/
```

**Response Example (Get Current Store):**

```json
{
  "store": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "name": "Main Pharmacy",
    "store_code": "MAIN001"
  }
}
```

## Core API Endpoints

### Tenant Management

- **GET** `/api/v1/tenant-subscriptions/` - Get tenant subscription details
- **POST** `/api/v1/tenant-subscriptions/` - Create new subscription
- **PUT** `/api/v1/tenant-subscriptions/{id}/` - Update subscription

### User Management

- **GET** `/api/v1/users/` - List users
- **POST** `/api/v1/users/` - Create user
- **PUT** `/api/v1/users/{id}/` - Update user
- **DELETE** `/api/v1/users/{id}/` - Delete user

## POS System Flows

### 1. Product Search and Selection

**Endpoint:** `GET /api/v1/products/`

**Store Context Required:** Yes - Products are filtered by current store context

**Query Parameters:**

- `search` - Search by medicine name or formulation details
- `medicine` - Filter by medicine ID
- `in_stock` - Filter to show only products with available stock
- `low_stock` - Filter to show only low stock products

**Note:** This endpoint requires a store context to be set via the `X-Store-Code` header. If no store context is set, it returns a 400 error with code `NO_STORE_CONTEXT`.

**Response Example:**

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "medicine": "550e8400-e29b-41d4-a716-446655440001",
    "medicine_name": "Acetaminophen",
    "medicine_description": "Pain reliever and fever reducer",
    "strength": "500mg",
    "form": "TABLET",
    "manufacturer": "HealthFirst Pharma",
    "price_per_pack": "4.50",
    "pack_size": 24,
    "is_tax_inclusive": true,
    "tax_rate": "0.08",
    "is_prescription_required": false,
    "total_stock": 150,
    "available_stock": 120,
    "expiring_soon": 30,
    "low_stock": false,
    "unit_prices": {
      "TAB": "0.1875",
      "PACK": "4.50"
    },
    "available_units": ["TAB", "PACK"],
    "base_unit_name": "Tablet",
    "base_unit_symbol": "TAB"
  }
]
```

### 2. Unit Price Management

**Endpoints:**

- **GET** `/api/v1/unit-prices/` - List all unit prices
- **POST** `/api/v1/unit-prices/` - Create unit price for formulation
- **PUT** `/api/v1/unit-prices/{id}/` - Update unit price
- **DELETE** `/api/v1/unit-prices/{id}/` - Delete unit price
- **GET** `/api/v1/unit-prices/by_formulation/?formulation={id}` - Get unit prices for specific formulation

### 3. Discount Management

**Endpoints:**

- **GET** `/api/v1/discounts/` - List all discounts
- **POST** `/api/v1/discounts/` - Create new discount
- **PUT** `/api/v1/discounts/{id}/` - Update discount
- **DELETE** `/api/v1/discounts/{id}/` - Delete discount
- **GET** `/api/v1/discounts/active/` - Get active discounts

**Discount Types:**

- `percentage` - Percentage discount
- `fixed` - Fixed amount discount
- `buy_x_get_y` - Buy X Get Y discount
- `bulk` - Bulk discount

### 4. Sale Creation with Unit Pricing and Discounts

**Endpoint:** `POST /api/v1/sales/`

**Store Context Required:** Yes - Sales are created for the current store context

**Request Example:**

```json
{
  "payment_method": "CASH",
  "amount_tendered": "30.00",
  "items": [
    {
      "formulation_id": "550e8400-e29b-41d4-a716-446655440000",
      "unit_id": "550e8400-e29b-41d4-a716-446655440002",
      "quantity": 10
    }
  ],
  "discount_ids": ["550e8400-e29b-41d4-a716-446655440003"]
}
```

**Note:** The `store` field is automatically set from the current store context via the `X-Store-Code` header. If no store context is set, it returns a 400 error with code `NO_STORE_CONTEXT`.

**Response Example:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440004",
  "store": "550e8400-e29b-41d4-a716-446655440001",
  "user": "550e8400-e29b-41d4-a716-446655440005",
  "total_amount": "25.50",
  "subtotal_amount": "30.00",
  "discount_amount": "4.50",
  "payment_method": "CASH",
  "amount_tendered": "30.00",
  "change": "4.50",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 5. Sales Management

**Endpoints:**

- **GET** `/api/v1/sales/` - List all sales (Store Context Required)
- **GET** `/api/v1/sales/{id}/` - Get sale details (Store Context Required)
- **GET** `/api/v1/sale-items/` - List sale items (Store Context Required)
- **GET** `/api/v1/sale-discounts/` - List sale discounts (Store Context Required)

**Note:** All sales endpoints require a store context to be set via the `X-Store-Code` header. Sales are filtered by the current store context.

### 6. Returns Processing

**Endpoints:**

- **GET** `/api/v1/returns/` - List all returns (Store Context Required)
- **POST** `/api/v1/returns/` - Create return (Store Context Required)
- **GET** `/api/v1/return-items/` - List return items (Store Context Required)

**Note:** All returns endpoints require a store context to be set via the `X-Store-Code` header. Returns are filtered by the current store context.

### 7. Payment Processing

**Endpoints:**

- **GET** `/api/v1/payments/` - List all payments (Store Context Required)
- **POST** `/api/v1/payments/` - Create payment (Store Context Required)
- **GET** `/api/v1/ledger/` - Get ledger entries (Store Context Required)

**Note:** All payment endpoints require a store context to be set via the `X-Store-Code` header. Payments and ledger entries are filtered by the current store context.

## Inventory Management

### Stock Management

**Endpoints:**

- **GET** `/api/v1/batches/` - List inventory batches (Store Context Required)
- **POST** `/api/v1/batches/` - Create batch (Store Context Required)
- **POST** `/api/v1/batches/transfer_stock/` - Transfer stock between stores (Store Context Required)
- **POST** `/api/v1/batches/adjust_stock/` - Adjust stock quantity (Store Context Required)

**Note:** All inventory batch endpoints require a store context to be set via the `X-Store-Code` header. Batches are filtered by the current store context.

### Initial Inventory Setup

**Endpoints:**

- **POST** `/api/v1/initial/setup/` - Initial inventory setup
- **POST** `/api/v1/initial/validate/` - Validate inventory data
- **GET** `/api/v1/initial/template/` - Get inventory template
- **GET** `/api/v1/initial/summary/` - Get inventory summary
- **POST** `/api/v1/initial/bulk_import/` - Bulk import inventory

## Supplier Management

### Purchase Orders

**Endpoints:**

- **GET** `/api/v1/purchase-orders/` - List purchase orders
- **POST** `/api/v1/purchase-orders/` - Create purchase order
- **PUT** `/api/v1/purchase-orders/{id}/` - Update purchase order

### Suppliers

**Endpoints:**

- **GET** `/api/v1/suppliers/` - List suppliers
- **POST** `/api/v1/suppliers/` - Create supplier
- **PUT** `/api/v1/suppliers/{id}/` - Update supplier

## Alerts and Notifications

### Alert Management

**Endpoints:**

- **GET** `/api/v1/alerts/` - List alerts (Store Context Required)
- **POST** `/api/v1/alerts/` - Create alert (Store Context Required)
- **PUT** `/api/v1/alerts/{id}/` - Update alert (Store Context Required)

**Note:** All alert endpoints require a store context to be set via the `X-Store-Code` header. Alerts are filtered by the current store context.

## Unit Conversion System

### Overview

The system supports unit conversions for inventory management while maintaining unit-specific pricing for sales.

### Key Features:

1. **Base Unit System**: Each formulation has a base unit (e.g., tablet, pack)
2. **Unit-Specific Pricing**: Different prices for different units (tablet vs pack)
3. **Inventory Tracking**: Stock tracked in base units
4. **Sales Flexibility**: Customers can purchase in any available unit

### Unit Conversion Examples:

- **Tablet**: $0.25 each
- **Pack (24 tablets)**: $4.50 (bulk discount)
- **Inventory**: Tracked in tablets (base unit)
- **Sales**: Can sell in tablets or packs

### API Endpoints:

- **GET** `/api/v1/units/` - List units
- **GET** `/api/v1/conversions/` - List unit conversions
- **POST** `/api/v1/conversions/` - Create unit conversion

## API Endpoints Summary

### Store Context Endpoints

| Module | Endpoint                                      | Description           | Store Context Required |
| ------ | --------------------------------------------- | --------------------- | ---------------------- |
| Core   | `/api/v1/store-context/set_current_store/`    | Set current store     | No                     |
| Core   | `/api/v1/store-context/get_current_store/`    | Get current store     | No                     |
| Core   | `/api/v1/store-context/clear_current_store/`  | Clear current store   | No                     |
| Core   | `/api/v1/store-context/get_available_stores/` | List available stores | No                     |

### Store-Specific Endpoints (Require Store Context)

| Module    | Endpoint                          | Description                      | Store Context Required |
| --------- | --------------------------------- | -------------------------------- | ---------------------- |
| Inventory | `/api/v1/products/`               | POS products with stock info     | **Yes**                |
| Inventory | `/api/v1/batches/`                | Inventory batch management       | **Yes**                |
| Inventory | `/api/v1/inventory-transactions/` | Inventory transaction management | **Yes**                |
| Sales     | `/api/v1/sales/`                  | Sales management                 | **Yes**                |
| Sales     | `/api/v1/returns/`                | Returns processing               | **Yes**                |
| Sales     | `/api/v1/payments/`               | Payment processing               | **Yes**                |
| Sales     | `/api/v1/ledger/`                 | Financial ledger                 | **Yes**                |
| Alerts    | `/api/v1/alerts/`                 | Alert management                 | **Yes**                |

### Tenant-Wide Endpoints (No Store Context Required)

| Module    | Endpoint                        | Description                    | Store Context Required |
| --------- | ------------------------------- | ------------------------------ | ---------------------- |
| Core      | `/api/v1/tenant-subscriptions/` | Tenant subscription management | No                     |
| Users     | `/api/v1/users/`                | User management                | No                     |
| Inventory | `/api/v1/medicines/`            | Medicine management            | No                     |
| Inventory | `/api/v1/formulations/`         | Formulation management         | No                     |
| Inventory | `/api/v1/unit-prices/`          | Unit-specific pricing          | No                     |
| Inventory | `/api/v1/units/`                | Unit management                | No                     |
| Inventory | `/api/v1/conversions/`          | Unit conversion management     | No                     |
| Sales     | `/api/v1/discounts/`            | Discount management            | No                     |
| Sales     | `/api/v1/sale-discounts/`       | Sale discount management       | No                     |
| Suppliers | `/api/v1/suppliers/`            | Supplier management            | No                     |
| Suppliers | `/api/v1/purchase-orders/`      | Purchase order management      | No                     |

## Implementation Notes

### Store Context System

- **Cache-based**: Store context is cached for 1 hour for performance
- **User-specific**: Each user has their own store context
- **Store codes**: Unique codes (e.g., MAIN001, DOWN001) for easy identification
- **Automatic filtering**: All store-specific operations automatically filter by current store
- **Error handling**: Returns 400 error with `NO_STORE_CONTEXT` code if no store context is set

### Unit Pricing System

- Each formulation can have multiple unit prices
- Base unit is used for inventory tracking
- Sales can be made in any available unit
- Unit conversions only affect inventory updates

### Discount System

- Separate from unit pricing
- Supports percentage and fixed amount discounts
- Can be applied to entire sales
- Tracks discount history

### Stock Management

- Stock tracked in base units
- Unit conversions handled automatically
- Batch-level tracking with expiry dates
- Multi-store inventory support
- Store-specific stock filtering

### Store Context Workflow

1. **Set Store Context**: User includes `X-Store-Code` header in API requests
2. **Perform Operations**: All subsequent operations are filtered by current store
3. **Switch Stores**: User can change store context by changing the header
4. **Clear Context**: User can remove the `X-Store-Code` header

### Error Handling

- **No Store Context**: Returns 400 error with `NO_STORE_CONTEXT` code
- **Invalid Store Code**: Returns 400 error with validation message
- **Store Not Found**: Returns 404 error for invalid store codes
