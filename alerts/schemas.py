from drf_spectacular.utils import OpenApiExample, OpenApiResponse, OpenApiParameter, extend_schema_serializer
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers


# -- Serializers to define schema structure explicitly (optional but recommended)

class AlertSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    store = serializers.UUIDField()
    store_name = serializers.CharField()
    type = serializers.CharField()
    type_description = serializers.CharField()
    batch = serializers.UUIDField()
    batch_number = serializers.CharField()
    formulation_name = serializers.CharField()
    resolved = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    severity = serializers.CharField()
    message = serializers.CharField()


class AlertCreateResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    store = serializers.UUIDField()
    type = serializers.CharField()
    batch = serializers.UUIDField()
    resolved = serializers.BooleanField()
    created_at = serializers.DateTimeField()


class AlertResolveResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    resolved = serializers.BooleanField()
    resolved_at = serializers.DateTimeField()
    message = serializers.CharField()


class AlertStatisticsSerializer(serializers.Serializer):
    total_alerts = serializers.IntegerField()
    unresolved_alerts = serializers.IntegerField()
    resolved_alerts = serializers.IntegerField()
    alerts_by_type = serializers.DictField(child=serializers.IntegerField())
    alerts_by_severity = serializers.DictField(child=serializers.IntegerField())
    recent_alerts = AlertSerializer(many=True)


class BulkResolveRequestSerializer(serializers.Serializer):
    alert_ids = serializers.ListField(
        child=serializers.UUIDField(), required=True
    )


class BulkResolveResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    resolved_count = serializers.IntegerField()
    failed_count = serializers.IntegerField()
    resolved_alerts = serializers.ListField(child=serializers.UUIDField())


class AlertDashboardSerializer(serializers.Serializer):
    summary = serializers.DictField()
    alerts_by_store = serializers.ListField()
    alerts_timeline = serializers.ListField()
    top_alert_types = serializers.ListField()


# -- Responses

ALERT_LIST_RESPONSE = OpenApiResponse(
    response=AlertSerializer(many=True),
    description="List of alerts retrieved successfully",
    examples=[
        OpenApiExample(
            'Alert List Example',
            summary='List of alerts',
            value={
                "count": 15,
                "next": "http://localhost:8000/api/v1/alerts/?page=2",
                "previous": None,
                "results": [
                    {
                        "id": "uuid-string",
                        "store": "uuid-string",
                        "store_name": "Main Store",
                        "type": "LOW_STOCK",
                        "type_description": "Low Stock Alert",
                        "batch": "uuid-string",
                        "batch_number": "BATCH001",
                        "formulation_name": "Paracetamol 500mg",
                        "resolved": False,
                        "created_at": "2024-01-15T10:30:00Z",
                        "severity": "warning",
                        "message": "Stock level is below minimum threshold"
                    }
                ]
            },
        )
    ]
)

ALERT_CREATE_RESPONSE = OpenApiResponse(
    response=AlertCreateResponseSerializer,
    description="Alert created successfully",
)

ALERT_RESOLVE_RESPONSE = OpenApiResponse(
    response=AlertResolveResponseSerializer,
    description="Alert marked as resolved"
)

ALERT_STATISTICS_RESPONSE = OpenApiResponse(
    response=AlertStatisticsSerializer,
    description="Alert statistics retrieved successfully"
)

ALERT_BULK_RESOLVE_RESPONSE = OpenApiResponse(
    response=BulkResolveResponseSerializer,
    description="Alerts resolved successfully"
)

ALERT_DASHBOARD_RESPONSE = OpenApiResponse(
    response=AlertDashboardSerializer,
    description="Dashboard data retrieved successfully"
)

# -- Parameters

ALERT_TYPE_PARAMETER = OpenApiParameter(
    name='type',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description='Filter by alert type',
    required=False,
)

ALERT_RESOLVED_PARAMETER = OpenApiParameter(
    name='resolved',
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    description='Filter by resolution status',
    required=False,
)

ALERT_STORE_PARAMETER = OpenApiParameter(
    name='store',
    type=OpenApiTypes.UUID,
    location=OpenApiParameter.QUERY,
    description='Filter by store ID',
    required=False,
)

ALERT_SEVERITY_PARAMETER = OpenApiParameter(
    name='severity',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description='Filter by alert severity',
    enum=['info', 'warning', 'critical'],
    required=False,
)
