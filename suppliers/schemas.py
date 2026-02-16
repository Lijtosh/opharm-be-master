from drf_spectacular.utils import OpenApiExample, OpenApiParameter, OpenApiTypes, extend_schema

# Supplier Schemas
SUPPLIER_LIST_RESPONSE = OpenApiExample(
    'Supplier List Example',
    value={
        "count": 8,
        "next": None,
        "previous": None,
        "results": [
            {
                "id": "uuid-string",
                "tenant": "uuid-string",
                "name": "ABC Pharmaceuticals",
                "contact": "John Smith",
                "phone": "+1234567890",
                "email": "john@abcpharma.com"
            }
        ]
    },
    response_only=True
)

SUPPLIER_CREATE_RESPONSE = OpenApiExample(
    'Supplier Create Example',
    value={
        "id": "uuid-string",
        "tenant": "uuid-string",
        "name": "New Supplier",
        "contact": "Jane Doe",
        "phone": "+1234567890",
        "email": "jane@newsupplier.com"
    },
    response_only=True
)

SUPPLIER_PURCHASE_HISTORY_RESPONSE = OpenApiExample(
    'Supplier Purchase History Example',
    value={
        "supplier": {
            "id": "uuid-string",
            "name": "ABC Pharmaceuticals",
            "contact": "John Smith",
            "phone": "+1234567890",
            "email": "john@abcpharma.com"
        },
        "purchase_history": {
            "total_orders": 25,
            "total_spent": "125000.00",
            "last_order_date": "2024-01-10",
            "average_order_value": "5000.00"
        },
        "recent_orders": [
            {
                "id": "uuid-string",
                "order_number": "PO-2024-001",
                "status": "Received",
                "total_amount": "5000.00",
                "created_at": "2024-01-10T10:30:00Z"
            }
        ]
    },
    response_only=True
)

# Purchase Order Schemas
PURCHASE_ORDER_LIST_RESPONSE = OpenApiExample(
    'Purchase Order List Example',
    value={
        "count": 12,
        "next": "http://localhost:8000/api/v1/purchase-orders/?page=2",
        "previous": None,
        "results": [
            {
                "id": "uuid-string",
                "store": "uuid-string",
                "store_name": "Main Store",
                "supplier": "uuid-string",
                "supplier_name": "ABC Pharmaceuticals",
                "status": "Ordered",
                "total_amount": "5000.00",
                "item_count": 5,
                "created_at": "2024-01-15T10:30:00Z"
            }
        ]
    },
    response_only=True
)

PURCHASE_ORDER_CREATE_REQUEST = {
    'store_id': OpenApiTypes.UUID,
    'supplier_id': OpenApiTypes.UUID,
    'items': [{
        'formulation_id': OpenApiTypes.UUID,
        'quantity': int,
        'unit_cost': float,
        'expected_delivery': OpenApiTypes.DATE
    }]
}

PURCHASE_ORDER_CREATE_RESPONSE = OpenApiExample(
    'Purchase Order Create Example',
    value={
        "id": "uuid-string",
        "store": "uuid-string",
        "supplier": "uuid-string",
        "status": "Draft",
        "total_amount": "250.00",
        "created_at": "2024-01-15T10:30:00Z",
        "items": [
            {
                "id": "uuid-string",
                "formulation": "uuid-string",
                "formulation_name": "Paracetamol 500mg",
                "quantity": 100,
                "unit_cost": "2.50",
                "total_cost": "250.00",
                "expected_delivery": "2024-02-15",
                "is_received": False
            }
        ]
    },
    response_only=True
)

PURCHASE_ORDER_STATUS_UPDATE_REQUEST = {
    'status': str  # enum handled by serializer/field choices
}

PURCHASE_ORDER_STATUS_UPDATE_RESPONSE = OpenApiExample(
    'Purchase Order Status Update Example',
    value={
        "id": "uuid-string",
        "status": "Ordered",
        "updated_at": "2024-01-15T11:30:00Z",
        "message": "Purchase order status updated to Ordered"
    },
    response_only=True
)

PURCHASE_ORDER_RECEIVE_ITEMS_REQUEST = {
    'received_items': [{
        'item_id': OpenApiTypes.UUID,
        'received_quantity': int,
        'batch_number': str,
        'expiry_date': OpenApiTypes.DATE
    }]
}

PURCHASE_ORDER_RECEIVE_ITEMS_RESPONSE = OpenApiExample(
    'Receive Items Example',
    value={
        "message": "Items received successfully",
        "received_items": [
            {
                "item_id": "uuid-string",
                "formulation_name": "Paracetamol 500mg",
                "ordered_quantity": 100,
                "received_quantity": 95,
                "batch_number": "BATCH001",
                "expiry_date": "2025-12-31"
            }
        ],
        "inventory_updated": True
    },
    response_only=True
)

# Purchase Order Item List Example
PURCHASE_ORDER_ITEM_LIST_RESPONSE = OpenApiExample(
    'Purchase Order Item List Example',
    value=[
        {
            "id": "uuid-string",
            "purchase_order": "uuid-string",
            "formulation": "uuid-string",
            "formulation_name": "Paracetamol 500mg",
            "quantity": 100,
            "unit_cost": "2.50",
            "total_cost": "250.00",
            "expected_delivery": "2024-02-15",
            "is_received": False
        }
    ],
    response_only=True
)

# Common Parameters
SUPPLIER_SEARCH_PARAMETER = OpenApiParameter(
    name='search',
    location=OpenApiParameter.QUERY,
    description="Search suppliers by name or contact",
    required=False,
    type=OpenApiTypes.STR
)

PURCHASE_ORDER_STATUS_PARAMETER = OpenApiParameter(
    name='status',
    location=OpenApiParameter.QUERY,
    description="Filter by order status",
    required=False,
    type=OpenApiTypes.STR
)

PURCHASE_ORDER_SUPPLIER_PARAMETER = OpenApiParameter(
    name='supplier',
    location=OpenApiParameter.QUERY,
    description="Filter by supplier ID",
    required=False,
    type=OpenApiTypes.UUID
)

PURCHASE_ORDER_STORE_PARAMETER = OpenApiParameter(
    name='store',
    location=OpenApiParameter.QUERY,
    description="Filter by store ID",
    required=False,
    type=OpenApiTypes.UUID
)

PURCHASE_ORDER_DATE_FROM_PARAMETER = OpenApiParameter(
    name='date_from',
    location=OpenApiParameter.QUERY,
    description="Filter orders from date (YYYY-MM-DD)",
    required=False,
    type=OpenApiTypes.DATE
)

PURCHASE_ORDER_DATE_TO_PARAMETER = OpenApiParameter(
    name='date_to',
    location=OpenApiParameter.QUERY,
    description="Filter orders to date (YYYY-MM-DD)",
    required=False,
    type=OpenApiTypes.DATE
)

PURCHASE_ORDER_ITEM_PURCHASE_ORDER_PARAMETER = OpenApiParameter(
    name='purchase_order',
    location=OpenApiParameter.QUERY,
    description="Filter by purchase order ID",
    required=False,
    type=OpenApiTypes.UUID
)

PURCHASE_ORDER_ITEM_IS_RECEIVED_PARAMETER = OpenApiParameter(
    name='is_received',
    location=OpenApiParameter.QUERY,
    description="Filter by received status",
    required=False,
    type=OpenApiTypes.BOOL
)
