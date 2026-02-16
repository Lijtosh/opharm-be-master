# 🏥 Pharmacy Inventory Management - API Consumption Plan

## 📋 **Overview**

This document provides a comprehensive guide for consuming the Pharmacy Inventory Management API. It covers all inventory flows, endpoints, request/response payloads, and business logic without any frontend implementation details.

---

## 🔐 **Authentication & Headers**

### **Required Headers**

```http
Authorization: Bearer <access_token>
X-Store-Code: <store_code>
Content-Type: application/json
```

### **Authentication Flow**

1. **OAuth2 Authentication**: Use Bearer token from external auth service
2. **Store Context**: Set X-Store-Code header for all inventory operations
3. **Multi-tenant**: All operations are automatically scoped to the authenticated user's tenant

---

## 📦 **Core Inventory Flows**

### **Flow 1: Initial Inventory Setup**

#### **1.1 Download Template**

```http
GET /api/v1/inventory/initial/template/
```

**Response:**

```json
{
  "template": {
    "template_version": "1.0",
    "description": "Initial inventory setup template",
    "sample_data": {
      "medicines": [
        {
          "name": "Paracetamol",
          "description": "Pain reliever and fever reducer",
          "formulations": [
            {
              "strength": "500mg",
              "form": "Tablet",
              "manufacturer": "ABC Pharmaceuticals",
              "price_per_pack": "5.99",
              "pack_size": 20,
              "is_tax_inclusive": true,
              "tax_rate": "0.08",
              "is_prescription_required": false,
              "initial_stock": [
                {
                  "store_id": "uuid-store-id",
                  "batch_number": "BATCH001",
                  "expiry_date": "2025-12-31",
                  "quantity": 100,
                  "unit_cost": "3.50",
                  "supplier_name": "ABC Pharmaceuticals"
                }
              ]
            }
          ]
        }
      ],
      "units": [
        { "name": "Tablet", "symbol": "tab" },
        { "name": "Capsule", "symbol": "cap" },
        { "name": "Milliliter", "symbol": "ml" }
      ]
    }
  },
  "download_url": "/api/v1/inventory/initial/template/download/",
  "message": "Template generated successfully"
}
```

#### **1.2 Validate Bulk Data**

```http
POST /api/v1/inventory/initial/validate/
```

**Request Payload:**

```json
{
  "medicines": [
    {
      "name": "Ibuprofen",
      "description": "Anti-inflammatory medication",
      "formulations": [
        {
          "strength": "400mg",
          "form": "Tablet",
          "manufacturer": "XYZ Pharmaceuticals",
          "price_per_pack": "8.99",
          "pack_size": 30,
          "is_tax_inclusive": true,
          "tax_rate": "0.08",
          "is_prescription_required": false,
          "initial_stock": [
            {
              "store_id": "uuid-store-id",
              "batch_number": "IBU001",
              "expiry_date": "2025-12-31",
              "quantity": 50,
              "unit_cost": "5.50",
              "supplier_name": "XYZ Pharmaceuticals"
            }
          ]
        }
      ]
    }
  ],
  "units": [
    { "name": "Tablet", "symbol": "tab" },
    { "name": "Pack", "symbol": "pack" }
  ]
}
```

**Response:**

```json
{
  "valid": true,
  "errors": [],
  "warnings": ["Some items have missing expiry dates"],
  "summary": {
    "total_medicines": 1,
    "total_formulations": 1,
    "total_batches": 1,
    "total_units": 2
  }
}
```

#### **1.3 Import Initial Inventory**

```http
POST /api/v1/inventory/initial/import/
```

**Request Payload:** Same as validation payload

**Response:**

```json
{
  "message": "Bulk import completed successfully",
  "items_imported": 50,
  "items_skipped": 2,
  "errors": [],
  "summary": {
    "medicines_created": 10,
    "formulations_created": 25,
    "batches_created": 50,
    "units_created": 5
  }
}
```

---

### **Flow 2: Complete Medicine Setup Flow**

This flow shows the complete process from creating a medicine to having it ready for sale, including formulations, units, pricing, and inventory.

#### **Step 2.1: Create Medicine**

```http
POST /api/v1/inventory/medicines/
```

**Request Payload:**

```json
{
  "name": "Paracetamol",
  "description": "Pain reliever and fever reducer"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Paracetamol",
  "description": "Pain reliever and fever reducer",
  "formulations": []
}
```

#### **Step 2.2: Create Units (if not exists)**

```http
POST /api/v1/inventory/units/
```

**Request Payload:**

```json
{
  "name": "Tablet",
  "symbol": "tab"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440002",
  "name": "Tablet",
  "symbol": "tab"
}
```

#### **Step 2.3: Create Formulation**

```http
POST /api/v1/inventory/formulations/
```

**Request Payload:**

```json
{
  "medicine": "550e8400-e29b-41d4-a716-446655440000",
  "strength": "500mg",
  "form": "Tablet",
  "manufacturer": "ABC Pharmaceuticals",
  "price_per_pack": "5.99",
  "pack_size": 20,
  "base_unit": "550e8400-e29b-41d4-a716-446655440002",
  "is_tax_inclusive": true,
  "tax_rate": "0.08",
  "is_prescription_required": false
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440001",
  "medicine": "550e8400-e29b-41d4-a716-446655440000",
  "medicine_name": "Paracetamol",
  "strength": "500mg",
  "form": "Tablet",
  "manufacturer": "ABC Pharmaceuticals",
  "price_per_pack": "5.99",
  "pack_size": 20,
  "is_tax_inclusive": true,
  "tax_rate": "0.08",
  "is_prescription_required": false
}
```

#### **Step 2.4: Set Unit Prices**

```http
POST /api/v1/inventory/unit-prices/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "unit": "550e8400-e29b-41d4-a716-446655440002",
  "sell_price": "0.25"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440004",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "unit": "550e8400-e29b-41d4-a716-446655440002",
  "unit_name": "Tablet",
  "unit_symbol": "tab",
  "sell_price": "0.25",
  "is_active": true
}
```

#### **Step 2.5: Add Initial Inventory**

```http
POST /api/v1/inventory/batches/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "batch_number": "BATCH001",
  "expiry_date": "2025-12-31",
  "quantity": 100,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440006"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440007",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "formulation_name": "Paracetamol 500mg Tablet",
  "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
  "store": "550e8400-e29b-41d4-a716-446655440002",
  "store_name": "Main Store",
  "batch_number": "BATCH001",
  "expiry_date": "2025-12-31",
  "quantity": 100,
  "days_to_expiry": 365,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440006"
}
```

#### **Step 2.6: Verify Medicine is Ready for Sale**

```http
GET /api/v1/inventory/formulations/pos_list/?search=Paracetamol
```

**Response:**

```json
{
  "count": 1,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "medicine": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Paracetamol",
      "medicine_description": "Pain reliever and fever reducer",
      "strength": "500mg",
      "form": "TABLET",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false,
      "total_stock": 100,
      "available_stock": 100,
      "expiring_soon": 0,
      "low_stock": false,
      "unit_prices": {
        "tab": "0.25"
      },
      "available_units": ["tab"],
      "base_unit_name": "Tablet",
      "base_unit_symbol": "tab"
    }
  ]
}
```

#### **Step 2.7: Add Multiple Formulations (Optional)**

```http
POST /api/v1/inventory/formulations/
```

**Request Payload:**

```json
{
  "medicine": "550e8400-e29b-41d4-a716-446655440000",
  "strength": "250mg",
  "form": "Tablet",
  "manufacturer": "ABC Pharmaceuticals",
  "price_per_pack": "3.99",
  "pack_size": 20,
  "base_unit": "550e8400-e29b-41d4-a716-446655440002",
  "is_tax_inclusive": true,
  "tax_rate": "0.08",
  "is_prescription_required": false
}
```

**Then repeat Steps 2.4-2.6 for the new formulation.**

---

### **Flow 2.1: Medicine Management (CRUD Operations)**

#### **2.1.1 List Medicines**

```http
GET /api/v1/inventory/medicines/
```

**Query Parameters:**

- `search`: Search by medicine name
- `page`: Page number for pagination

**Response:**

```json
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Paracetamol",
      "description": "Pain reliever and fever reducer",
      "formulations": [
        {
          "id": "550e8400-e29b-41d4-a716-446655440001",
          "strength": "500mg",
          "form": "Tablet",
          "manufacturer": "ABC Pharmaceuticals",
          "price_per_pack": "5.99",
          "pack_size": 20
        }
      ]
    }
  ]
}
```

#### **2.1.2 Get Medicine Details**

```http
GET /api/v1/inventory/medicines/{medicine_id}/
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Paracetamol",
  "description": "Pain reliever and fever reducer",
  "formulations": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "strength": "500mg",
      "form": "Tablet",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false
    }
  ]
}
```

#### **2.1.3 Update Medicine**

```http
PUT /api/v1/inventory/medicines/{medicine_id}/
```

**Request Payload:**

```json
{
  "name": "Paracetamol (Updated)",
  "description": "Updated description for pain reliever"
}
```

#### **2.1.4 Delete Medicine**

```http
DELETE /api/v1/inventory/medicines/{medicine_id}/
```

**Response:** 204 No Content

---

### **Flow 3: Sales Flow (Inventory Consumption)**

This flow shows how inventory is consumed during sales operations, including stock deduction, transaction recording, and stock availability checks.

#### **Step 3.1: Check Stock Availability**

```http
GET /api/v1/inventory/formulations/pos_list/?search=Paracetamol
```

**Response:**

```json
{
  "count": 1,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "medicine": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Paracetamol",
      "medicine_description": "Pain reliever and fever reducer",
      "strength": "500mg",
      "form": "TABLET",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false,
      "total_stock": 100,
      "available_stock": 100,
      "expiring_soon": 0,
      "low_stock": false,
      "unit_prices": {
        "tab": "0.25",
        "pack": "4.50"
      },
      "available_units": ["tab", "pack"],
      "base_unit_name": "Tablet",
      "base_unit_symbol": "tab"
    }
  ]
}
```

#### **Step 3.2: Deduct Stock (FEFO Logic)**

```http
POST /api/v1/inventory/batches/deduct_stock/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "quantity": 5,
  "reference_id": "SALE-2024-001",
  "reason": "Customer sale"
}
```

**Response:**

```json
{
  "message": "Stock deduction completed successfully",
  "deduction_id": "550e8400-e29b-41d4-a716-446655440014",
  "formulation": "Paracetamol 500mg Tablet",
  "quantity_deducted": 5,
  "remaining_stock": 95,
  "batches_used": [
    {
      "batch_number": "BATCH001",
      "quantity_deducted": 5,
      "remaining_quantity": 95
    }
  ]
}
```

#### **Step 3.3: Verify Stock Update**

```http
GET /api/v1/inventory/batches/?formulation=550e8400-e29b-41d4-a716-446655440001
```

**Response:**

```json
{
  "count": 1,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440007",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "batch_number": "BATCH001",
      "expiry_date": "2025-12-31",
      "quantity": 95,
      "days_to_expiry": 365
    }
  ]
}
```

#### **Step 3.4: Check Transaction History**

```http
GET /api/v1/inventory/transactions/?formulation=550e8400-e29b-41d4-a716-446655440001
```

**Response:**

```json
{
  "count": 2,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440012",
      "transaction_type": "PURCHASE",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "batch": "550e8400-e29b-41d4-a716-446655440007",
      "batch_number": "BATCH001",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "quantity_delta": 100,
      "reference_id": "PO-2024-001",
      "reason": "Purchase",
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440013",
      "transaction_type": "SALE",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "batch": "550e8400-e29b-41d4-a716-446655440007",
      "batch_number": "BATCH001",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "quantity_delta": -5,
      "reference_id": "SALE-2024-001",
      "reason": "Customer sale",
      "created_at": "2024-01-15T11:00:00Z"
    }
  ]
}
```

#### **Step 3.5: Handle Insufficient Stock**

```http
POST /api/v1/inventory/batches/deduct_stock/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "quantity": 200,
  "reference_id": "SALE-2024-002",
  "reason": "Customer sale"
}
```

**Response (Error):**

```json
{
  "error": "Insufficient stock",
  "message": "Only 95 units available, requested 200",
  "available_stock": 95,
  "requested_quantity": 200,
  "shortfall": 105
}
```

---

### **Flow 4: Formulation Management**

#### **4.1 Create Formulation**

```http
POST /api/v1/inventory/formulations/
```

**Request Payload:**

```json
{
  "medicine": "550e8400-e29b-41d4-a716-446655440000",
  "strength": "500mg",
  "form": "Tablet",
  "manufacturer": "ABC Pharmaceuticals",
  "price_per_pack": "5.99",
  "pack_size": 20,
  "base_unit": "550e8400-e29b-41d4-a716-446655440002",
  "is_tax_inclusive": true,
  "tax_rate": "0.08",
  "is_prescription_required": false
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440001",
  "medicine": "550e8400-e29b-41d4-a716-446655440000",
  "medicine_name": "Paracetamol",
  "strength": "500mg",
  "form": "Tablet",
  "manufacturer": "ABC Pharmaceuticals",
  "price_per_pack": "5.99",
  "pack_size": 20,
  "is_tax_inclusive": true,
  "tax_rate": "0.08",
  "is_prescription_required": false
}
```

#### **4.2 List Formulations**

```http
GET /api/v1/inventory/formulations/
```

**Query Parameters:**

- `medicine`: Filter by medicine ID
- `search`: Search by formulation details

**Response:**

```json
{
  "count": 25,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "medicine": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Paracetamol",
      "strength": "500mg",
      "form": "Tablet",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false
    }
  ]
}
```

#### **4.3 Get POS Formulations (with stock info)**

```http
GET /api/v1/inventory/formulations/pos_list/
```

**Response:**

```json
{
  "count": 25,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "medicine": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Paracetamol",
      "medicine_description": "Pain reliever and fever reducer",
      "strength": "500mg",
      "form": "TABLET",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false,
      "total_stock": 150,
      "available_stock": 120,
      "expiring_soon": 30,
      "low_stock": false,
      "unit_prices": {
        "tab": "0.25",
        "pack": "4.50"
      },
      "available_units": ["tab", "pack"],
      "base_unit_name": "Tablet",
      "base_unit_symbol": "tab"
    }
  ]
}
```

---

### **Flow 5: Unit Management**

#### **5.1 Create Unit**

```http
POST /api/v1/inventory/units/
```

**Request Payload:**

```json
{
  "name": "Tablet",
  "symbol": "tab"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440002",
  "name": "Tablet",
  "symbol": "tab"
}
```

#### **5.2 List Units**

```http
GET /api/v1/inventory/units/
```

**Response:**

```json
{
  "count": 10,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "name": "Tablet",
      "symbol": "tab"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440003",
      "name": "Pack",
      "symbol": "pack"
    }
  ]
}
```

---

### **Flow 6: Unit Pricing**

#### **6.1 Set Unit Price**

```http
POST /api/v1/inventory/unit-prices/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "unit": "550e8400-e29b-41d4-a716-446655440002",
  "sell_price": "0.25"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440004",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "unit": "550e8400-e29b-41d4-a716-446655440002",
  "unit_name": "Tablet",
  "unit_symbol": "tab",
  "sell_price": "0.25",
  "is_active": true
}
```

#### **6.2 Get Unit Prices by Formulation**

```http
GET /api/v1/inventory/unit-prices/by_formulation/?formulation=550e8400-e29b-41d4-a716-446655440001
```

**Response:**

```json
{
  "count": 2,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440004",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "unit": "550e8400-e29b-41d4-a716-446655440002",
      "unit_name": "Tablet",
      "unit_symbol": "tab",
      "sell_price": "0.25",
      "is_active": true
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440005",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "unit": "550e8400-e29b-41d4-a716-446655440003",
      "unit_name": "Pack",
      "unit_symbol": "pack",
      "sell_price": "4.50",
      "is_active": true
    }
  ]
}
```

---

### **Flow 7: Inventory Batch Management**

#### **7.1 Create Batch**

```http
POST /api/v1/inventory/batches/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "batch_number": "BATCH001",
  "expiry_date": "2025-12-31",
  "quantity": 100,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440006"
}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440007",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "formulation_name": "Paracetamol 500mg Tablet",
  "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
  "store": "550e8400-e29b-41d4-a716-446655440002",
  "store_name": "Main Store",
  "batch_number": "BATCH001",
  "expiry_date": "2025-12-31",
  "quantity": 100,
  "days_to_expiry": 365,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440006"
}
```

#### **7.2 List Batches**

```http
GET /api/v1/inventory/batches/
```

**Query Parameters:**

- `formulation`: Filter by formulation ID
- `medicine`: Filter by medicine ID (across all formulations)
- `store`: Filter by store ID

**Response:**

```json
{
  "count": 5,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440007",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "batch_number": "BATCH001",
      "expiry_date": "2025-12-31",
      "quantity": 100,
      "days_to_expiry": 365
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440008",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "batch_number": "BATCH002",
      "expiry_date": "2026-06-30",
      "quantity": 50,
      "days_to_expiry": 730
    }
  ]
}
```

#### **7.3 Get Batch Details**

```http
GET /api/v1/inventory/batches/{batch_id}/
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440007",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "formulation_name": "Paracetamol 500mg Tablet",
  "formulation_details": "500mg Tablet - ABC Pharmaceuticals",
  "store": "550e8400-e29b-41d4-a716-446655440002",
  "store_name": "Main Store",
  "batch_number": "BATCH001",
  "expiry_date": "2025-12-31",
  "quantity": 100,
  "days_to_expiry": 365,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440006",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### **7.4 Update Batch**

```http
PUT /api/v1/inventory/batches/{batch_id}/
```

**Request Payload:**

```json
{
  "quantity": 90,
  "expiry_date": "2025-12-31"
}
```

#### **7.5 Delete Batch**

```http
DELETE /api/v1/inventory/batches/{batch_id}/
```

**Response:** 204 No Content

---

### **Flow 8: Stock Operations**

#### **8.1 Add Stock**

```http
POST /api/v1/inventory/batches/
```

**Request Payload:**

```json
{
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "batch_number": "BATCH003",
  "expiry_date": "2026-01-15",
  "quantity": 75,
  "purchase_order_item": "550e8400-e29b-41d4-a716-446655440009"
}
```

**Business Logic:**

- If batch with same `batch_number` and `expiry_date` exists → Add to existing batch
- If different batch details → Create new batch
- Automatically creates inventory transaction

#### **8.2 Transfer Stock Between Stores**

```http
POST /api/v1/inventory/batches/transfer_stock/
```

**Request Payload:**

```json
{
  "from_store": "550e8400-e29b-41d4-a716-446655440002",
  "to_store": "550e8400-e29b-41d4-a716-446655440003",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "quantity": 25,
  "reason": "Store transfer"
}
```

**Response:**

```json
{
  "message": "Stock transfer completed successfully",
  "transfer_id": "550e8400-e29b-41d4-a716-446655440010",
  "from_store": "Main Store",
  "to_store": "Branch Store",
  "items_transferred": 25
}
```

#### **8.3 Adjust Stock**

```http
POST /api/v1/inventory/batches/adjust_stock/
```

**Request Payload:**

```json
{
  "batch_id": "550e8400-e29b-41d4-a716-446655440007",
  "new_quantity": 95,
  "reason": "Damage adjustment"
}
```

**Response:**

```json
{
  "message": "Stock adjustment completed successfully",
  "adjustment_id": "550e8400-e29b-41d4-a716-446655440011",
  "batch": "BATCH001",
  "quantity_adjusted": -5,
  "new_quantity": 95
}
```

---

### **Flow 9: Inventory Transactions**

#### **9.1 List Transactions**

```http
GET /api/v1/inventory/transactions/
```

**Query Parameters:**

- `transaction_type`: Filter by type (purchase, sale, return, adjustment)
- `formulation`: Filter by formulation ID
- `batch`: Filter by batch ID
- `date_from`: Filter from date
- `date_to`: Filter to date

**Response:**

```json
{
  "count": 50,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440012",
      "transaction_type": "PURCHASE",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "batch": "550e8400-e29b-41d4-a716-446655440007",
      "batch_number": "BATCH001",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "quantity_delta": 100,
      "reference_id": "PO-2024-001",
      "reason": "Purchase",
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440013",
      "transaction_type": "SALE",
      "formulation": "550e8400-e29b-41d4-a716-446655440001",
      "formulation_name": "Paracetamol 500mg Tablet",
      "batch": "550e8400-e29b-41d4-a716-446655440007",
      "batch_number": "BATCH001",
      "store": "550e8400-e29b-41d4-a716-446655440002",
      "store_name": "Main Store",
      "quantity_delta": -5,
      "reference_id": "SALE-2024-001",
      "reason": "Sale",
      "created_at": "2024-01-15T11:00:00Z"
    }
  ]
}
```

#### **9.2 Get Transaction Details**

```http
GET /api/v1/inventory/transactions/{transaction_id}/
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440012",
  "transaction_type": "PURCHASE",
  "formulation": "550e8400-e29b-41d4-a716-446655440001",
  "formulation_name": "Paracetamol 500mg Tablet",
  "batch": "550e8400-e29b-41d4-a716-446655440007",
  "batch_number": "BATCH001",
  "store": "550e8400-e29b-41d4-a716-446655440002",
  "store_name": "Main Store",
  "quantity_delta": 100,
  "reference_id": "PO-2024-001",
  "reason": "Purchase",
  "created_at": "2024-01-15T10:30:00Z"
}
```

---

### **Flow 10: POS Products**

#### **10.1 Get POS Products**

```http
GET /api/v1/inventory/products/
```

**Query Parameters:**

- `medicine`: Filter by medicine ID
- `search`: Search by medicine name or formulation details
- `in_stock`: Filter to show only products with available stock
- `low_stock`: Filter to show only low stock products

**Response:**

```json
{
  "count": 25,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "medicine": "550e8400-e29b-41d4-a716-446655440000",
      "medicine_name": "Paracetamol",
      "medicine_description": "Pain reliever and fever reducer",
      "strength": "500mg",
      "form": "TABLET",
      "manufacturer": "ABC Pharmaceuticals",
      "price_per_pack": "5.99",
      "pack_size": 20,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false,
      "total_stock": 150,
      "available_stock": 120,
      "expiring_soon": 30,
      "low_stock": false,
      "unit_prices": {
        "tab": "0.25",
        "pack": "4.50"
      },
      "available_units": ["tab", "pack"],
      "base_unit_name": "Tablet",
      "base_unit_symbol": "tab"
    }
  ]
}
```

---

### **Flow 11: Inventory Summary**

#### **11.1 Get Inventory Summary**

```http
GET /api/v1/inventory/initial/summary/
```

**Response:**

```json
{
  "total_medicines": 150,
  "total_formulations": 300,
  "total_batches": 500,
  "low_stock_items": 5,
  "expiring_soon": 10,
  "total_stock_value": 25000.0,
  "store_summary": {
    "main_store": {
      "total_items": 200,
      "low_stock": 3,
      "expiring_soon": 5
    },
    "branch_store": {
      "total_items": 150,
      "low_stock": 2,
      "expiring_soon": 5
    }
  }
}
```

---

## 🔄 **Business Logic Flows**

### **Stock Addition Logic**

1. **Check for existing batch** with same `batch_number` and `expiry_date`
2. **If exists**: Add quantity to existing batch
3. **If not exists**: Create new batch
4. **Create transaction record** for audit trail

### **Stock Deduction Logic (FEFO)**

1. **Get all batches** for formulation with `quantity > 0`
2. **Order by expiry_date** (First Expired, First Out)
3. **Deduct from batches** in order until quantity satisfied
4. **Create transaction records** for each deduction
5. **Raise error** if insufficient stock

### **Stock Availability Check**

1. **Sum all batch quantities** for formulation
2. **Return total available stock**
3. **Check against required quantity**

### **Low Stock Detection**

1. **Calculate total stock** across all batches
2. **Compare against threshold** (configurable)
3. **Flag as low stock** if below threshold

### **Expiry Management**

1. **Calculate days to expiry** for each batch
2. **Flag as expiring soon** if ≤ 30 days
3. **Exclude expired batches** from available stock

---

## ⚠️ **Error Handling**

### **Common Error Responses**

#### **400 Bad Request**

```json
{
  "error": "Validation failed",
  "details": {
    "formulation": ["This field is required"],
    "quantity": ["Must be a positive number"]
  }
}
```

#### **401 Unauthorized**

```json
{
  "error": "Authentication required",
  "message": "Please provide valid authentication token"
}
```

#### **403 Forbidden**

```json
{
  "error": "No store context set",
  "message": "Please include X-Store-Code header"
}
```

#### **404 Not Found**

```json
{
  "error": "Resource not found",
  "message": "The requested batch does not exist"
}
```

#### **409 Conflict**

```json
{
  "error": "Insufficient stock",
  "message": "Only 50 units available, requested 100",
  "available_stock": 50,
  "requested_quantity": 100
}
```

#### **500 Internal Server Error**

```json
{
  "error": "Internal server error",
  "message": "An unexpected error occurred"
}
```

---

## 📊 **Data Models Summary**

### **Core Entities**

- **Medicine**: Generic drug (e.g., Paracetamol)
- **Formulation**: Specific version (e.g., Paracetamol 500mg Tablet)
- **Unit**: Measurement unit (e.g., Tablet, Pack)
- **Batch**: Stock batch with expiry and quantity
- **Transaction**: Audit trail for all stock movements

### **Relationships**

- Medicine → Formulations (1:many)
- Formulation → Batches (1:many)
- Formulation → Unit Prices (1:many)
- Batch → Transactions (1:many)
- Store → Batches (1:many)

### **Key Fields**

- **Batch**: `batch_number`, `expiry_date`, `quantity`
- **Transaction**: `quantity_delta`, `reference_id`, `reason`
- **Formulation**: `strength`, `form`, `manufacturer`
- **Unit Price**: `sell_price`, `is_active`

---

## 🎯 **API Consumption Best Practices**

### **1. Authentication**

- Always include Bearer token
- Set X-Store-Code header for all operations
- Handle 401/403 errors gracefully

### **2. Error Handling**

- Check response status codes
- Parse error messages for user feedback
- Implement retry logic for transient errors

### **3. Data Validation**

- Validate data before sending to API
- Handle validation errors from API
- Implement client-side validation

### **4. Pagination**

- Handle paginated responses
- Implement infinite scroll or pagination controls
- Track total count for UI display

### **5. Real-time Updates**

- Poll for stock changes during active sessions
- Implement WebSocket connections if available
- Cache frequently accessed data

### **6. Batch Operations**

- Use bulk endpoints for initial setup
- Implement progress indicators for bulk operations
- Handle partial failures gracefully

---

## 📈 **Performance Considerations**

### **1. Caching**

- Cache medicine and formulation lists
- Cache unit prices for POS operations
- Implement cache invalidation on updates

### **2. Optimizations**

- Use specific endpoints (e.g., POS list) for different use cases
- Implement search and filtering on client side when possible
- Use pagination for large datasets

### **3. Monitoring**

- Track API response times
- Monitor error rates
- Implement health checks

---

This comprehensive API consumption plan covers all inventory management flows, from initial setup to daily operations, with detailed request/response examples and business logic explanations.
