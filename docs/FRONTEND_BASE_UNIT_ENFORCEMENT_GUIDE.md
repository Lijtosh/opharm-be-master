# Frontend API Implementation Guide: Base Unit Enforcement

## Overview

This guide provides the frontend implementation details for the Base Unit Enforcement feature, which ensures all medicine formulations have a required base unit for uniform inventory tracking.

## API Endpoints

### 1. Get Available Units for Base Unit Selection

**Endpoint:** `GET /api/units/`

**Purpose:** Retrieve available units that can be assigned as base units for formulations.

**Headers:**

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response:**

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "uuid-1",
      "name": "Tablet",
      "abbreviation": "tab",
      "tenant": "tenant-uuid",
      "is_base_unit": true
    },
    {
      "id": "uuid-2",
      "name": "Milliliter",
      "abbreviation": "ml",
      "tenant": "tenant-uuid",
      "is_base_unit": true
    },
    {
      "id": "uuid-3",
      "name": "Bottle",
      "abbreviation": "bot",
      "tenant": "tenant-uuid",
      "is_base_unit": true
    }
  ]
}
```

**Error Responses:**

- `401 Unauthorized`: Invalid or missing authentication token
- `403 Forbidden`: User doesn't have permission to access units

### 2. Create Medicine Formulation (Updated)

**Endpoint:** `POST /api/formulations/`

**Purpose:** Create a new medicine formulation with required base unit.

**Headers:**

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**

```json
{
  "medicine": "medicine-uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "10.00",
  "pack_size": 20,
  "base_unit": "unit-uuid"
}
```

**Required Fields:**

- `medicine`: UUID of the medicine
- `strength`: Medicine strength (e.g., "500mg", "10ml")
- `form`: Medicine form (e.g., "tablet", "liquid", "injection")
- `manufacturer`: Manufacturer name
- `price_per_pack`: Price per pack as string
- `pack_size`: Number of units per pack
- `base_unit`: **REQUIRED** - UUID of the base unit

**Success Response (201 Created):**

```json
{
  "id": "formulation-uuid",
  "medicine": "medicine-uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "10.00",
  "pack_size": 20,
  "base_unit": {
    "id": "unit-uuid",
    "name": "Tablet",
    "abbreviation": "tab"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**

**Missing Base Unit (400 Bad Request):**

```json
{
  "base_unit": ["This field is required."]
}
```

**Invalid Base Unit Tenant (400 Bad Request):**

```json
{
  "base_unit": ["Base unit must belong to the same tenant."]
}
```

**Invalid Medicine (400 Bad Request):**

```json
{
  "medicine": ["This field is required."]
}
```

### 3. Update Medicine Formulation

**Endpoint:** `PUT /api/formulations/{formulation_id}/`

**Purpose:** Update an existing medicine formulation, including base unit changes.

**Headers:**

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**

```json
{
  "medicine": "medicine-uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "12.00",
  "pack_size": 20,
  "base_unit": "new-unit-uuid"
}
```

**Success Response (200 OK):**

```json
{
  "id": "formulation-uuid",
  "medicine": "medicine-uuid",
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "12.00",
  "pack_size": 20,
  "base_unit": {
    "id": "new-unit-uuid",
    "name": "Tablet",
    "abbreviation": "tab"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T11:45:00Z"
}
```

### 4. Get Medicine Formulation Details

**Endpoint:** `GET /api/formulations/{formulation_id}/`

**Purpose:** Retrieve detailed information about a specific formulation including its base unit.

**Headers:**

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Success Response (200 OK):**

```json
{
  "id": "formulation-uuid",
  "medicine": {
    "id": "medicine-uuid",
    "name": "Paracetamol",
    "generic_name": "Acetaminophen"
  },
  "strength": "500mg",
  "form": "tablet",
  "manufacturer": "Pharma Co",
  "price_per_pack": "10.00",
  "pack_size": 20,
  "base_unit": {
    "id": "unit-uuid",
    "name": "Tablet",
    "abbreviation": "tab",
    "tenant": "tenant-uuid"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

### 5. List Medicine Formulations

**Endpoint:** `GET /api/formulations/`

**Purpose:** Retrieve a list of all formulations with their base units.

**Headers:**

```
Authorization: Bearer <token>
Content-Type: application/json
```

**Query Parameters:**

- `page`: Page number for pagination
- `page_size`: Number of items per page
- `medicine`: Filter by medicine UUID
- `form`: Filter by form type
- `manufacturer`: Filter by manufacturer

**Success Response (200 OK):**

```json
{
  "count": 25,
  "next": "http://api.example.com/api/formulations/?page=2",
  "previous": null,
  "results": [
    {
      "id": "formulation-uuid-1",
      "medicine": {
        "id": "medicine-uuid-1",
        "name": "Paracetamol",
        "generic_name": "Acetaminophen"
      },
      "strength": "500mg",
      "form": "tablet",
      "manufacturer": "Pharma Co",
      "price_per_pack": "10.00",
      "pack_size": 20,
      "base_unit": {
        "id": "unit-uuid-1",
        "name": "Tablet",
        "abbreviation": "tab"
      }
    },
    {
      "id": "formulation-uuid-2",
      "medicine": {
        "id": "medicine-uuid-2",
        "name": "Amoxicillin",
        "generic_name": "Amoxicillin"
      },
      "strength": "250mg/5ml",
      "form": "suspension",
      "manufacturer": "Antibiotic Co",
      "price_per_pack": "15.00",
      "pack_size": 100,
      "base_unit": {
        "id": "unit-uuid-2",
        "name": "Milliliter",
        "abbreviation": "ml"
      }
    }
  ]
}
```

## Implementation Process Flow

### 1. Formulation Creation Flow

1. **Load Available Units**

   - Call `GET /api/units/` to get available base units
   - Filter units by tenant (handled automatically by backend)
   - Display units in dropdown/select component

2. **Form Validation**

   - Ensure `base_unit` field is required
   - Validate that selected unit belongs to user's tenant
   - Show appropriate error messages for missing base unit

3. **Submit Formulation**
   - Include `base_unit` in POST request to `/api/formulations/`
   - Handle validation errors for missing or invalid base unit
   - Display success message on successful creation

### 2. Formulation Update Flow

1. **Load Existing Data**

   - Call `GET /api/formulations/{id}/` to get current formulation
   - Pre-populate form with existing data including base unit

2. **Update Validation**

   - Allow changing base unit to any valid unit in tenant
   - Validate new base unit selection
   - Show confirmation if base unit is being changed

3. **Submit Updates**
   - Include updated `base_unit` in PUT request
   - Handle validation errors
   - Display success message

### 3. Formulation Listing Flow

1. **Load Formulations**

   - Call `GET /api/formulations/` with pagination
   - Display formulations in table/list format
   - Show base unit information for each formulation

2. **Filter and Search**
   - Implement filters for medicine, form, manufacturer
   - Use query parameters in API calls
   - Update results based on filter changes

## Data Validation Rules

### Frontend Validation

1. **Required Fields**

   - `base_unit` must be selected before form submission
   - Show visual indicators for required fields
   - Disable submit button until all required fields are filled

2. **Unit Selection**

   - Only show units that belong to user's tenant
   - Validate unit selection on form change
   - Show error message for invalid unit selection

3. **Form Type Suggestions**
   - Suggest appropriate base units based on form type:
     - `tablet`, `tab`, `pill`, `mg` → suggest tablet units
     - `ml`, `liquid`, `syrup`, `suspension` → suggest ml units
     - `bottle`, `bot` → suggest bottle units
     - `box`, `pack` → suggest box units
     - `strip`, `sachet` → suggest strip units

### Error Handling

1. **API Error Responses**

   - Handle 400 Bad Request for validation errors
   - Display specific error messages for each field
   - Show 401/403 errors for authentication/authorization issues

2. **Network Errors**
   - Handle network timeouts and connection errors
   - Show retry options for failed requests
   - Implement offline handling where possible

## User Experience Considerations

### 1. Form Design

- **Base Unit Selection**: Use dropdown/select component with search functionality
- **Required Field Indicators**: Clearly mark base_unit as required with asterisk (\*)
- **Smart Suggestions**: Auto-suggest base units based on form type
- **Validation Feedback**: Show real-time validation messages

### 2. Data Display

- **Formulation List**: Show base unit information in formulation tables
- **Detail Views**: Display base unit prominently in formulation details
- **Search/Filter**: Allow filtering by base unit type

### 3. User Guidance

- **Help Text**: Provide context about why base unit is required
- **Tooltips**: Explain the relationship between form type and base unit
- **Examples**: Show common form-to-unit mappings

## Integration Points

### 1. Inventory Management

- Base unit information affects stock calculations
- Ensure inventory displays use base unit for consistency
- Update stock reports to use base unit as reference

### 2. Sales and Purchases

- Sales and purchase forms should reference base unit
- Price calculations should consider base unit conversions
- Reports should use base unit for standardization

### 3. Reporting

- All inventory reports should use base unit as standard
- Stock level displays should show base unit quantities
- Value calculations should be based on base unit pricing

## Testing Scenarios

### 1. Formulation Creation

- Test creation with valid base unit
- Test creation without base unit (should fail)
- Test creation with invalid base unit (wrong tenant)
- Test creation with different form types

### 2. Formulation Updates

- Test updating base unit to valid unit
- Test updating base unit to invalid unit
- Test updating other fields while keeping base unit
- Test updating base unit to same unit

### 3. Data Display

- Test listing formulations with base units
- Test filtering by different criteria
- Test pagination with base unit data
- Test detail view with base unit information

## Migration Considerations

### 1. Existing Data

- All existing formulations now have base units assigned
- Frontend should handle formulations with base units gracefully
- No special migration handling required in frontend

### 2. Backward Compatibility

- API structure remains the same
- Only validation rules have changed
- Existing frontend code should work with minor updates

## Security Considerations

### 1. Tenant Isolation

- Base units are automatically filtered by tenant
- Users can only select units from their own tenant
- API enforces tenant validation on backend

### 2. Data Validation

- All validation happens on backend
- Frontend validation is for user experience only
- Never trust frontend validation for security

## Performance Considerations

### 1. API Optimization

- Use pagination for large formulation lists
- Implement caching for unit lists
- Use efficient filtering and search

### 2. User Experience

- Show loading states during API calls
- Implement optimistic updates where appropriate
- Use debouncing for search inputs

## Conclusion

The Base Unit Enforcement feature requires frontend updates to ensure the `base_unit` field is properly handled in all formulation-related operations. The key changes are:

1. **Required Field**: Base unit is now mandatory for all formulations
2. **Validation**: Frontend must validate base unit selection
3. **User Experience**: Provide clear guidance and smart suggestions
4. **Error Handling**: Handle validation errors gracefully
5. **Data Display**: Show base unit information in all relevant views

The implementation maintains backward compatibility while ensuring data integrity and improved user experience through better validation and guidance.
