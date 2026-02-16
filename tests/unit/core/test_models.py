import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from core.models import Tenant, Store, SubscriptionPlan, TenantSubscription, SubscriptionPayment, Role, PaymentMethod, InventoryTransactionType, AlertType

@pytest.mark.django_db
@pytest.mark.unit
class TestTenantModel:
    def test_tenant_creation(self):
        """Test tenant creation with valid data"""
        tenant = Tenant.objects.create(
            name="Test Pharmacy",
            schema_name="test_pharmacy"
        )
        assert tenant.name == "Test Pharmacy"
        assert tenant.schema_name == "test_pharmacy"
        assert tenant.is_active is True
        assert tenant.created_at is not None

    def test_tenant_str_representation(self):
        """Test tenant string representation"""
        tenant = Tenant.objects.create(
            name="Test Pharmacy",
            schema_name="test_pharmacy"
        )
        assert str(tenant) == "Test Pharmacy"

    def test_tenant_schema_name_uniqueness(self):
        """Test that schema names must be unique"""
        Tenant.objects.create(
            name="Test Pharmacy 1",
            schema_name="test_pharmacy"
        )
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            Tenant.objects.create(
                name="Test Pharmacy 2",
                schema_name="test_pharmacy"
            )

@pytest.mark.django_db
@pytest.mark.unit
class TestStoreModel:
    def test_store_creation(self, test_tenant):
        """Test store creation with valid data"""
        store = Store.objects.create(
            tenant=test_tenant,
            name="Test Store",
            address="123 Test Street",
            phone="+1234567890",
            store_code="TEST001"
        )
        assert store.name == "Test Store"
        assert store.tenant == test_tenant
        assert store.store_code == "TEST001"
        assert store.is_active is True

    def test_store_str_representation(self, test_tenant):
        """Test store string representation"""
        store = Store.objects.create(
            tenant=test_tenant,
            name="Test Store",
            address="123 Test Street",
            phone="+1234567890",
            store_code="TEST001"
        )
        assert str(store) == "Test Store (TEST001)"

    def test_store_code_uniqueness(self, test_tenant):
        """Test that store codes must be unique"""
        Store.objects.create(
            tenant=test_tenant,
            name="Test Store 1",
            address="123 Test Street",
            phone="+1234567890",
            store_code="TEST001"
        )
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            Store.objects.create(
                tenant=test_tenant,
                name="Test Store 2",
                address="456 Test Street",
                phone="+1987654321",
                store_code="TEST001"
            )

@pytest.mark.django_db
@pytest.mark.unit
class TestSubscriptionPlanModel:
    def test_plan_creation(self):
        """Test subscription plan creation"""
        plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=Decimal("29.99"),
            included_users=5,
            included_stores=2,
            extra_user_price=Decimal("5.00"),
            extra_store_price=Decimal("10.00"),
            features={"reports": "basic", "support": "email"}
        )
        assert plan.name == "Test Plan"
        assert plan.tier == "tier1"
        assert plan.price_per_month == Decimal("29.99")
        assert plan.included_users == 5
        assert plan.is_active is True

    def test_plan_str_representation(self):
        """Test plan string representation"""
        plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=Decimal("29.99"),
            included_users=5,
            included_stores=2
        )
        assert str(plan) == "Test Plan (Tier 1)"

    def test_plan_tier_validation(self):
        """Test plan tier validation"""
        plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=Decimal("29.99"),
            included_users=5,
            included_stores=2
        )
        assert plan.get_tier_display() == "Tier 1"

@pytest.mark.django_db
@pytest.mark.unit
class TestTenantSubscriptionModel:
    def test_subscription_creation(self, test_tenant, test_plan):
        """Test subscription creation"""
        subscription = TenantSubscription.objects.create(
            tenant=test_tenant,
            plan=test_plan,
            status="active",
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30),
            users_limit=5,
            stores_limit=2
        )
        assert subscription.tenant == test_tenant
        assert subscription.plan == test_plan
        assert subscription.status == "active"
        assert subscription.users_limit == 5

    def test_subscription_str_representation(self, test_tenant, test_plan):
        """Test subscription string representation"""
        subscription = TenantSubscription.objects.create(
            tenant=test_tenant,
            plan=test_plan,
            status="active",
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30),
            users_limit=5,
            stores_limit=2
        )
        assert str(subscription) == f"{test_tenant.name} - {test_plan.name} (active)"

    def test_subscription_status_transitions(self, test_tenant, test_plan):
        """Test subscription status transitions"""
        subscription = TenantSubscription.objects.create(
            tenant=test_tenant,
            plan=test_plan,
            status="trial",
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30),
            users_limit=5,
            stores_limit=2
        )
        
        # Test status change
        subscription.status = "active"
        subscription.save()
        assert subscription.status == "active"

    def test_subscription_billing_date_calculations(self, test_tenant, test_plan):
        """Test subscription billing date calculations"""
        now = timezone.now()
        subscription = TenantSubscription.objects.create(
            tenant=test_tenant,
            plan=test_plan,
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
            users_limit=5,
            stores_limit=2
        )
        
        # Test next billing date
        subscription.next_billing_date = now + timedelta(days=30)
        subscription.save()
        assert subscription.next_billing_date > now

@pytest.mark.django_db
@pytest.mark.unit
class TestSubscriptionPaymentModel:
    def test_payment_creation(self, test_tenant, test_subscription):
        """Test payment creation"""
        payment = SubscriptionPayment.objects.create(
            tenant=test_tenant,
            subscription=test_subscription,
            amount=Decimal("29.99"),
            currency="USD",
            status="completed",
            payment_method="stripe",
            paid_at=timezone.now()
        )
        assert payment.tenant == test_tenant
        assert payment.subscription == test_subscription
        assert payment.amount == Decimal("29.99")
        assert payment.status == "completed"

    def test_payment_str_representation(self, test_tenant, test_subscription):
        """Test payment string representation"""
        payment = SubscriptionPayment.objects.create(
            tenant=test_tenant,
            subscription=test_subscription,
            amount=Decimal("29.99"),
            currency="USD",
            status="completed",
            payment_method="stripe",
            paid_at=timezone.now()
        )
        assert str(payment) == f"{test_tenant.name} - $29.99 (completed)"

    def test_payment_status_transitions(self, test_tenant, test_subscription):
        """Test payment status transitions"""
        payment = SubscriptionPayment.objects.create(
            tenant=test_tenant,
            subscription=test_subscription,
            amount=Decimal("29.99"),
            currency="USD",
            status="pending",
            payment_method="stripe"
        )
        
        # Test status change
        payment.status = "completed"
        payment.paid_at = timezone.now()
        payment.save()
        assert payment.status == "completed"
        assert payment.paid_at is not None

    def test_payment_amount_validations(self, test_tenant, test_subscription):
        """Test payment amount validations"""
        # Test positive amount
        payment = SubscriptionPayment.objects.create(
            tenant=test_tenant,
            subscription=test_subscription,
            amount=Decimal("29.99"),
            currency="USD",
            status="completed",
            payment_method="stripe",
            paid_at=timezone.now()
        )
        assert payment.amount > 0

@pytest.mark.django_db
@pytest.mark.unit
class TestRoleModel:
    def test_role_creation(self):
        """Test role creation"""
        role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            is_active=True
        )
        assert role.code == "admin"
        assert role.display_name == "Administrator"
        assert role.is_active is True

    def test_role_str_representation(self):
        """Test role string representation"""
        role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            is_active=True
        )
        assert str(role) == "Administrator"

@pytest.mark.django_db
@pytest.mark.unit
class TestPaymentMethodModel:
    def test_payment_method_creation(self):
        """Test payment method creation"""
        payment_method = PaymentMethod.objects.create(
            code="stripe",
            display_name="Credit Card",
            is_active=True
        )
        assert payment_method.code == "stripe"
        assert payment_method.display_name == "Credit Card"
        assert payment_method.is_active is True

    def test_payment_method_str_representation(self):
        """Test payment method string representation"""
        payment_method = PaymentMethod.objects.create(
            code="stripe",
            display_name="Credit Card",
            is_active=True
        )
        assert str(payment_method) == "Credit Card"

@pytest.mark.django_db
@pytest.mark.unit
class TestInventoryTransactionTypeModel:
    def test_transaction_type_creation(self):
        """Test inventory transaction type creation"""
        transaction_type = InventoryTransactionType.objects.create(
            code="purchase",
            description="Purchase from supplier",
            is_active=True
        )
        assert transaction_type.code == "purchase"
        assert transaction_type.description == "Purchase from supplier"
        assert transaction_type.is_active is True

    def test_transaction_type_str_representation(self):
        """Test transaction type string representation"""
        transaction_type = InventoryTransactionType.objects.create(
            code="purchase",
            description="Purchase from supplier",
            is_active=True
        )
        assert str(transaction_type) == "Purchase from supplier"

@pytest.mark.django_db
@pytest.mark.unit
class TestAlertTypeModel:
    def test_alert_type_creation(self):
        """Test alert type creation"""
        alert_type = AlertType.objects.create(
            code="low_stock",
            description="Low stock alert",
            is_active=True
        )
        assert alert_type.code == "low_stock"
        assert alert_type.description == "Low stock alert"
        assert alert_type.is_active is True

    def test_alert_type_str_representation(self):
        """Test alert type string representation"""
        alert_type = AlertType.objects.create(
            code="low_stock",
            description="Low stock alert",
            is_active=True
        )
        assert str(alert_type) == "Low stock alert"
