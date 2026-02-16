from drf_spectacular.utils import OpenApiResponse, OpenApiExample, OpenApiParameter

# Sales Schemas
SALE_LIST_RESPONSE = OpenApiResponse(
    description="List of sales retrieved successfully",
    examples=[
        OpenApiExample(
            'Example',
            value={
                "count": 15,
                "next": "http://localhost:8000/api/v1/sales/?page=2",
                "previous": None,
                "results": [
                    {
                        "id": "uuid-string",
                        "store": "uuid-string",
                        "store_name": "Main Store",
                        "user": "uuid-string",
                        "user_name": "John Doe",
                        "total_amount": "25.50",
                        "payment_method": "CASH",
                        "payment_method_name": "Cash",
                        "amount_tendered": "30.00",
                        "change": "4.50",
                        "created_at": "2024-01-15T10:30:00Z",
                        "items": [
                            {
                                "id": "uuid-string",
                                "formulation": "uuid-string",
                                "formulation_name": "Paracetamol 500mg",
                                "unit": "uuid-string",
                                "unit_name": "Tablet",
                                "quantity": 10,
                                "unit_price": "2.55",
                                "total_price": "25.50"
                            }
                        ]
                    }
                ]
            },
        )
    ]
)

SALE_CREATE_RESPONSE = OpenApiResponse(
    description="Sale created successfully",
    examples=[
        OpenApiExample(
            'Example',
            value={
                "id": "uuid-string",
                "store": "uuid-string",
                "user": "uuid-string",
                "total_amount": "25.50",
                "payment_method": "CASH",
                "amount_tendered": "30.00",
                "change": "4.50",
                "created_at": "2024-01-15T10:30:00Z",
                "items": [
                    {
                        "id": "uuid-string",
                        "formulation": "uuid-string",
                        "formulation_name": "Paracetamol 500mg",
                        "unit": "uuid-string",
                        "unit_name": "Tablet",
                        "quantity": 5,
                        "unit_price": "5.10",
                        "total_price": "25.50"
                    }
                ]
            },
        )
    ]
)

SALES_SUMMARY_RESPONSE = OpenApiResponse(
    description="Store sales summary retrieved successfully",
    examples=[
        OpenApiExample(
            'Example',
            value={
                "store_id": "uuid-string",
                "store_name": "Main Store",
                "period": {
                    "date_from": "2024-01-01",
                    "date_to": "2024-01-15"
                },
                "summary": {
                    "total_sales": 150,
                    "total_amount": "3750.00",
                    "average_sale": "25.00",
                    "payment_methods": {
                        "CASH": {
                            "count": 100,
                            "amount": "2500.00"
                        },
                        "CARD": {
                            "count": 50,
                            "amount": "1250.00"
                        }
                    },
                    "top_items": [
                        {
                            "formulation_name": "Paracetamol 500mg",
                            "quantity_sold": 500,
                            "total_amount": "1275.00"
                        }
                    ]
                }
            }
        )
    ]
)

RETURN_LIST_RESPONSE = OpenApiResponse(
    description="List of returns retrieved successfully",
    examples=[
        OpenApiExample(
            'Example',
            value={
                "count": 5,
                "next": None,
                "previous": None,
                "results": [
                    {
                        "id": "uuid-string",
                        "original_sale": "uuid-string",
                        "original_sale_number": "SALE001",
                        "user": "uuid-string",
                        "user_name": "John Doe",
                        "total_refund": "12.75",
                        "created_at": "2024-01-15T14:30:00Z",
                        "items": [
                            {
                                "id": "uuid-string",
                                "original_sale_item": "uuid-string",
                                "formulation_name": "Paracetamol 500mg",
                                "quantity": 5,
                                "refund_amount": "12.75"
                            }
                        ]
                    }
                ]
            },
        )
    ]
)

RETURN_PROCESS_RESPONSE = OpenApiResponse(
    description="Return processed successfully",
    examples=[
        OpenApiExample(
            'Example',
            value={
                "id": "uuid-string",
                "original_sale": "uuid-string",
                "user": "uuid-string",
                "total_refund": "12.75",
                "created_at": "2024-01-15T14:30:00Z",
                "items": [
                    {
                        "id": "uuid-string",
                        "original_sale_item": "uuid-string",
                        "formulation_name": "Paracetamol 500mg",
                        "quantity": 5,
                        "refund_amount": "12.75"
                    }
                ]
            }
        )
    ]
)

# Common Parameters
SALES_STORE_PARAMETER = OpenApiParameter(
    name='store',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter by store ID"
)

SALES_DATE_FROM_PARAMETER = OpenApiParameter(
    name='date_from',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter sales from date (YYYY-MM-DD)"
)

SALES_DATE_TO_PARAMETER = OpenApiParameter(
    name='date_to',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter sales to date (YYYY-MM-DD)"
)

PAYMENT_METHOD_PARAMETER = OpenApiParameter(
    name='payment_method',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter by payment method"
)

SALES_STORE_ID_PARAMETER = OpenApiParameter(
    name='store_id',
    type=str,
    location=OpenApiParameter.QUERY,
    required=True,
    description="Store ID for summary"
)

RETURN_ORIGINAL_SALE_PARAMETER = OpenApiParameter(
    name='original_sale',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter by original sale ID"
)

RETURN_DATE_FROM_PARAMETER = OpenApiParameter(
    name='date_from',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter returns from date (YYYY-MM-DD)"
)

RETURN_DATE_TO_PARAMETER = OpenApiParameter(
    name='date_to',
    type=str,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Filter returns to date (YYYY-MM-DD)"
)
