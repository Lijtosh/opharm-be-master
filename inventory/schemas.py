from drf_spectacular.utils import OpenApiExample, OpenApiResponse, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

# Category Responses
CATEGORY_LIST_RESPONSE = OpenApiResponse(
    description="List of categories retrieved successfully",
    examples=[
        OpenApiExample(
            'Category List Example',
            value={
                "count": 5,
                "next": None,
                "previous": None,
                "results": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Pain Relief",
                        "description": "Medications for pain management",
                        "color": "#3B82F6",
                        "is_active": True,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-01-15T10:30:00Z"
                    }
                ]
            },
            response_only=True
        )
    ]
)

CATEGORY_CREATE_RESPONSE = OpenApiResponse(
    description="Category created successfully",
    examples=[
        OpenApiExample(
            'Category Create Example',
            value={
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Antibiotics",
                "description": "Medications for bacterial infections",
                "color": "#EF4444",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            },
            response_only=True
        )
    ]
)

# Responses
MEDICINE_LIST_RESPONSE = OpenApiResponse(
    description="List of medicines retrieved successfully",
    examples=[
        OpenApiExample(
            'Medicine List Example',
            value={
                "count": 10,
                "next": None,
                "previous": None,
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
                                "is_active": True
                            }
                        ],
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
            },
            response_only=True
        )
    ]
)

MEDICINE_CREATE_RESPONSE = OpenApiResponse(
    description="Medicine created successfully",
    examples=[
        OpenApiExample(
            'Medicine Create Example',
            value={
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Ibuprofen",
                "description": "Anti-inflammatory medication",
                "categories": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440001",
                        "name": "Pain Relief",
                        "description": "Medications for pain management",
                        "color": "#3B82F6",
                        "is_active": True
                    }
                ],
                "formulations": []
            },
            response_only=True
        )
    ]
)

FORMULATION_LIST_RESPONSE = OpenApiResponse(
    description="List of formulations retrieved successfully",
    examples=[
        OpenApiExample(
            'Formulation List Example',
            value=[
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "medicine": "550e8400-e29b-41d4-a716-446655440001",
                    "medicine_name": "Paracetamol",
                    "strength": "500mg",
                    "form": "Tablet",
                    "manufacturer": "ABC Pharmaceuticals",
                    "price_per_pack": "5.99",
                    "pack_size": 20,
                    "is_tax_inclusive": True,
                    "tax_rate": "0.08",
                    "is_prescription_required": False
                }
            ],
            response_only=True
        )
    ]
)

BATCH_LIST_RESPONSE = OpenApiResponse(
    description="List of inventory batches retrieved successfully",
    examples=[
        OpenApiExample(
            'Batch List Example',
            value=[
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "formulation": "550e8400-e29b-41d4-a716-446655440001",
                    "formulation_name": "Paracetamol",
                    "formulation_details": "500mg Tablet",
                    "store": "550e8400-e29b-41d4-a716-446655440002",
                    "store_name": "Main Store",
                    "batch_number": "BATCH001",
                    "expiry_date": "2025-12-31",
                    "quantity": 100,
                    "days_to_expiry": 365
                }
            ],
            response_only=True
        )
    ]
)

BATCH_CREATE_RESPONSE = OpenApiResponse(
    description="Inventory batch created successfully",
    examples=[
        OpenApiExample(
            'Batch Create Example',
            value={
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "formulation": "550e8400-e29b-41d4-a716-446655440001",
                "formulation_name": "Paracetamol 500mg Tablet",
                "store": "550e8400-e29b-41d4-a716-446655440002",
                "store_name": "Main Store",
                "batch_number": "BATCH001",
                "expiry_date": "2025-12-31",
                "quantity": 100,
                "days_to_expiry": 365
            },
            response_only=True
        )
    ]
)

TRANSFER_RESPONSE = OpenApiResponse(
    description="Stock transfer completed successfully",
    examples=[
        OpenApiExample(
            'Transfer Success Example',
            value={
                "message": "Stock transfer completed successfully",
                "transfer_id": "550e8400-e29b-41d4-a716-446655440000",
                "from_store": "Main Store",
                "to_store": "Branch Store",
                "items_transferred": 5
            },
            response_only=True
        )
    ]
)

ADJUSTMENT_RESPONSE = OpenApiResponse(
    description="Stock adjustment completed successfully",
    examples=[
        OpenApiExample(
            'Adjustment Success Example',
            value={
                "message": "Stock adjustment completed successfully",
                "adjustment_id": "550e8400-e29b-41d4-a716-446655440000",
                "batch": "BATCH001",
                "quantity_adjusted": 10,
                "new_quantity": 90
            },
            response_only=True
        )
    ]
)

UNIT_LIST_RESPONSE = OpenApiResponse(
    description="List of units retrieved successfully",
    examples=[
        OpenApiExample(
            'Unit List Example',
            value=[
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "Tablet",
                    "abbreviation": "tab",
                    "description": "Single tablet unit"
                }
            ],
            response_only=True
        )
    ]
)

CONVERSION_LIST_RESPONSE = OpenApiResponse(
    description="List of unit conversions retrieved successfully",
    examples=[
        OpenApiExample(
            'Conversion List Example',
            value=[
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "from_unit": "550e8400-e29b-41d4-a716-446655440001",
                    "to_unit": "550e8400-e29b-41d4-a716-446655440002",
                    "conversion_factor": 10.0,
                    "description": "1 bottle = 10 tablets"
                }
            ],
            response_only=True
        )
    ]
)

TRANSACTION_LIST_RESPONSE = OpenApiResponse(
    description="List of inventory transactions retrieved successfully",
    examples=[
        OpenApiExample(
            'Transaction List Example',
            value=[
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "transaction_type": "SALE",
                    "formulation": "550e8400-e29b-41d4-a716-446655440001",
                    "batch": "550e8400-e29b-41d4-a716-446655440002",
                    "quantity": -5,
                    "store": "550e8400-e29b-41d4-a716-446655440003",
                    "created_at": "2024-01-15T10:30:00Z"
                }
            ],
            response_only=True
        )
    ]
)

BULK_IMPORT_RESPONSE = OpenApiResponse(
    description="Bulk import completed successfully",
    examples=[
        OpenApiExample(
            'Bulk Import Success Example',
            value={
                "message": "Bulk import completed successfully",
                "items_imported": 50,
                "items_skipped": 2,
                "errors": []
            },
            response_only=True
        )
    ]
)

VALIDATION_RESPONSE = OpenApiResponse(
    description="Data validation completed",
    examples=[
        OpenApiExample(
            'Validation Success Example',
            value={
                "valid": True,
                "errors": [],
                "warnings": ["Some items have missing expiry dates"]
            },
            response_only=True
        )
    ]
)

TEMPLATE_RESPONSE = OpenApiResponse(
    description="Template generated successfully",
    examples=[
        OpenApiExample(
            'Template Example',
            value={
                "template_url": "https://api.example.com/templates/inventory_import.xlsx",
                "template_format": "Excel",
                "columns": ["Medicine Name", "Strength", "Form", "Quantity", "Expiry Date"]
            },
            response_only=True
        )
    ]
)

SUMMARY_RESPONSE = OpenApiResponse(
    description="Inventory summary retrieved successfully",
    examples=[
        OpenApiExample(
            'Summary Example',
            value={
                "total_medicines": 150,
                "total_formulations": 300,
                "total_batches": 500,
                "low_stock_items": 5,
                "expiring_soon": 10
            },
            response_only=True
        )
    ]
)

# Parameters
CATEGORY_SEARCH_PARAMETER = OpenApiParameter(
    name='search',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Search categories by name",
    required=False
)

CATEGORY_ACTIVE_PARAMETER = OpenApiParameter(
    name='is_active',
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    description="Filter categories by active status",
    required=False
)

MEDICINE_SEARCH_PARAMETER = OpenApiParameter(
    name='search',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Search medicines by name",
    required=False
)

MEDICINE_CATEGORY_PARAMETER = OpenApiParameter(
    name='category',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter medicines by category ID",
    required=False
)

FORMULATION_MEDICINE_PARAMETER = OpenApiParameter(
    name='medicine',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter formulations by medicine ID",
    required=False
)

BATCH_STORE_PARAMETER = OpenApiParameter(
    name='store',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter batches by store ID",
    required=False
)

BATCH_FORMULATION_PARAMETER = OpenApiParameter(
    name='formulation',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter batches by formulation ID",
    required=False
)

CONVERSION_FROM_UNIT_PARAMETER = OpenApiParameter(
    name='from_unit',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter conversions by from unit ID",
    required=False
)

CONVERSION_TO_UNIT_PARAMETER = OpenApiParameter(
    name='to_unit',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter conversions by to unit ID",
    required=False
)

TRANSACTION_STORE_PARAMETER = OpenApiParameter(
    name='store',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter transactions by store ID",
    required=False
)

TRANSACTION_TYPE_PARAMETER = OpenApiParameter(
    name='transaction_type',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Filter transactions by type",
    required=False
)
