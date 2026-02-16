# Stock Per Unit Feature

## Overview

The Stock Per Unit feature enhances the `/api/v1/products/` endpoint to provide calculated stock levels for each available unit, preventing overselling and improving user experience in POS systems.

## Problem Solved

**Before:** The system only showed stock in base units (e.g., tablets), but customers wanted to purchase in different units (packs, bottles, etc.). This caused confusion and potential overselling.

**Example:**

- Base stock: 120 tablets
- Pack size: 24 tablets per pack
- Customer wants: 6 packs (144 tablets)
- **Problem:** System shows 120 tablets available, but customer thinks they can buy 6 packs

**After:** The system now shows stock levels for each unit, making it clear what's actually available.

## New Response Structure

### Enhanced `/api/v1/products/` Response

```json
{
  "count": 123,
  "next": "http://api.example.org/products/?page=4",
  "previous": "http://api.example.org/products/?page=2",
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Acetaminophen",
      "strength": "500mg",
      "form": "TABLET",
      "manufacturer": "HealthFirst Pharma",
      "total_stock": 150,
      "available_stock": 120,
      "expiring_soon": 30,
      "low_stock": false,

      // NEW: Stock levels per unit
      "stock_per_unit": {
        "tab": {
          "quantity": 120,
          "unit_name": "Tablet",
          "unit_symbol": "tab",
          "sell_price": "0.25",
          "is_low_stock": false,
          "is_out_of_stock": false
        },
        "pack": {
          "quantity": 5,
          "unit_name": "Pack",
          "unit_symbol": "pack",
          "sell_price": "4.50",
          "is_low_stock": true,
          "is_out_of_stock": false
        }
      },

      // ENHANCED: Unit details with stock information
      "unit_details": [
        {
          "unit_id": "510fd794-cd9c-4004-bf3c-5027762c6b8d",
          "unit_name": "Tablet",
          "unit_symbol": "tab",
          "sell_price": "0.25",
          "is_active": true,
          "available_stock": 120,
          "is_low_stock": false,
          "is_out_of_stock": false
        },
        {
          "unit_id": "f0bc6610-2671-4a0b-8fd4-7ba8666b8c32",
          "unit_name": "Pack",
          "unit_symbol": "pack",
          "sell_price": "4.50",
          "is_active": true,
          "available_stock": 5,
          "is_low_stock": true,
          "is_out_of_stock": false
        }
      ]
    }
  ]
}
```

## Key Features

### 1. **Stock Per Unit Calculation**

The system automatically calculates available stock for each unit using unit conversion factors:

```python
# Example: 120 base units (tablets) with 24 tablets per pack
stock_per_unit = {
    "tab": 120,    # 120 tablets available
    "pack": 5      # 120 ÷ 24 = 5 packs available
}
```

### 2. **Enhanced Unit Details**

Each unit now includes:

- `available_stock`: Quantity available in this unit
- `is_low_stock`: Flag when stock < 10 units
- `is_out_of_stock`: Flag when stock = 0

### 3. **Stock Validation**

The system prevents overselling by validating stock levels in the requested unit:

```python
# Before sale creation
if requested_quantity > available_stock_in_unit:
    raise ValidationError("Insufficient stock")
```

## Implementation Details

### Backend Changes

1. **Enhanced Serializer** (`inventory/serializers.py`):

   - Added `get_stock_per_unit()` method
   - Enhanced `get_unit_details()` method
   - Added `stock_per_unit` field to response

2. **Unit Conversion Logic**:

   - Uses existing `UnitConversion` model
   - Converts base unit stock to each available unit
   - Handles cases where no conversion exists (assumes 1:1)

3. **Stock Validation**:
   - Validates stock availability in the requested unit
   - Prevents overselling across all units

### Frontend Integration

#### **Display Stock Levels**

```javascript
// Show stock for each unit
function displayStockLevels(product) {
  const stockPerUnit = product.stock_per_unit;

  for (const [unitSymbol, stockInfo] of Object.entries(stockPerUnit)) {
    const quantity = stockInfo.quantity;
    const isLowStock = stockInfo.is_low_stock;
    const isOutOfStock = stockInfo.is_out_of_stock;

    console.log(`${unitSymbol}: ${quantity} available`);

    if (isOutOfStock) {
      console.log(`❌ ${unitSymbol} is out of stock`);
    } else if (isLowStock) {
      console.log(`⚠️  ${unitSymbol} is low on stock`);
    }
  }
}
```

#### **Stock Validation Before Sale**

```javascript
// Validate stock before adding to cart
function canAddToCart(product, unitSymbol, quantity) {
  const stockInfo = product.stock_per_unit[unitSymbol];
  if (!stockInfo) return false;

  return stockInfo.quantity >= quantity && !stockInfo.is_out_of_stock;
}

// Example usage
const product = getProduct();
const canAdd = canAddToCart(product, "pack", 3);
if (!canAdd) {
  showError("Insufficient stock for 3 packs");
}
```

#### **UI Indicators**

```javascript
// Show stock status in UI
function getStockStatus(stockInfo) {
  if (stockInfo.is_out_of_stock) return "out-of-stock";
  if (stockInfo.is_low_stock) return "low-stock";
  return "in-stock";
}

// Example React component
function StockIndicator({ stockInfo }) {
  const status = getStockStatus(stockInfo);

  return (
    <div className={`stock-indicator ${status}`}>
      <span>{stockInfo.quantity} available</span>
      {stockInfo.is_low_stock && <span className="warning">⚠️ Low Stock</span>}
      {stockInfo.is_out_of_stock && (
        <span className="error">❌ Out of Stock</span>
      )}
    </div>
  );
}
```

## Benefits

### 1. **Prevents Overselling**

- Clear stock levels for each unit
- Real-time validation before sale
- No more confusion about available quantities

### 2. **Improved User Experience**

- Customers see exactly what's available
- Clear indicators for low stock and out-of-stock items
- Better decision making for purchases

### 3. **Enhanced POS Functionality**

- Accurate stock display in POS systems
- Better inventory management
- Reduced customer complaints

### 4. **Backward Compatibility**

- Existing API calls continue to work
- New fields are additive (don't break existing functionality)
- Gradual migration possible

## Testing

Run the test script to verify functionality:

```bash
python test_stock_per_unit.py
```

This will test:

1. ✅ Stock per unit field exists and contains correct data
2. ✅ Stock validation prevents overselling
3. ✅ Unit conversion calculations are accurate

## Migration Guide

### For Existing Implementations

1. **Update API calls** to use the new `stock_per_unit` field
2. **Add stock validation** before adding items to cart
3. **Display stock warnings** for low stock and out-of-stock items
4. **Update UI** to show stock levels per unit

### Example Migration

**Before:**

```javascript
// Old way - only base unit stock
const baseStock = product.available_stock;
if (baseStock > 0) {
  addToCart(product, quantity);
}
```

**After:**

```javascript
// New way - unit-specific stock
const unitStock = product.stock_per_unit[unitSymbol];
if (unitStock && unitStock.quantity >= quantity && !unitStock.is_out_of_stock) {
  addToCart(product, quantity);
} else {
  showError(`Only ${unitStock?.quantity || 0} ${unitSymbol} available`);
}
```

## Future Enhancements

1. **Real-time Updates**: WebSocket integration for live stock updates
2. **Reservation System**: Hold stock for pending transactions
3. **Stock Alerts**: Notifications when stock reaches thresholds
4. **Batch-level Stock**: Show stock per batch for better tracking

## Support

For questions or issues with the Stock Per Unit feature, please refer to:

- API Documentation: `/api/v1/products/` endpoint
- Test Script: `test_stock_per_unit.py`
- Implementation: `inventory/serializers.py` - `POSFormulationSerializer`
