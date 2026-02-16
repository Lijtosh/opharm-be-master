from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from .models import Alert
from .serializers import AlertSerializer
from .schemas import (
    ALERT_LIST_RESPONSE,
    ALERT_CREATE_RESPONSE,
    ALERT_RESOLVE_RESPONSE,
    ALERT_STATISTICS_RESPONSE,
    ALERT_BULK_RESOLVE_RESPONSE,
    ALERT_DASHBOARD_RESPONSE,
    ALERT_TYPE_PARAMETER,
    ALERT_RESOLVED_PARAMETER,
    ALERT_SEVERITY_PARAMETER
)
from django.db import models
from core.store_context import StoreContext


class AlertViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing system alerts.
    
    Handles inventory alerts, expiry notifications, low stock warnings,
    and other system-generated alerts for pharmacy management.
    """
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer

    def get_queryset(self):
        """Get alerts for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return Alert.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        summary="List all alerts for current store",
        description="Retrieve a paginated list of alerts with optional filters",
        responses={
            200: ALERT_LIST_RESPONSE,
            400: OpenApiResponse(
                description="No store context set",
                examples=[
                    OpenApiExample(
                        name="No Store Context Error",
                        value={
                            "error": "No store context set. Please set a store context first.",
                            "code": "NO_STORE_CONTEXT"
                        }
                    )
                ]
            ),
            401: OpenApiResponse(description="Unauthorized - Authentication required")
        },
        parameters=[
            ALERT_TYPE_PARAMETER,
            ALERT_RESOLVED_PARAMETER,
            ALERT_SEVERITY_PARAMETER
        ]
    )
    def list(self, request, *args, **kwargs):
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Create a new alert",
        request=AlertSerializer,
        responses={
            201: ALERT_CREATE_RESPONSE,
            400: OpenApiResponse(description="Bad Request - Invalid alert data")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Mark alert as resolved",
        responses={
            200: ALERT_RESOLVE_RESPONSE,
            404: OpenApiResponse(description="Not Found - Alert not found")
        }
    )
    @action(detail=True, methods=['patch'])
    def resolve(self, request, pk=None):
        """Mark an alert as resolved"""
        alert = self.get_object()
        alert.resolved = True
        alert.save()

        return Response({
            'id': str(alert.id),
            'resolved': alert.resolved,
            'resolved_at': alert.created_at.isoformat(),
            'message': 'Alert has been resolved'
        })

    @extend_schema(
        summary="Get alert statistics",
        responses={
            200: ALERT_STATISTICS_RESPONSE
        }
    )
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get alert statistics and summary"""
        total_alerts = Alert.objects.count()
        unresolved_alerts = Alert.objects.filter(resolved=False).count()
        resolved_alerts = Alert.objects.filter(resolved=True).count()

        # Alerts by type
        alerts_by_type = {}
        for alert in Alert.objects.all():
            alert_type = alert.type.code
            alerts_by_type[alert_type] = alerts_by_type.get(alert_type, 0) + 1

        # Alerts by severity
        severity_mapping = {
            'LOW_STOCK': 'warning',
            'EXPIRY_WARNING': 'warning',
            'OUT_OF_STOCK': 'critical',
            'PRICE_CHANGE': 'info'
        }
        alerts_by_severity = {'critical': 0, 'warning': 0, 'info': 0}
        for alert in Alert.objects.all():
            severity = severity_mapping.get(alert.type.code, 'info')
            alerts_by_severity[severity] += 1

        recent_alerts = Alert.objects.order_by('-created_at')[:5]

        return Response({
            'total_alerts': total_alerts,
            'unresolved_alerts': unresolved_alerts,
            'resolved_alerts': resolved_alerts,
            'alerts_by_type': alerts_by_type,
            'alerts_by_severity': alerts_by_severity,
            'recent_alerts': [
                {
                    'id': str(alert.id),
                    'type': alert.type.code,
                    'type_description': alert.type.description,
                    'formulation_name': alert.batch.formulation.medicine.name,
                    'created_at': alert.created_at.isoformat(),
                    'resolved': alert.resolved
                }
                for alert in recent_alerts
            ]
        })

   
    @action(detail=False, methods=['post'])
    def bulk_resolve(self, request):
        """Bulk resolve multiple alerts"""
        alert_ids = request.data.get('alert_ids', [])

        if not alert_ids:
            return Response(
                {'error': 'No alert IDs provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        resolved_count = 0
        failed_count = 0
        resolved_alerts = []

        for alert_id in alert_ids:
            try:
                alert = Alert.objects.get(id=alert_id)
                alert.resolved = True
                alert.save()
                resolved_count += 1
                resolved_alerts.append(str(alert_id))
            except Alert.DoesNotExist:
                failed_count += 1

        return Response({
            'message': f'{resolved_count} alerts resolved successfully',
            'resolved_count': resolved_count,
            'failed_count': failed_count,
            'resolved_alerts': resolved_alerts
        })

    @extend_schema(
        summary="Get dashboard alert data",
        responses={
            200: ALERT_DASHBOARD_RESPONSE
        }
    )
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get alerts dashboard data for analytics"""
        from django.utils import timezone
        from datetime import timedelta
        from django.db.models import Count

        today = timezone.now().date()

        total_alerts = Alert.objects.count()
        unresolved_alerts = Alert.objects.filter(resolved=False).count()
        today_alerts = Alert.objects.filter(created_at__date=today).count()

        critical_alerts = Alert.objects.filter(
            type__code='OUT_OF_STOCK',
            resolved=False
        ).count()

        alerts_by_store = []
        store_alerts = Alert.objects.values('store__name').annotate(
            total_alerts=Count('id'),
            unresolved_alerts=Count('id', filter=models.Q(resolved=False))
        )

        for store_alert in store_alerts:
            alerts_by_store.append({
                'store_name': store_alert['store__name'],
                'total_alerts': store_alert['total_alerts'],
                'unresolved_alerts': store_alert['unresolved_alerts']
            })

        alerts_timeline = []
        for i in range(7):
            date = today - timedelta(days=i)
            day_alerts = Alert.objects.filter(created_at__date=date)
            resolved_day_alerts = day_alerts.filter(resolved=True)

            alerts_timeline.append({
                'date': date.strftime('%Y-%m-%d'),
                'total_alerts': day_alerts.count(),
                'resolved_alerts': resolved_day_alerts.count()
            })

        top_alert_types = []
        type_counts = Alert.objects.values('type__code', 'type__description').annotate(
            count=Count('id')
        ).order_by('-count')[:5]

        for type_count in type_counts:
            percentage = (type_count['count'] / total_alerts * 100) if total_alerts > 0 else 0
            top_alert_types.append({
                'type': type_count['type__code'],
                'description': type_count['type__description'],
                'count': type_count['count'],
                'percentage': round(percentage, 1)
            })

        return Response({
            'summary': {
                'total_alerts': total_alerts,
                'unresolved_alerts': unresolved_alerts,
                'critical_alerts': critical_alerts,
                'today_alerts': today_alerts
            },
            'alerts_by_store': alerts_by_store,
            'alerts_timeline': alerts_timeline,
            'top_alert_types': top_alert_types
        })
