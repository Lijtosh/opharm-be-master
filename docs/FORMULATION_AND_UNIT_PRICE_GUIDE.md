# 🏥 Formulation and Unit Price Creation Guide

This guide explains how to create formulations and unit prices in the pharmacy management system.

## 📋 System Overview

The pharmacy system uses a hierarchical structure for managing medicines and their pricing:

```
Medicine (e.g., "Paracetamol")
├── MedicineFormulation (e.g., "Paracetamol 500mg Tablet")
│   ├── FormulationUnitPrice (e.g., "Tablet: $0.25")
│   ├── FormulationUnitPrice (e.g., "Pack: $4.50")
│   └── FormulationUnitPrice (e.g., "Bottle: $8.00")
└── MedicineFormulation (e.g., "Paracetamol 1000mg Tablet")
    ├── FormulationUnitPrice (e.g., "Tablet: $0.50")
    └── FormulationUnitPrice (e.g., "Pack: $7.50")
```

## 🏗️ Data Models

### 1. **Medicine**

- Base medicine (e.g., "Paracetamol", "Ibuprofen")
- Contains name and description
- Can have multiple formulations

### 2. **MedicineFormulation**

- Specific formulation of a medicine (e.g., "500mg Tablet", "1000mg Syrup")
- Contains strength, form, manufacturer, pricing info
- Has a base unit (primary unit for the formulation)

### 3. **Unit**

- Measurement units (e.g., "Tablet", "Pack", "Bottle", "Capsule")
- Used for pricing and inventory tracking

### 4. **FormulationUnitPrice**

- Links a formulation to a specific unit with a sell price
- Allows different pricing for different units
- Supports active/inactive pricing

### 5. **UnitConversion**

- Defines conversion factors between different units for a formulation
- Enables automatic unit conversion (e.g., 1 pack = 20 tablets)
- Used for inventory calculations and pricing conversions

## 🔧 Step-by-Step Creation Process

### **Method 1: Using Django Management Command (Recommended)**

The easiest way to create sample formulations is using the provided management command:

```bash
# Create sample formulations for a tenant
python manage.py create_sample_formulation --tenant=test_pharmacy

# Clear existing data and recreate
python manage.py create_sample_formulation --tenant=test_pharmacy --clear
```

This command creates:

- ✅ Sample units (Tablet, Pack, Bottle, Capsule, Syrup, Ampoule, Vial)
- ✅ Sample medicines (Paracetamol, Ibuprofen, Amoxicillin)
- ✅ Multiple formulations per medicine
- ✅ Unit prices for each formulation

### **Method 2: Using API Endpoints**

#### **Step 1: Create Units**

```bash
# Create basic units
curl -X POST http://localhost:8001/api/v1/inventory/units/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Tablet",
    "symbol": "tab"
  }'

curl -X POST http://localhost:8001/api/v1/inventory/units/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Pack",
    "symbol": "pack"
  }'
```

#### **Step 2: Create Medicine**

```bash
curl -X POST http://localhost:8001/api/v1/inventory/medicines/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Paracetamol",
    "description": "Pain reliever and fever reducer"
  }'
```

#### **Step 3: Create Formulation**

```bash
curl -X POST http://localhost:8001/api/v1/inventory/formulations/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "medicine": "MEDICINE_UUID_FROM_STEP_2",
    "strength": "500mg",
    "form": "Tablet",
    "manufacturer": "ABC Pharmaceuticals",
    "price_per_pack": "5.99",
    "pack_size": 20,
    "base_unit": "UNIT_UUID_FROM_STEP_1",
    "is_tax_inclusive": true,
    "tax_rate": "0.08",
    "is_prescription_required": false
  }'
```

#### **Step 4: Create Unit Prices**

```bash
# Price per tablet
curl -X POST http://localhost:8001/api/v1/inventory/unit-prices/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "formulation": "FORMULATION_UUID_FROM_STEP_3",
    "unit": "TABLET_UNIT_UUID",
    "sell_price": "0.25",
    "is_active": true
  }'

# Price per pack
curl -X POST http://localhost:8001/api/v1/inventory/unit-prices/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "formulation": "FORMULATION_UUID_FROM_STEP_3",
    "unit": "PACK_UNIT_UUID",
    "sell_price": "4.50",
    "is_active": true
  }'
```

#### **Step 5: Create Unit Conversions (Optional)**

```bash
# Define conversion: 1 pack = 20 tablets
curl -X POST http://localhost:8001/api/v1/inventory/conversions/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "formulation": "FORMULATION_UUID_FROM_STEP_3",
    "from_unit": "TABLET_UNIT_UUID",
    "to_unit": "PACK_UNIT_UUID",
    "factor": "0.05"
  }'

# Define reverse conversion: 1 tablet = 0.05 packs
curl -X POST http://localhost:8001/api/v1/inventory/conversions/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "formulation": "FORMULATION_UUID_FROM_STEP_3",
    "from_unit": "PACK_UNIT_UUID",
    "to_unit": "TABLET_UNIT_UUID",
    "factor": "20.0"
  }'
```

### **Method 3: Bulk Import**

For large-scale imports, use the bulk import endpoint:

```bash
curl -X POST http://localhost:8001/api/v1/inventory/initial/setup/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001" \
  -H "Content-Type: application/json" \
  -d '{
    "setup_type": "bulk_import",
    "data": {
      "units": [
        {"name": "Tablet", "symbol": "tab"},
        {"name": "Pack", "symbol": "pack"},
        {"name": "Bottle", "symbol": "bottle"}
      ],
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
              "unit_prices": [
                {
                  "unit_symbol": "tab",
                  "sell_price": "0.25"
                },
                {
                  "unit_symbol": "pack",
                  "sell_price": "4.50"
                }
              ],
              "initial_stock": [
                {
                  "store_id": "STORE_UUID",
                  "batch_number": "BATCH001",
                  "expiry_date": "2025-12-31",
                  "quantity": 100,
                  "unit_cost": "3.50"
                }
              ]
            }
          ]
        }
      ]
    }
  }'
```

## 📊 Available API Endpoints

### **Units Management**

- `GET /api/v1/inventory/units/` - List all units
- `POST /api/v1/inventory/units/` - Create new unit
- `GET /api/v1/inventory/units/{id}/` - Get unit details
- `PUT /api/v1/inventory/units/{id}/` - Update unit
- `DELETE /api/v1/inventory/units/{id}/` - Delete unit

### **Medicines Management**

- `GET /api/v1/inventory/medicines/` - List all medicines
- `POST /api/v1/inventory/medicines/` - Create new medicine
- `GET /api/v1/inventory/medicines/{id}/` - Get medicine details
- `PUT /api/v1/inventory/medicines/{id}/` - Update medicine
- `DELETE /api/v1/inventory/medicines/{id}/` - Delete medicine

### **Formulations Management**

- `GET /api/v1/inventory/formulations/` - List all formulations
- `POST /api/v1/inventory/formulations/` - Create new formulation
- `GET /api/v1/inventory/formulations/{id}/` - Get formulation details
- `PUT /api/v1/inventory/formulations/{id}/` - Update formulation
- `DELETE /api/v1/inventory/formulations/{id}/` - Delete formulation

### **Unit Prices Management**

- `GET /api/v1/inventory/unit-prices/` - List all unit prices
- `POST /api/v1/inventory/unit-prices/` - Create new unit price
- `GET /api/v1/inventory/unit-prices/{id}/` - Get unit price details
- `PUT /api/v1/inventory/unit-prices/{id}/` - Update unit price
- `DELETE /api/v1/inventory/unit-prices/{id}/` - Delete unit price
- `GET /api/v1/inventory/unit-prices/by_formulation/` - Get unit prices for specific formulation

### **Unit Conversions Management**

- `GET /api/v1/inventory/conversions/` - List all unit conversions
- `POST /api/v1/inventory/conversions/` - Create new unit conversion
- `GET /api/v1/inventory/conversions/{id}/` - Get unit conversion details
- `PUT /api/v1/inventory/conversions/{id}/` - Update unit conversion
- `DELETE /api/v1/inventory/conversions/{id}/` - Delete unit conversion

### **Products (POS-ready)**

- `GET /api/v1/inventory/products/` - Get products with stock info for POS

## 💡 Key Concepts

### **FormulationUnitPrice Model**

- Links a formulation to a specific unit with a sell price
- Allows different pricing for different units (tablet vs pack vs bottle)
- Supports active/inactive pricing
- Tracks creation and update timestamps

### **Unit System**

- **Base Unit**: The primary unit for the formulation (e.g., tablet)
- **Conversion Units**: Other units that can be converted (e.g., pack = 20 tablets)
- **Pricing Units**: Units that have specific sell prices

### **Unit Conversions**

- **Conversion Factor**: Defines how many units of one type equal another (e.g., 1 pack = 20 tablets)
- **Bidirectional**: Can define conversions in both directions
- **Formulation-Specific**: Conversions are tied to specific formulations
- **Inventory Calculations**: Used for automatic unit conversions in inventory management

### **Pricing Strategy**

- **Per Unit**: Price per individual unit (tablet, bottle)
- **Per Pack**: Price per package (pack of tablets)
- **Bulk Pricing**: Different prices for different quantities

## 🔍 Example: Complete Medicine Setup

Here's a complete example of creating a medicine with formulations and unit prices:

### **1. Create Units**

```python
# Create basic units
units = {
    'tablet': create_unit("Tablet", "tab"),
    'pack': create_unit("Pack", "pack"),
    'bottle': create_unit("Bottle", "bottle")
}
```

### **2. Create Medicine**

```python
medicine_id = create_medicine("Paracetamol", "Pain reliever and fever reducer")
```

### **3. Create Formulation**

```python
formulation_id = create_formulation(
    medicine_id=medicine_id,
    strength="500mg",
    form="Tablet",
    manufacturer="ABC Pharmaceuticals",
    price_per_pack="5.99",
    pack_size=20,
    base_unit_id=units['tablet']
)
```

### **4. Create Unit Prices**

```python
# Price per tablet
create_unit_price(formulation_id, units['tablet'], "0.25")

# Price per pack
create_unit_price(formulation_id, units['pack'], "4.50")
```

### **5. Create Unit Conversions (Optional)**

```python
# Define conversion: 1 pack = 20 tablets
create_unit_conversion(
    formulation_id=formulation_id,
    from_unit_id=units['tablet'],
    to_unit_id=units['pack'],
    factor=0.05  # 1 tablet = 0.05 packs
)

# Define reverse conversion: 1 tablet = 0.05 packs
create_unit_conversion(
    formulation_id=formulation_id,
    from_unit_id=units['pack'],
    to_unit_id=units['tablet'],
    factor=20.0  # 1 pack = 20 tablets
)
```

## 🚀 Sample Data Created

The management command creates the following sample data:

### **Units Created:**

- Tablet (tab)
- Pack (pack)
- Bottle (bottle)
- Capsule (cap)
- Syrup (syrup)
- Ampoule (amp)
- Vial (vial)

### **Medicines Created:**

1. **Paracetamol**

   - 500mg Tablet: $0.25 per tablet, $4.50 per pack
   - 1000mg Tablet: $0.50 per tablet, $7.50 per pack

2. **Ibuprofen**

   - 400mg Tablet: $0.30 per tablet, $5.80 per pack

3. **Amoxicillin**
   - 500mg Capsule: $0.75 per capsule, $11.50 per pack
   - 250mg/5ml Syrup: $8.50 per bottle, $0.085 per ml

## 📈 Verification

After creating formulations and unit prices, you can verify them using:

````bash
# Get all products with pricing info
curl -X GET http://localhost:8001/api/v1/inventory/products/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001"

# Get unit prices for a specific formulation
curl -X GET "http://localhost:8001/api/v1/inventory/unit-prices/by_formulation/?formulation=FORMULATION_UUID" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001"

# Get unit conversions for a specific formulation
curl -X GET "http://localhost:8001/api/v1/inventory/conversions/?formulation=FORMULATION_UUID" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "X-Store-Code: MAIN001"

## 🎯 Best Practices

1. **Use Management Commands**: For initial setup and testing
2. **Plan Your Units**: Create all needed units before creating formulations
3. **Consistent Pricing**: Use consistent pricing strategies across formulations
4. **Base Units**: Always set appropriate base units for formulations
5. **Tax Configuration**: Configure tax settings appropriately
6. **Prescription Requirements**: Mark prescription-required medications correctly

## 🔧 Troubleshooting

### **Common Issues:**

1. **"Tenant not found"**: Use correct tenant schema name
2. **"Unit not found"**: Create units before creating formulations
3. **"Formulation not found"**: Create medicine before creating formulations
4. **"Store context required"**: Include X-Store-Code header in requests

### **Verification Commands:**

```bash
# Check available tenants
python manage.py shell -c "from core.models import Tenant; [print(f'{t.name}: {t.schema_name}') for t in Tenant.objects.all()]"

# Check created data
python manage.py shell -c "from inventory.models import Medicine, MedicineFormulation, FormulationUnitPrice; print(f'Medicines: {Medicine.objects.count()}'); print(f'Formulations: {MedicineFormulation.objects.count()}'); print(f'Unit Prices: {FormulationUnitPrice.objects.count()}')"
````

---

This guide provides everything you need to create formulations and unit prices in the pharmacy system. The management command is the recommended approach for getting started quickly!
