# Initial Inventory Setup Flow Documentation

## 🏥 Overview

The pharmacy management system provides a comprehensive initial inventory setup flow that allows new pharmacies to quickly and efficiently add their existing inventory to the system. This document outlines the complete process for setting up initial inventory, including multiple approaches and best practices.

## 🔄 Initial Inventory Setup Flows

### **Flow 1: Template-Based Bulk Import (Recommended)**

#### **Step 1: Download Template**

```
Admin → Get Template → Download Excel/CSV → Fill with Inventory Data
```

**Endpoint:** `GET /api/v1/inventory/initial/template/`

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
    },
    "instructions": [
      "1. Replace sample data with your actual inventory",
      "2. Ensure all required fields are filled",
      "3. Use valid store IDs from your system",
      "4. Set appropriate expiry dates (future dates only)",
      "5. Use positive quantities and prices"
    ]
  },
  "download_url": "/api/v1/inventory/initial/template/download/",
  "message": "Template generated successfully"
}
```

#### **Step 2: Validate Data**

```
Admin → Upload Filled Template → Validate → Fix Errors → Re-validate
```

**Endpoint:** `POST /api/v1/inventory/initial/validate/`

**Request Body:**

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
          "initial_stock": [
            {
              "store_id": "uuid-store-id",
              "batch_number": "IBU001",
              "expiry_date": "2025-06-30",
              "quantity": 75
            }
          ]
        }
      ]
    }
  ],
  "units": [
    { "name": "Tablet", "symbol": "tab" },
    { "name": "Capsule", "symbol": "cap" }
  ]
}
```

**Response:**

```json
{
  "is_valid": true,
  "errors": [],
  "warnings": ["Medicine 'Paracetamol' already exists, will be skipped"],
  "summary": {
    "total_medicines": 5,
    "total_formulations": 12,
    "total_stock_items": 25
  }
}
```

#### **Step 3: Import Inventory**

```
Admin → Confirm Import → System Creates Medicines/Formulations/Stock → Success
```

**Endpoint:** `POST /api/v1/inventory/initial/bulk_import/`

**Request Body:** (Same as validation)

**Response:**

```json
{
  "results": {
    "medicines_created": 5,
    "formulations_created": 12,
    "stock_items_created": 25,
    "total_value": "1250.75",
    "errors": [],
    "warnings": ["Medicine 'Paracetamol' already exists, skipping"]
  },
  "message": "Bulk import completed successfully"
}
```

### **Flow 2: Manual Entry (Small Pharmacies)**

#### **Step 1: Create Medicine**

```
Admin → Create Medicine → Add Formulations → Add Initial Stock
```

**Endpoint:** `POST /api/v1/inventory/medicines/`

**Request Body:**

```json
{
  "name": "Aspirin",
  "description": "Pain reliever and blood thinner",
  "formulations": [
    {
      "strength": "100mg",
      "form": "Tablet",
      "manufacturer": "Generic Pharma",
      "price_per_pack": "3.99",
      "pack_size": 50,
      "is_tax_inclusive": true,
      "tax_rate": "0.08",
      "is_prescription_required": false
    }
  ]
}
```

#### **Step 2: Add Initial Stock**

```
Admin → Create Batch → Set Quantity → Set Expiry → Create Transaction
```

**Endpoint:** `POST /api/v1/inventory/batches/`

**Request Body:**

```json
{
  "formulation": "uuid-formulation-id",
  "store": "uuid-store-id",
  "batch_number": "ASP001",
  "expiry_date": "2025-12-31",
  "quantity": 200
}
```

### **Flow 3: Hybrid Approach (Large Pharmacies)**

#### **Step 1: Bulk Import Core Inventory**

- Import common medicines and formulations
- Set up basic stock levels

#### **Step 2: Manual Entry for Special Items**

- Add specialty medications
- Add custom formulations
- Add items with special requirements

#### **Step 3: Validation and Adjustment**

- Review imported data
- Adjust quantities and prices
- Add missing information

## 🔧 API Endpoints

### **Initial Inventory Setup**

#### **1. Setup Initial Inventory** `POST /api/v1/inventory/initial/setup/`

- **Purpose**: Main entry point for initial inventory setup
- **Options**: Manual entry, bulk import, template download
- **Admin Only**: Yes

#### **2. Validate Inventory Data** `POST /api/v1/inventory/initial/validate/`

- **Purpose**: Validate inventory data before import
- **Returns**: Validation results with errors and warnings
- **Admin Only**: Yes

#### **3. Get Template** `GET /api/v1/inventory/initial/template/`

- **Purpose**: Get inventory import template
- **Returns**: Template structure with sample data
- **Admin Only**: Yes

#### **4. Bulk Import** `POST /api/v1/inventory/initial/bulk_import/`

- **Purpose**: Import inventory data in bulk
- **Features**: Skip existing, validation, error handling
- **Admin Only**: Yes

#### **5. Get Summary** `GET /api/v1/inventory/initial/summary/`

- **Purpose**: Get current inventory summary
- **Returns**: Statistics and overview
- **Admin Only**: Yes

### **Regular Inventory Management**

#### **1. Medicines** `GET/POST/PUT/DELETE /api/v1/inventory/medicines/`

- **Purpose**: CRUD operations for medicines
- **Features**: Search, filtering, pagination

#### **2. Formulations** `GET/POST/PUT/DELETE /api/v1/inventory/formulations/`

- **Purpose**: CRUD operations for formulations
- **Features**: Medicine filtering, pricing management

#### **3. Batches** `GET/POST/PUT/DELETE /api/v1/inventory/batches/`

- **Purpose**: CRUD operations for inventory batches
- **Features**: Store filtering, expiry tracking

#### **4. Stock Transfer** `POST /api/v1/inventory/batches/transfer_stock/`

- **Purpose**: Transfer stock between stores
- **Features**: Validation, transaction logging

#### **5. Stock Adjustment** `POST /api/v1/inventory/batches/adjust_stock/`

- **Purpose**: Adjust stock quantities
- **Features**: Reason tracking, audit trail

## 📊 Data Structure

### **Medicine Structure**

```json
{
  "name": "Medicine Name",
  "description": "Description",
  "formulations": [
    {
      "strength": "500mg",
      "form": "Tablet",
      "manufacturer": "Manufacturer Name",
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
          "supplier_name": "Supplier Name"
        }
      ]
    }
  ]
}
```

### **Required Fields**

- **Medicine**: `name`
- **Formulation**: `strength`, `form`, `manufacturer`, `price_per_pack`, `pack_size`
- **Stock**: `store_id`, `batch_number`, `expiry_date`, `quantity`

### **Optional Fields**

- **Medicine**: `description`
- **Formulation**: `is_tax_inclusive`, `tax_rate`, `is_prescription_required`, `initial_stock`
- **Stock**: `unit_cost`, `supplier_name`

## 🔐 Validation Rules

### **Data Validation**

1. **Medicine Names**: Must be unique within tenant
2. **Formulation**: Must have unique combination of medicine, strength, form, manufacturer
3. **Batch Numbers**: Must be unique within store
4. **Expiry Dates**: Must be future dates
5. **Quantities**: Must be positive integers
6. **Prices**: Must be positive decimals
7. **Store IDs**: Must be valid stores in tenant

### **Business Rules**

1. **Admin Only**: Initial setup requires admin privileges
2. **Tenant Isolation**: Data is isolated by tenant
3. **Store Access**: Users can only access their assigned stores
4. **Skip Existing**: Option to skip existing medicines/formulations
5. **Transaction Logging**: All stock changes are logged

## 📱 Frontend Integration Examples

### **1. Template Download and Upload**

```javascript
// Download template
const downloadTemplate = async () => {
  const response = await fetch("/api/v1/inventory/initial/template/", {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await response.json();

  // Generate Excel/CSV file from template
  const workbook = generateWorkbook(data.template.sample_data);
  downloadFile(workbook, "inventory_template.xlsx");
};

// Upload and validate
const uploadInventory = async (file) => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch("/api/v1/inventory/initial/validate/", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  });

  const validation = await response.json();

  if (validation.is_valid) {
    // Proceed with import
    await importInventory(formData);
  } else {
    // Show errors and warnings
    showValidationErrors(validation.errors, validation.warnings);
  }
};
```

### **2. Manual Entry Interface**

```javascript
// Create medicine with formulations
const createMedicine = async (medicineData) => {
  const response = await fetch("/api/v1/inventory/medicines/", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(medicineData),
  });

  return await response.json();
};

// Add initial stock
const addInitialStock = async (batchData) => {
  const response = await fetch("/api/v1/inventory/batches/", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(batchData),
  });

  return await response.json();
};
```

### **3. Progress Tracking**

```javascript
// Track import progress
const importWithProgress = async (inventoryData) => {
  const response = await fetch("/api/v1/inventory/initial/bulk_import/", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(inventoryData),
  });

  const result = await response.json();

  if (result.partial_success) {
    showPartialSuccess(result.results);
  } else if (result.results) {
    showSuccess(result.results);
  } else {
    showError(result.error);
  }
};
```

## 🎯 Best Practices

### **1. Data Preparation**

- **Organize Data**: Group medicines by category or supplier
- **Validate Locally**: Check data before uploading
- **Backup Data**: Keep original inventory records
- **Standardize Names**: Use consistent naming conventions

### **2. Import Strategy**

- **Start Small**: Import a few items first to test
- **Validate First**: Always validate before importing
- **Handle Errors**: Review and fix validation errors
- **Monitor Progress**: Track import status and results

### **3. Post-Import**

- **Review Data**: Verify imported information
- **Adjust Quantities**: Update stock levels if needed
- **Set Prices**: Review and adjust pricing
- **Train Staff**: Ensure staff understand the system

### **4. Maintenance**

- **Regular Updates**: Keep inventory current
- **Audit Trail**: Monitor transaction history
- **Backup**: Regular system backups
- **Training**: Ongoing staff training

## 🔄 Workflow Examples

### **Scenario 1: Small Community Pharmacy**

1. **Download template** and fill with 50-100 medicines
2. **Validate data** and fix any errors
3. **Import inventory** in one batch
4. **Review results** and adjust as needed
5. **Start using system** for daily operations

### **Scenario 2: Large Chain Pharmacy**

1. **Download template** and organize by store
2. **Import core inventory** (common medicines)
3. **Manual entry** for specialty items
4. **Validate each store** separately
5. **Train staff** on system usage
6. **Go live** with full inventory

### **Scenario 3: New Pharmacy Opening**

1. **Set up tenant** and stores first
2. **Import supplier catalogs** if available
3. **Add initial stock** based on opening inventory
4. **Configure pricing** and tax settings
5. **Test system** with sample transactions
6. **Launch** with full functionality

## 📊 Monitoring & Analytics

### **Import Analytics**

- **Success Rate**: Percentage of successful imports
- **Error Types**: Most common validation errors
- **Processing Time**: Time taken for bulk imports
- **Data Quality**: Completeness of imported data

### **Inventory Metrics**

- **Total Value**: Current inventory value
- **Stock Levels**: Low stock and overstock items
- **Expiry Tracking**: Items expiring soon
- **Turnover Rate**: Inventory movement patterns

This initial inventory setup system provides flexible, scalable, and user-friendly options for pharmacies of all sizes to quickly establish their inventory in the system while maintaining data integrity and accuracy.
