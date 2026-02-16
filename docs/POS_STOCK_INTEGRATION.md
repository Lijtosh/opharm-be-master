# POS Stock Integration

## Overview

The POS (Point of Sale) system now includes comprehensive stock information to guide sales decisions and prevent overselling. This document explains the new endpoints and data structure.

## New POS Endpoint

### **`GET /api/v1/products/`**

This endpoint provides formulations with enhanced stock information specifically designed for POS use.

#### **Response Structure:**

```json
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
  "stock_batches": [
    {
      "batch_id": "550e8400-e29b-41d4-a716-446655440002",
      "batch_number": "BATCH001",
      "store_name": "Main Store",
      "quantity": 100,
      "expiry_date": "2025-12-31",
      "days_to_expiry": 365,
      "is_expiring_soon": false
    }
  ]
}
```

#### **Stock Information Fields:**

- **`total_stock`**: Total quantity across all user-accessible stores
- **`available_stock`**: Stock excluding items expiring within 7 days
- **`expiring_soon`**: Quantity expiring within 30 days
- **`low_stock`**: Boolean indicating if stock is below 10 units
- **`stock_batches`**: Detailed batch information for inventory management

## POS Integration Benefits

### **1. Stock Availability Guidance**

- **Real-time stock levels** prevent overselling
- **Available vs. total stock** distinction for better decision making
- **Expiry warnings** help prioritize stock usage

### **2. Batch Management**

- **FIFO (First In, First Out)** stock management
- **Expiry tracking** for each batch
- **Store-specific** stock information

### **3. User-Aware Stock Calculation**

- **Role-based access** to store stock
- **Multi-store support** for users with multiple store access
- **Secure stock visibility** based on user permissions

## Implementation Details

### **Stock Calculation Logic:**

1. **Total Stock**: Sum of all batches with quantity > 0 across accessible stores
2. **Available Stock**: Excludes batches expiring within 7 days
3. **Expiring Soon**: Batches expiring within 30 days
4. **Low Stock**: Total stock < 10 units

### **User Store Access:**

- Stock is calculated based on user's assigned stores
- Users only see stock for stores they have access to
- Admin users see stock across all stores

### **Performance Considerations:**

- **Efficient queries** using select_related for batch information
- **Caching-friendly** structure for frequent POS queries
- **Minimal data transfer** with essential stock information only

## Usage Examples

### **Frontend POS Integration:**

```javascript
// Fetch products with stock info for POS
const response = await fetch("/api/v1/products/", {
  headers: {
    Authorization: `Bearer ${token}`,
  },
});

const formulations = await response.json();

// Filter by available stock
const availableFormulations = formulations.filter((f) => f.available_stock > 0);

// Show stock warnings
const lowStockItems = formulations.filter((f) => f.low_stock);
const expiringItems = formulations.filter((f) => f.expiring_soon > 0);
```

### **Stock Validation Before Sale:**

```javascript
// Check stock before adding to cart
function canAddToCart(formulation, quantity) {
  return formulation.available_stock >= quantity;
}

// Show stock status in UI
function getStockStatus(formulation) {
  if (formulation.available_stock === 0) return "out-of-stock";
  if (formulation.low_stock) return "low-stock";
  if (formulation.expiring_soon > 0) return "expiring-soon";
  return "in-stock";
}
```

## API Parameters

### **Query Parameters:**

- **`medicine`**: Filter by medicine ID
- **`search`**: Search by medicine name or formulation details
- **`in_stock`**: Filter to show only products with available stock
- **`low_stock`**: Filter to show only low stock products

### **Example Requests:**

```bash
# Get all products with stock info
GET /api/v1/products/

# Get products for specific medicine
GET /api/v1/products/?medicine=550e8400-e29b-41d4-a716-446655440001

# Search products
GET /api/v1/products/?search=acetaminophen

# Get only products in stock
GET /api/v1/products/?in_stock=true

# Get only low stock products
GET /api/v1/products/?low_stock=true
```

## Error Handling

### **Common Scenarios:**

- **No stock access**: Returns empty stock information
- **Invalid medicine ID**: Returns 400 Bad Request
- **Unauthorized access**: Returns 401 Unauthorized

### **Response Codes:**

- **200**: Success with stock information
- **400**: Invalid parameters
- **401**: Authentication required
- **403**: Insufficient permissions

## Migration Guide

### **For Existing POS Implementations:**

1. **Update API calls** to use `/api/v1/products/`
2. **Add stock validation** before adding items to cart
3. **Display stock warnings** for low stock and expiring items
4. **Implement stock-based UI** (disable out-of-stock items)

### **Backward Compatibility:**

- Original `/api/v1/formulations/` endpoint still available
- New endpoint provides enhanced data without breaking existing functionality

## Testing

### **Test Script:**

```bash
python test_pos_endpoint.py
```

### **Manual Testing:**

1. Start the development server
2. Start the mock auth server
3. Run the test script to verify functionality

## Future Enhancements

### **Planned Features:**

- **Real-time stock updates** via WebSocket
- **Advanced stock alerts** for specific thresholds
- **Batch-specific pricing** for different expiry dates
- **Stock reservation** for pending sales

### **Performance Optimizations:**

- **Database indexing** for stock queries
- **Caching layer** for frequent stock lookups
- **Batch processing** for stock calculations

---

**This integration ensures the POS system has complete visibility into stock levels, enabling better sales decisions and inventory management.**
