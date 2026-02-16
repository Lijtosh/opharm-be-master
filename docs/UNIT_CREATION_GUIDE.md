# Unit and Medicine Creation Guide

This guide explains how to create units and medicines in your pharmacy system with automatic tenant assignment.

## Overview

Both units and medicines are fundamental building blocks in the pharmacy system. The system automatically assigns the tenant when creating these entities, so you only need to provide the basic information.

## Automatic Tenant Assignment

The system automatically handles tenant assignment for both units and medicines:

1. **ViewSet Level**: Both `UnitViewSet` and `MedicineViewSet` have `perform_create` methods that automatically set the tenant
2. **Query Filtering**: Both have `get_queryset` methods that filter by tenant
3. **Serializer**: Both serializers exclude the tenant field from API requests

## Unit Creation

### Unit Model Structure

```python
class Unit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)  # Auto-assigned
    name = models.CharField(max_length=100)  # e.g., "Tablet", "Bottle"
    symbol = models.CharField(max_length=10)  # e.g., "tab", "bot"
```

### API Endpoints for Units

#### Create Unit

- **POST** `/api/inventory/units/`
- **Authentication**: Required (Bearer token)
- **Request Body**: JSON with `name` and `symbol`

#### List Units

- **GET** `/api/inventory/units/`
- **Authentication**: Required (Bearer token)
- **Response**: List of units for current tenant

### Creating Units

```bash
curl -X POST http://localhost:8001/api/inventory/units/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Tablet",
    "symbol": "tab"
  }'
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Tablet",
  "symbol": "tab"
}
```

## Medicine Creation

### Medicine Model Structure

```python
class Medicine(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)  # Auto-assigned
    name = models.CharField(max_length=255)  # e.g., "Paracetamol"
    description = models.TextField(blank=True)  # e.g., "Pain reliever"
```

### API Endpoints for Medicines

#### Create Medicine

- **POST** `/api/inventory/medicines/`
- **Authentication**: Required (Bearer token)
- **Request Body**: JSON with `name` and `description`

#### List Medicines

- **GET** `/api/inventory/medicines/`
- **Authentication**: Required (Bearer token)
- **Response**: List of medicines for current tenant

### Creating Medicines

```bash
curl -X POST http://localhost:8001/api/inventory/medicines/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Paracetamol",
    "description": "Pain reliever and fever reducer"
  }'
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Paracetamol",
  "description": "Pain reliever and fever reducer"
}
```

## Common Pharmacy Units

Here are some common units you might want to create:

| Name       | Symbol | Description        |
| ---------- | ------ | ------------------ |
| Tablet     | tab    | Individual tablet  |
| Bottle     | bot    | Medicine bottle    |
| Pack       | pack   | Medicine pack      |
| Milliliter | ml     | Liquid measurement |
| Gram       | g      | Weight measurement |
| Capsule    | cap    | Individual capsule |
| Ampoule    | amp    | Medicine ampoule   |
| Vial       | vial   | Medicine vial      |
| Syringe    | syr    | Medicine syringe   |
| Drop       | drop   | Liquid drops       |

## Common Medicines

Here are some common medicines you might want to create:

| Name        | Description                     |
| ----------- | ------------------------------- |
| Paracetamol | Pain reliever and fever reducer |
| Ibuprofen   | Anti-inflammatory medication    |
| Amoxicillin | Antibiotic medication           |
| Omeprazole  | Proton pump inhibitor           |
| Metformin   | Diabetes medication             |
| Aspirin     | Blood thinner and pain reliever |
| Cetirizine  | Antihistamine for allergies     |
| Ranitidine  | Acid reflux medication          |

## Bulk Creation Examples

### Bulk Unit Creation

```python
units_data = [
    {"name": "Tablet", "symbol": "tab"},
    {"name": "Bottle", "symbol": "bot"},
    {"name": "Pack", "symbol": "pack"},
    {"name": "Milliliter", "symbol": "ml"},
    {"name": "Gram", "symbol": "g"},
    {"name": "Capsule", "symbol": "cap"},
    {"name": "Ampoule", "symbol": "amp"},
    {"name": "Vial", "symbol": "vial"}
]

for unit_data in units_data:
    response = requests.post(
        f"{API_BASE}/inventory/units/",
        headers={"Authorization": f"Bearer {token}"},
        json=unit_data
    )
```

### Bulk Medicine Creation

```python
medicines_data = [
    {"name": "Paracetamol", "description": "Pain reliever and fever reducer"},
    {"name": "Ibuprofen", "description": "Anti-inflammatory medication"},
    {"name": "Amoxicillin", "description": "Antibiotic medication"},
    {"name": "Omeprazole", "description": "Proton pump inhibitor for acid reflux"}
]

for medicine_data in medicines_data:
    response = requests.post(
        f"{API_BASE}/inventory/medicines/",
        headers={"Authorization": f"Bearer {token}"},
        json=medicine_data
    )
```

## Using Units and Medicines in the System

Once created, units and medicines are used in several places:

### 1. Medicine Formulations

Units can be set as the base unit for formulations:

```python
formulation = MedicineFormulation.objects.create(
    medicine=medicine,
    strength="500mg",
    form="Tablet",
    base_unit=unit,  # Reference to Unit
    # ... other fields
)
```

### 2. Unit Conversions

Units can be converted between each other:

```python
conversion = UnitConversion.objects.create(
    formulation=formulation,
    from_unit=bottle_unit,
    to_unit=tablet_unit,
    factor=10.0  # 1 bottle = 10 tablets
)
```

### 3. Unit-Specific Pricing

Different prices can be set for different units:

```python
unit_price = FormulationUnitPrice.objects.create(
    formulation=formulation,
    unit=tablet_unit,
    sell_price=0.25
)
```

## Testing Creation

### Using the Test Scripts

1. Update the `test_unit_creation.py` script with your authentication token
2. Update the `test_medicine_creation.py` script with your authentication token
3. Run the scripts:
   ```bash
   python test_unit_creation.py
   python test_medicine_creation.py
   ```

### Using Django Shell

```python
from inventory.models import Unit, Medicine
from core.models import Tenant

# Get the current tenant
tenant = Tenant.objects.get(id=your_tenant_id)

# Create a unit
unit = Unit.objects.create(
    tenant=tenant,
    name="Tablet",
    symbol="tab"
)

# Create a medicine
medicine = Medicine.objects.create(
    tenant=tenant,
    name="Paracetamol",
    description="Pain reliever and fever reducer"
)

# List all units and medicines for the tenant
units = Unit.objects.filter(tenant=tenant)
medicines = Medicine.objects.filter(tenant=tenant)
```

## Best Practices

1. **Consistent Naming**: Use consistent naming conventions for units and medicines
2. **Symbol Uniqueness**: Ensure unit symbols are unique within your tenant
3. **Descriptive Names**: Use clear, descriptive names for both units and medicines
4. **Standard Symbols**: Use standard abbreviations (e.g., "tab" for tablet, "ml" for milliliter)

## Error Handling

Common errors and solutions:

1. **Authentication Error**: Ensure you have a valid authentication token
2. **Duplicate Symbol**: Check if the unit symbol already exists in your tenant
3. **Invalid Data**: Ensure name and symbol are within length limits
4. **Missing Tenant**: Ensure the user has a valid tenant assigned

## API Documentation

The units and medicines APIs are documented with Swagger/OpenAPI at:

- **Swagger UI**: `http://localhost:8001/api/docs/`
- **ReDoc**: `http://localhost:8001/api/redoc/`

Look for the "Units" and "Medicines" sections in the documentation for detailed API specifications.
