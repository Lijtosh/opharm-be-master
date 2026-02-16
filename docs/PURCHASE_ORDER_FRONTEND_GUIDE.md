# Purchase Order Management - Frontend Implementation Guide

## Overview

This guide provides comprehensive implementation details for building a purchase order management frontend that integrates with the pharmacy backend API. The system supports creating, tracking, and managing purchase orders with suppliers, including advanced partial reception handling and detailed status tracking.

## API Base URL

```
http://localhost:8001/api/v1/
```

## Authentication

All endpoints require Bearer token authentication:

```
Authorization: Bearer <your_jwt_token>
```

## Required Headers

```
Content-Type: application/json
X-Store-Code: <store_code>  // Required for store context
```

---

## 1. Supplier Management

### 1.1 List Suppliers

**Endpoint:** `GET /suppliers/`

**Response:**

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "ABC Pharmaceuticals",
      "contact": "John Smith",
      "phone": "+1234567890",
      "email": "john@abcpharma.com"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "name": "MediCare Supplies",
      "contact": "Sarah Johnson",
      "phone": "+1987654321",
      "email": "sarah@medicare.com"
    }
  ]
}
```

### 1.2 Create Supplier

**Endpoint:** `POST /suppliers/`

**Request Body:**

```json
{
  "name": "New Supplier Co.",
  "contact": "Mike Wilson",
  "phone": "+1555123456",
  "email": "mike@newsupplier.com"
}
```

### 1.3 Get Supplier Details

**Endpoint:** `GET /suppliers/{id}/`

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440001",
  "name": "ABC Pharmaceuticals",
  "contact": "John Smith",
  "phone": "+1234567890",
  "email": "john@abcpharma.com"
}
```

### 1.4 Get Supplier Purchase History

**Endpoint:** `GET /suppliers/purchase_history/?supplier_id={id}`

**Response:**

```json
{
  "supplier_id": "550e8400-e29b-41d4-a716-446655440001",
  "supplier_name": "ABC Pharmaceuticals",
  "total_orders": 25,
  "total_spent": "12500.75",
  "average_order_value": "500.03",
  "last_order_date": "2024-01-15T10:30:00Z",
  "orders": [
    {
      "order_number": "PO001",
      "total_amount": "1250.75",
      "status": "Received",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

---

## 2. Purchase Order Management

### 2.1 List Purchase Orders

**Endpoint:** `GET /purchase-orders/`

**Query Parameters:**

- `page`: Page number for pagination
- `status`: Filter by status (Draft, Ordered, Received)
- `supplier`: Filter by supplier ID
- `date_from`: Filter orders from date (YYYY-MM-DD)
- `date_to`: Filter orders to date (YYYY-MM-DD)

**Response:**

```json
{
  "count": 12,
  "next": "http://localhost:8001/api/v1/purchase-orders/?page=2",
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "order_number": "PO001",
      "supplier": "550e8400-e29b-41d4-a716-446655440001",
      "supplier_name": "ABC Pharmaceuticals",
      "status": "Draft",
      "total_amount": "1250.75",
      "item_count": 5,
      "created_at": "2024-01-15T10:30:00Z",
      "expected_delivery": "2024-01-25T10:30:00Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440003",
      "order_number": "PO002",
      "supplier": "550e8400-e29b-41d4-a716-446655440002",
      "supplier_name": "MediCare Supplies",
      "status": "Ordered",
      "total_amount": "850.50",
      "item_count": 3,
      "created_at": "2024-01-16T14:20:00Z",
      "expected_delivery": "2024-01-28T14:20:00Z"
    }
  ]
}
```

**Note:** Purchase orders are automatically ordered by creation date (newest first).

### 2.2 Create Purchase Order

**Endpoint:** `POST /purchase-orders/`

**Request Body:**

```json
{
  "supplier": "550e8400-e29b-41d4-a716-446655440001",
  "status": "Draft"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "supplier": "550e8400-e29b-41d4-a716-446655440001",
  "supplier_name": "ABC Pharmaceuticals",
  "status": "Draft",
  "created_at": "2024-01-15T10:30:00Z",
  "store_name": "Main Store",
  "total_amount": "0.00",
  "item_count": 0,
  "items": []
}
```

### 2.3 Get Purchase Order Details

**Endpoint:** `GET /purchase-orders/{id}/`

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "supplier": "550e8400-e29b-41d4-a716-446655440001",
  "supplier_name": "ABC Pharmaceuticals",
  "status": "Draft",
  "created_at": "2024-01-15T10:30:00Z",
  "store_name": "Main Store",
  "total_amount": "1250.75",
  "item_count": 5,
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
      "formulation": "550e8400-e29b-41d4-a716-446655440003",
      "formulation_name": "Paracetamol 500mg",
      "formulation_details": "500mg Tablet",
      "quantity": 100,
      "received_quantity": 0,
      "unit_cost": "5.99",
      "total_cost": "599.00",
      "expected_delivery": "2024-01-25",
      "is_received": false
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440004",
      "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
      "formulation": "550e8400-e29b-41d4-a716-446655440005",
      "formulation_name": "Ibuprofen 400mg",
      "formulation_details": "400mg Tablet",
      "quantity": 50,
      "received_quantity": 0,
      "unit_cost": "13.03",
      "total_cost": "651.75",
      "expected_delivery": "2024-01-25",
      "is_received": false
    }
  ]
}
```

### 2.4 Update Purchase Order Status

**Endpoint:** `PATCH /purchase-orders/{id}/update_status/`

**Request Body:**

```json
{
  "status": "Ordered"
}
```

**Valid Status Values:**

- `Draft` - Initial state, order is being prepared
- `Ordered` - Order confirmed with supplier, items are being shipped
- `Received` - All items have been received and processed

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "supplier": "550e8400-e29b-41d4-a716-446655440001",
  "supplier_name": "ABC Pharmaceuticals",
  "status": "Ordered",
  "created_at": "2024-01-15T10:30:00Z",
  "store_name": "Main Store",
  "total_amount": "1250.75",
  "item_count": 5,
  "items": [...]
}
```

### 2.5 Get Purchase Order Reception Status

**Endpoint:** `GET /purchase-orders/{id}/reception_status/`

**Response:**

```json
{
  "purchase_order_id": "550e8400-e29b-41d4-a716-446655440000",
  "order_number": "PO001",
  "status": "Ordered",
  "total_items": 3,
  "fully_received_items": 1,
  "partially_received_items": 1,
  "pending_items": 1,
  "items": [
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg",
      "ordered_quantity": 100,
      "received_quantity": 100,
      "remaining_quantity": 0,
      "reception_status": "Fully Received"
    },
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440002",
      "formulation_name": "Ibuprofen 400mg",
      "ordered_quantity": 200,
      "received_quantity": 150,
      "remaining_quantity": 50,
      "reception_status": "Partially Received"
    },
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440003",
      "formulation_name": "Aspirin 100mg",
      "ordered_quantity": 50,
      "received_quantity": 0,
      "remaining_quantity": 50,
      "reception_status": "Pending"
    }
  ]
}
```

### 2.6 Receive Items (Enhanced Partial Reception)

**Endpoint:** `POST /purchase-orders/{id}/receive_items/`

**Request Body:**

```json
{
  "items": [
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440002",
      "quantity": 100 // Full reception
    },
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440004",
      "quantity": 25 // Partial reception
    }
  ]
}
```

**Enhanced Response:**

```json
{
  "message": "Items received successfully",
  "purchase_order_id": "550e8400-e29b-41d4-a716-446655440000",
  "items_received": 2,
  "total_quantity": 125,
  "purchase_order_status": "Ordered",
  "fully_received_items": [
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440002",
      "formulation_name": "Paracetamol 500mg",
      "ordered": 100,
      "received": 100,
      "status": "Fully Received"
    }
  ],
  "partial_receptions": [
    {
      "item_id": "550e8400-e29b-41d4-a716-446655440004",
      "formulation_name": "Ibuprofen 400mg",
      "ordered": 50,
      "received": 25,
      "remaining": 25,
      "status": "Partially Received"
    }
  ],
  "summary": {
    "total_items_in_order": 3,
    "fully_received_count": 1,
    "partially_received_count": 1,
    "pending_items_count": 1
  }
}
```

**Reception Status Types:**

- **`Fully Received`**: `received_quantity >= ordered_quantity`
- **`Partially Received`**: `0 < received_quantity < ordered_quantity`
- **`Pending`**: `received_quantity = 0`

**Status Logic:**

- Purchase order status stays `Ordered` during partial reception
- Only changes to `Received` when ALL items are fully received
- You can manually update status using `update_status` endpoint

---

## 3. Purchase Order Items Management

### 3.1 List Purchase Order Items

**Endpoint:** `GET /purchase-order-items/`

**Query Parameters:**

- `purchase_order`: Filter by purchase order ID
- `formulation`: Filter by formulation ID
- `is_received`: Filter by received status (true/false)

**Response:**

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
      "formulation": "550e8400-e29b-41d4-a716-446655440003",
      "formulation_name": "Paracetamol 500mg",
      "formulation_details": "500mg Tablet",
      "quantity": 100,
      "received_quantity": 0,
      "unit_cost": "5.99",
      "total_cost": "599.00",
      "expected_delivery": "2024-01-25",
      "is_received": false
    }
  ]
}
```

### 3.2 Create Purchase Order Item

**Endpoint:** `POST /purchase-order-items/`

**Request Body:**

```json
{
  "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
  "formulation": "550e8400-e29b-41d4-a716-446655440003",
  "quantity": 100,
  "unit_cost": "5.99",
  "total_cost": "599.00",
  "expected_delivery": "2024-01-25"
}
```

### 3.3 Update Purchase Order Item

**Endpoint:** `PUT /purchase-order-items/{id}/`

**Request Body:**

```json
{
  "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
  "formulation": "550e8400-e29b-41d4-a716-446655440003",
  "quantity": 150,
  "unit_cost": "5.99",
  "total_cost": "898.50",
  "expected_delivery": "2024-01-25"
}
```

---

## 4. Sample Data for Testing

### 4.1 Sample Suppliers

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "name": "ABC Pharmaceuticals",
    "contact": "John Smith",
    "phone": "+1234567890",
    "email": "john@abcpharma.com"
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "name": "MediCare Supplies",
    "contact": "Sarah Johnson",
    "phone": "+1987654321",
    "email": "sarah@medicare.com"
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440003",
    "name": "Global Medical",
    "contact": "Mike Wilson",
    "phone": "+1555123456",
    "email": "mike@globalmed.com"
  }
]
```

### 4.2 Sample Purchase Orders

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "order_number": "PO001",
    "supplier": "550e8400-e29b-41d4-a716-446655440001",
    "supplier_name": "ABC Pharmaceuticals",
    "status": "Draft",
    "total_amount": "1250.75",
    "item_count": 5,
    "created_at": "2024-01-15T10:30:00Z"
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440004",
    "order_number": "PO002",
    "supplier": "550e8400-e29b-41d4-a716-446655440002",
    "supplier_name": "MediCare Supplies",
    "status": "Ordered",
    "total_amount": "850.50",
    "item_count": 3,
    "created_at": "2024-01-16T14:20:00Z"
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440008",
    "order_number": "PO003",
    "supplier": "550e8400-e29b-41d4-a716-446655440003",
    "supplier_name": "Global Medical",
    "status": "Received",
    "total_amount": "2100.00",
    "item_count": 8,
    "created_at": "2024-01-10T09:15:00Z"
  }
]
```

### 4.3 Sample Purchase Order Items

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
    "formulation": "550e8400-e29b-41d4-a716-446655440003",
    "formulation_name": "Paracetamol 500mg",
    "formulation_details": "500mg Tablet",
    "quantity": 100,
    "received_quantity": 0,
    "unit_cost": "5.99",
    "total_cost": "599.00",
    "expected_delivery": "2024-01-25",
    "is_received": false
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440004",
    "purchase_order": "550e8400-e29b-41d4-a716-446655440000",
    "formulation": "550e8400-e29b-41d4-a716-446655440005",
    "formulation_name": "Ibuprofen 400mg",
    "formulation_details": "400mg Tablet",
    "quantity": 50,
    "received_quantity": 25,
    "unit_cost": "13.03",
    "total_cost": "651.75",
    "expected_delivery": "2024-01-25",
    "is_received": false
  },
  {
    "id": "550e8400-e29b-41d4-a716-446655440006",
    "purchase_order": "550e8400-e29b-41d4-a716-446655440004",
    "formulation": "550e8400-e29b-41d4-a716-446655440007",
    "formulation_name": "Amoxicillin 250mg",
    "formulation_details": "250mg Capsule",
    "quantity": 200,
    "received_quantity": 200,
    "unit_cost": "4.25",
    "total_cost": "850.50",
    "expected_delivery": "2024-01-28",
    "is_received": true
  }
]
```

---

## 5. Frontend Implementation Recommendations

### 5.1 Key Components to Build

1. **Supplier Management**

   - Supplier list with search and filtering
   - Supplier creation/editing form
   - Supplier details view with purchase history

2. **Purchase Order Dashboard**

   - Overview of all purchase orders with status indicators
   - Quick filters by status, supplier, date range
   - Summary statistics (total orders, pending amounts, etc.)
   - Reception status indicators for partially received orders

3. **Purchase Order Creation**

   - Multi-step form for creating purchase orders
   - Item selection with formulation search
   - Cost calculation and validation
   - Supplier selection with contact information

4. **Purchase Order Details**

   - Detailed view of purchase order with all items
   - Status update functionality
   - Enhanced item receipt processing with partial reception support
   - Delivery tracking with reception status
   - Reception status dashboard

5. **Purchase Order Items Management**

   - Add/remove items from purchase orders
   - Quantity and cost updates
   - Delivery date management
   - Reception quantity tracking

6. **Reception Management**
   - Reception status dashboard
   - Partial reception forms
   - Reception history tracking
   - Remaining quantity indicators

### 5.2 Status Workflow

```
Draft → Ordered → Received
```

**Status Details:**

- **`Draft`**: Order is being prepared, items can be added/modified
- **`Ordered`**: Order confirmed with supplier, items are being shipped
- **`Received`**: All items have been received and processed

### 5.3 Reception Status Types

- **`Fully Received`**: All ordered quantity has been received
- **`Partially Received`**: Some quantity received, more pending
- **`Pending`**: No items received yet

### 5.4 Error Handling

- Handle 400 errors for validation failures
- Handle 401 errors for authentication issues
- Handle 403 errors for permission issues
- Handle 404 errors for not found resources
- Handle 500 errors for server issues

### 5.5 Real-time Updates

Consider implementing WebSocket connections for:

- Status changes notifications
- New purchase order alerts
- Delivery updates
- Reception status changes

### 5.6 Data Validation

- Validate quantities are positive integers
- Validate costs are positive decimals
- Validate delivery dates are in the future
- Validate supplier selection
- Validate formulation selection
- Validate received quantities don't exceed ordered quantities

---

## 6. Testing Scenarios

### 6.1 Happy Path Testing

1. Create a new supplier
2. Create a draft purchase order
3. Add items to the purchase order
4. Update status to "Ordered"
5. Receive items partially and verify status stays "Ordered"
6. Receive remaining items and verify status changes to "Received"

### 6.2 Partial Reception Testing

1. Create purchase order with multiple items
2. Receive partial quantities for some items
3. Verify reception status shows "Partially Received"
4. Verify purchase order status remains "Ordered"
5. Receive remaining quantities
6. Verify status changes to "Received"

### 6.3 Edge Cases

1. Try to create purchase order without supplier
2. Try to add item with negative quantity
3. Try to update status to invalid value
4. Try to receive more items than ordered
5. Try to access purchase order from different tenant
6. Try to receive items for already fully received items

### 6.4 Performance Testing

1. Load large lists of purchase orders
2. Test pagination with large datasets
3. Test search and filtering performance
4. Test concurrent updates
5. Test reception status calculations

---

## 7. Security Considerations

1. **Authentication**: Ensure all requests include valid JWT tokens
2. **Authorization**: Verify user has access to the requested tenant/store
3. **Input Validation**: Validate all user inputs on frontend and backend
4. **CSRF Protection**: Implement CSRF tokens for state-changing operations
5. **Data Sanitization**: Sanitize all data before displaying to users

---

## 8. Integration Points

### 8.1 Inventory Integration

- When items are received, update inventory levels
- Link formulations to purchase order items
- Track cost of goods for inventory valuation
- Handle partial receptions in inventory updates

### 8.2 Store Context

- All operations are scoped to the current store
- Store code must be provided in headers
- Multi-store support for enterprise customers

### 8.3 Tenant Isolation

- All data is isolated by tenant
- Users can only access their tenant's data
- Cross-tenant data access is prevented

---

## 9. Advanced Features

### 9.1 Partial Reception Workflows

- **Multiple Deliveries**: Support receiving items in multiple batches
- **Quality Control**: Reject some items while accepting others
- **Backorders**: Handle items that are out of stock from supplier
- **Returns**: Process returned items and adjust reception quantities

### 9.2 Reception Tracking

- **Reception History**: Track all reception events with timestamps
- **User Tracking**: Record which user processed each reception
- **Notes**: Add notes to reception events for quality issues, etc.
- **Photos**: Attach photos of received items for verification

### 9.3 Reporting and Analytics

- **Reception Efficiency**: Track time from order to reception
- **Supplier Performance**: Analyze supplier delivery reliability
- **Cost Tracking**: Monitor actual vs expected costs
- **Inventory Impact**: Track how receptions affect inventory levels

This guide provides a comprehensive foundation for implementing a robust purchase order management frontend that integrates seamlessly with the pharmacy backend system, including advanced partial reception handling and detailed status tracking.
