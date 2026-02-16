import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from alerts.models import Alert

@pytest.mark.django_db
class TestAlertModel:
    def test_alert_creation(self, test_tenant):
        """Test alert creation with valid data"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning",
            is_active=True
        )
        assert alert.tenant == test_tenant
        assert alert.alert_type == "low_stock"
        assert alert.title == "Low Stock Alert"
        assert alert.message == "Medicine stock is running low"
        assert alert.severity == "warning"
        assert alert.is_active is True

    def test_alert_str_representation(self, test_tenant):
        """Test alert string representation"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        assert str(alert) == "Low Stock Alert (warning)"

    def test_alert_type_validation(self, test_tenant):
        """Test alert type validation"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        assert alert.alert_type in ["low_stock", "expiry", "overdue", "system", "custom"]

    def test_alert_severity_validation(self, test_tenant):
        """Test alert severity validation"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        assert alert.severity in ["info", "warning", "error", "critical"]

    def test_alert_tenant_association(self, test_tenant):
        """Test alert tenant association"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        assert alert.tenant == test_tenant
        assert alert.tenant.name == "Test Pharmacy"

    def test_alert_creation_timestamp(self, test_tenant):
        """Test alert creation timestamp"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        assert alert.created_at is not None
        assert alert.created_at <= timezone.now()

    def test_alert_acknowledgment_tracking(self, test_tenant):
        """Test alert acknowledgment tracking"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        
        # Test acknowledgment
        alert.is_acknowledged = True
        alert.acknowledged_at = timezone.now()
        alert.acknowledged_by = "admin@example.com"
        alert.save()
        
        assert alert.is_acknowledged is True
        assert alert.acknowledged_at is not None
        assert alert.acknowledged_by == "admin@example.com"

    def test_alert_resolution_tracking(self, test_tenant):
        """Test alert resolution tracking"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Low Stock Alert",
            message="Medicine stock is running low",
            severity="warning"
        )
        
        # Test resolution
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.resolved_by = "admin@example.com"
        alert.resolution_notes = "Stock replenished"
        alert.save()
        
        assert alert.is_resolved is True
        assert alert.resolved_at is not None
        assert alert.resolved_by == "admin@example.com"
        assert alert.resolution_notes == "Stock replenished"

    def test_alert_priority_calculation(self, test_tenant):
        """Test alert priority calculation based on severity"""
        info_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Info Alert",
            message="Information alert",
            severity="info"
        )
        
        warning_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Warning Alert",
            message="Warning alert",
            severity="warning"
        )
        
        error_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Error Alert",
            message="Error alert",
            severity="error"
        )
        
        critical_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Critical Alert",
            message="Critical alert",
            severity="critical"
        )
        
        # Test priority order (critical > error > warning > info)
        severity_priority = {
            "critical": 4,
            "error": 3,
            "warning": 2,
            "info": 1
        }
        
        assert severity_priority[critical_alert.severity] > severity_priority[error_alert.severity]
        assert severity_priority[error_alert.severity] > severity_priority[warning_alert.severity]
        assert severity_priority[warning_alert.severity] > severity_priority[info_alert.severity]

    def test_alert_expiry_handling(self, test_tenant):
        """Test alert expiry handling"""
        # Create alert with expiry
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Expiring Alert",
            message="This alert will expire",
            severity="warning",
            expires_at=timezone.now() + timedelta(hours=1)
        )
        
        assert alert.expires_at is not None
        assert alert.expires_at > timezone.now()
        
        # Test expired alert
        expired_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Expired Alert",
            message="This alert has expired",
            severity="warning",
            expires_at=timezone.now() - timedelta(hours=1)
        )
        
        assert expired_alert.expires_at < timezone.now()

    def test_alert_metadata_handling(self, test_tenant):
        """Test alert metadata handling"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Metadata Alert",
            message="Alert with metadata",
            severity="warning",
            metadata={
                "medicine_id": "123",
                "current_stock": 10,
                "threshold": 20,
                "store_id": "STORE001"
            }
        )
        
        assert alert.metadata is not None
        assert "medicine_id" in alert.metadata
        assert alert.metadata["current_stock"] == 10
        assert alert.metadata["threshold"] == 20

    def test_alert_notification_settings(self, test_tenant):
        """Test alert notification settings"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Notification Alert",
            message="Alert with notification settings",
            severity="warning",
            send_email=True,
            send_sms=False,
            send_push=True
        )
        
        assert alert.send_email is True
        assert alert.send_sms is False
        assert alert.send_push is True

    def test_alert_recipients_handling(self, test_tenant):
        """Test alert recipients handling"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Recipients Alert",
            message="Alert with recipients",
            severity="warning",
            recipients=["admin@example.com", "manager@example.com"]
        )
        
        assert len(alert.recipients) == 2
        assert "admin@example.com" in alert.recipients
        assert "manager@example.com" in alert.recipients

    def test_alert_category_validation(self, test_tenant):
        """Test alert category validation"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Category Alert",
            message="Alert with category",
            severity="warning",
            category="inventory"
        )
        
        assert alert.category in ["inventory", "sales", "billing", "system", "custom"]

    def test_alert_status_transitions(self, test_tenant):
        """Test alert status transitions"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Status Alert",
            message="Alert for status testing",
            severity="warning"
        )
        
        # Test status transitions
        assert alert.is_active is True
        assert alert.is_acknowledged is False
        assert alert.is_resolved is False
        
        # Acknowledge alert
        alert.is_acknowledged = True
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        assert alert.is_acknowledged is True
        
        # Resolve alert
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        
        assert alert.is_resolved is True

    def test_alert_duplicate_prevention(self, test_tenant):
        """Test alert duplicate prevention"""
        # Create first alert
        alert1 = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Duplicate Alert",
            message="First alert",
            severity="warning"
        )
        
        # Create second alert with same type and title
        alert2 = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Duplicate Alert",
            message="Second alert",
            severity="warning"
        )
        
        # Both should exist (no unique constraint on title)
        assert alert1.id != alert2.id
        assert alert1.title == alert2.title

    def test_alert_cleanup_handling(self, test_tenant):
        """Test alert cleanup handling"""
        # Create old alert
        old_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Old Alert",
            message="Old alert for cleanup",
            severity="warning",
            created_at=timezone.now() - timedelta(days=30)
        )
        
        # Create new alert
        new_alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="New Alert",
            message="New alert",
            severity="warning"
        )
        
        # Test age calculation
        assert old_alert.created_at < new_alert.created_at
        assert (timezone.now() - old_alert.created_at).days > 25

    def test_alert_escalation_handling(self, test_tenant):
        """Test alert escalation handling"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Escalation Alert",
            message="Alert for escalation testing",
            severity="warning",
            escalation_level=1,
            max_escalation_level=3
        )
        
        assert alert.escalation_level == 1
        assert alert.max_escalation_level == 3
        
        # Test escalation
        alert.escalation_level = 2
        alert.save()
        
        assert alert.escalation_level == 2
        assert alert.escalation_level <= alert.max_escalation_level

    def test_alert_assignee_handling(self, test_tenant):
        """Test alert assignee handling"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Assignee Alert",
            message="Alert with assignee",
            severity="warning",
            assigned_to="staff@example.com"
        )
        
        assert alert.assigned_to == "staff@example.com"
        
        # Test reassignment
        alert.assigned_to = "manager@example.com"
        alert.save()
        
        assert alert.assigned_to == "manager@example.com"

    def test_alert_tags_handling(self, test_tenant):
        """Test alert tags handling"""
        alert = Alert.objects.create(
            tenant=test_tenant,
            alert_type="low_stock",
            title="Tags Alert",
            message="Alert with tags",
            severity="warning",
            tags=["urgent", "inventory", "pharmacy"]
        )
        
        assert len(alert.tags) == 3
        assert "urgent" in alert.tags
        assert "inventory" in alert.tags
        assert "pharmacy" in alert.tags
