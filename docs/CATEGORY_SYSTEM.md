# Category System for Medicines

## Overview

The Category system allows medicines to be organized into multiple categories, providing better organization and filtering capabilities for the pharmacy inventory management system. Each medicine can belong to multiple categories, and categories can be null (allowing medicines without categories).

## Features

- **Multiple Categories per Medicine**: A medicine can belong to multiple categories
- **Null Support**: Medicines can exist without any categories
- **Color Coding**: Each category has a color for UI display
- **Active/Inactive Status**: Categories can be marked as active or inactive
- **Tenant Isolation**: Categories are isolated per tenant
- **Search and Filter**: Full search and filtering capabilities

## Database Schema

### Category Model

```python
class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default="#3B82F6")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['tenant', 'name']
        ordering = ['name']
```

### Medicine Model Update

```python
class Medicine(models.Model):
    # ... existing fields ...
    categories = models.ManyToManyField(Category, blank=True, related_name='medicines')
```

## API Endpoints

### Categories

#### List Categories

```
GET /api/inventory/categories/
```

**Query Parameters:**

- `search`: Search categories by name
- `is_active`: Filter by active status (true/false)

**Response:**

```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Pain Relief",
      "description": "Medications for pain management",
      "color": "#3B82F6",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create Category

```
POST /api/inventory/categories/
```

**Request Body:**

```json
{
  "name": "Antibiotics",
  "description": "Medications for bacterial infections",
  "color": "#EF4444",
  "is_active": true
}
```

#### Get Category

```
GET /api/inventory/categories/{id}/
```

#### Update Category

```
PUT /api/inventory/categories/{id}/
PATCH /api/inventory/categories/{id}/
```

#### Delete Category

```
DELETE /api/inventory/categories/{id}/
```

### Medicines with Categories

#### List Medicines

```
GET /api/inventory/medicines/
```

**Query Parameters:**

- `search`: Search medicines by name
- `category`: Filter by category ID

**Response:**

```json
{
  "count": 10,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Paracetamol",
      "description": "Pain reliever and fever reducer",
      "categories": [
        {
          "id": "550e8400-e29b-41d4-a716-446655440001",
          "name": "Pain Relief",
          "description": "Medications for pain management",
          "color": "#3B82F6",
          "is_active": true
        }
      ]
    }
  ]
}
```

#### Create Medicine with Categories

```
POST /api/inventory/medicines/
```

**Request Body:**

```json
{
  "name": "Amoxicillin",
  "description": "Broad-spectrum antibiotic",
  "category_ids": ["550e8400-e29b-41d4-a716-446655440001"]
}
```

#### Update Medicine Categories

```
PUT /api/inventory/medicines/{id}/
PATCH /api/inventory/medicines/{id}/
```

**Request Body:**

```json
{
  "name": "Amoxicillin",
  "category_ids": [
    "550e8400-e29b-41d4-a716-446655440001",
    "550e8400-e29b-41d4-a716-446655440002"
  ]
}
```

## POS Integration

The POS system now includes category information in formulation responses:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "medicine_name": "Paracetamol",
  "medicine_categories": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "Pain Relief",
      "color": "#3B82F6"
    }
  ],
  "strength": "500mg",
  "form": "Tablet"
}
```

## Bulk Import Support

The bulk import system supports categories:

```json
{
  "medicines": [
    {
      "name": "Paracetamol",
      "description": "Pain reliever",
      "category_ids": ["550e8400-e29b-41d4-a716-446655440001"],
      "formulations": [
        {
          "strength": "500mg",
          "form": "Tablet",
          "manufacturer": "ABC Pharma",
          "price_per_pack": "5.99",
          "pack_size": 20
        }
      ]
    }
  ]
}
```

## Admin Interface

The Django admin interface includes:

- **Category Management**: Full CRUD operations for categories
- **Medicine Categories**: Many-to-many relationship management
- **Filtering**: Filter medicines by categories
- **Search**: Search categories by name and description

## Usage Examples

### Creating Categories

```python
# Create a category
category = Category.objects.create(
    tenant=request.user.tenant,
    name="Pain Relief",
    description="Medications for pain management",
    color="#3B82F6"
)
```

### Assigning Categories to Medicines

```python
# Assign categories to a medicine
medicine = Medicine.objects.get(id=medicine_id)
categories = Category.objects.filter(id__in=category_ids)
medicine.categories.set(categories)
```

### Filtering Medicines by Category

```python
# Get all medicines in a specific category
medicines = Medicine.objects.filter(categories__id=category_id)

# Get medicines in multiple categories
medicines = Medicine.objects.filter(categories__id__in=category_ids)
```

### Getting Categories for a Medicine

```python
# Get all categories for a medicine
categories = medicine.categories.all()

# Get active categories only
active_categories = medicine.categories.filter(is_active=True)
```

## Migration

The system includes a migration that:

1. Creates the Category model
2. Adds the categories field to the Medicine model
3. Maintains data integrity during the migration

To apply the migration:

```bash
python manage.py migrate inventory
```

## Testing

A test script is provided (`test_category_api.py`) that demonstrates:

- Category CRUD operations
- Medicine creation with categories
- Category filtering
- Search functionality

Run the test script:

```bash
python test_category_api.py
```

## Best Practices

1. **Category Naming**: Use clear, descriptive names for categories
2. **Color Selection**: Choose colors that are accessible and distinguishable
3. **Null Categories**: Allow medicines to exist without categories when appropriate
4. **Active Status**: Use the is_active field to hide deprecated categories
5. **Tenant Isolation**: Always filter by tenant to maintain data isolation

## Future Enhancements

Potential future enhancements include:

- Category hierarchies (parent-child relationships)
- Category-based pricing rules
- Category-specific inventory alerts
- Category analytics and reporting
- Category-based user permissions
