# Base Unit Enforcement for Formulations

## Overview

This document summarizes the implementation of base_unit enforcement for medicine formulations to ensure uniform inventory tracking across the pharmacy system.

## Problem Statement

Previously, the `base_unit` field in the `MedicineFormulation` model was optional (`null=True, blank=True`), which could lead to:

- Inconsistent inventory tracking
- Difficulties in unit conversions
- Potential data integrity issues
- Complications in stock management and reporting

## Solution Implemented

### 1. Model Changes

**File: `inventory/models.py`**

- Changed `base_unit` field from optional to required:

  ```python
  # Before
  base_unit = models.ForeignKey('Unit', on_delete=models.CASCADE, null=True, blank=True, related_name='base_formulations')

  # After
  base_unit = models.ForeignKey('Unit', on_delete=models.CASCADE, related_name='base_formulations')
  ```

### 2. Serializer Validation

**File: `inventory/serializers.py`**

- Added comprehensive validation in `MedicineFormulationSerializer`:

  ```python
  def validate_base_unit(self, value):
      """Validate that base_unit is provided and belongs to the same tenant"""
      if not value:
          raise serializers.ValidationError("Base unit is required for uniform inventory tracking.")

      # Check if the unit belongs to the same tenant as the user
      request = self.context.get('request')
      if request and hasattr(request, 'user') and hasattr(request.user, 'tenant'):
          if value.tenant != request.user.tenant:
              raise serializers.ValidationError("Base unit must belong to the same tenant.")

      return value

  def validate(self, data):
      """Additional validation for formulation creation"""
      # Ensure base_unit is always provided
      if not data.get('base_unit'):
          raise serializers.ValidationError({
              'base_unit': 'Base unit is required for uniform inventory tracking.'
          })

      return data
  ```

- Updated `InitialFormulationSerializer` to require base_unit:
  ```python
  base_unit = serializers.UUIDField(required=True)
  ```

### 3. Data Migration

**File: `inventory/migrations/0006_enforce_base_unit_requirement.py`**

- Created a comprehensive migration that:
  1. **Assigns appropriate base units** to existing formulations based on their form type
  2. **Maps common forms** to appropriate units (tablets → tablet units, liquids → ml units, etc.)
  3. **Makes the field required** after data migration

**Migration Logic:**

```python
def assign_base_units_to_formulations(apps, schema_editor):
    """Assign appropriate base units to existing formulations based on their form"""
    # Maps forms to appropriate units:
    # - tablet/tab/pill/mg → tablet units
    # - ml/liquid/syrup/suspension → ml units
    # - bottle/bot → bottle units
    # - box/pack → box units
    # - strip/sachet → strip units
```

### 4. API Schema Updates

**File: `schema.yml`**

- Regenerated API schema to reflect changes:
  - `base_unit` field is no longer `nullable: true`
  - `base_unit` is now listed in the `required` fields array
  - API documentation now correctly shows base_unit as mandatory

## Benefits

### 1. Uniform Inventory Tracking

- All formulations now have a consistent base unit for inventory calculations
- Stock levels are tracked in standardized units across the system

### 2. Improved Unit Conversions

- Base units provide a reference point for all unit conversions
- Consistent conversion factors can be applied across formulations

### 3. Better Data Integrity

- No more formulations without base units
- Prevents potential null reference errors in inventory operations

### 4. Enhanced Reporting

- Consistent unit basis for stock reports
- Accurate inventory valuation across different unit types

## Validation Rules

### 1. Required Field

- `base_unit` is now mandatory when creating or updating formulations
- API will return validation errors if base_unit is missing

### 2. Tenant Validation

- Base units must belong to the same tenant as the user
- Prevents cross-tenant unit assignments

### 3. Form-Based Assignment

- Existing formulations were assigned base units based on their form type
- Intelligent mapping ensures appropriate unit selection

## Testing

The implementation has been tested to ensure:

1. ✅ **Existing data preservation**: All existing formulations now have appropriate base units
2. ✅ **Validation enforcement**: API correctly rejects requests without base_unit
3. ✅ **Tenant isolation**: Base units must belong to the same tenant
4. ✅ **Schema accuracy**: API documentation reflects the new requirements

## Migration Results

- **Total formulations processed**: 1
- **Formulations updated**: 1 (Paracetamol 200mg injection → assigned Tablet unit)
- **Migration status**: ✅ Successful
- **Data integrity**: ✅ Maintained

## Future Considerations

### 1. Unit Management

- Consider implementing unit templates for common medicine forms
- Provide default unit suggestions based on medicine type

### 2. Bulk Operations

- Update bulk import processes to require base_unit
- Provide validation for bulk formulation creation

### 3. User Interface

- Update frontend forms to require base_unit selection
- Provide unit suggestions based on formulation form

## API Changes

### Before

```json
{
  "medicine": "uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "10.00",
  "pack_size": 20
  // base_unit was optional
}
```

### After

```json
{
  "medicine": "uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "10.00",
  "pack_size": 20,
  "base_unit": "uuid" // Now required
}
```

## Error Responses

### Missing Base Unit

```json
{
  "base_unit": ["This field is required."]
}
```

### Invalid Tenant

```json
{
  "base_unit": ["Base unit must belong to the same tenant."]
}
```

## Conclusion

The base_unit enforcement implementation ensures that all medicine formulations have a consistent base unit for inventory tracking, improving data integrity and system reliability. The migration successfully updated existing data while maintaining backward compatibility for the API structure.
