import os
import django
import pytest
import uuid
from decimal import Decimal
from datetime import datetime, timedelta
from django.test import TestCase
from django.utils import timezone

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Store, SubscriptionPlan, TenantSubscription, SubscriptionPayment, Role
from inventory.models import Medicine, MedicineFormulation, InventoryBatch, Unit, UnitConversion
from sales.models import Sale, SaleItem, Payment, Return, ReturnItem
from suppliers.models import Supplier, PurchaseOrder, PurchaseOrderItem
from alerts.models import Alert

User = get_user_model()

@pytest.fixture
def api_client():
    """API client for testing"""
    return APIClient()

@pytest.fixture
def test_tenant():
    """Create a test tenant"""
    return Tenant.objects.create(
        name="Test Pharmacy",
        schema_name="test_pharmacy"
    )

@pytest.fixture
def test_roles():
    """Create default roles for testing"""
    roles = []
    role_data = [
        {'code': 'admin', 'display_name': 'Administrator'},
        {'code': 'staff', 'display_name': 'Staff Member'},
        {'code': 'manager', 'display_name': 'Store Manager'},
        {'code': 'cashier', 'display_name': 'Cashier'},
    ]
    for role_info in role_data:
        role, created = Role.objects.get_or_create(
            code=role_info['code'],
            defaults={'display_name': role_info['display_name']}
        )
        roles.append(role)
    return roles

@pytest.fixture
def test_store(test_tenant):
    """Create a test store"""
    return Store.objects.create(
        tenant=test_tenant,
        name="Test Store",
        address="123 Test Street, Test City",
        phone="+1234567890",
        store_code="TEST001"
    )

@pytest.fixture
def test_plan():
    """Create a test subscription plan"""
    return SubscriptionPlan.objects.create(
        name="Test Plan",
        tier="tier1",
        price_per_month=Decimal("29.99"),
        included_users=5,
        included_stores=2,
        extra_user_price=Decimal("5.00"),
        extra_store_price=Decimal("10.00"),
        features={
            "reports": "basic",
            "support": "email"
        }
    )

@pytest.fixture
def test_subscription(test_tenant, test_plan):
    """Create a test subscription"""
    return TenantSubscription.objects.create(
        tenant=test_tenant,
        plan=test_plan,
        status="active",
        current_period_start=timezone.now(),
        current_period_end=timezone.now() + timedelta(days=30),
        users_limit=5,
        stores_limit=2
    )

@pytest.fixture
def test_user(test_tenant, test_roles):
    """Create a test user"""
    return User.objects.create(
        tenant=test_tenant,
        email="test@example.com",
        first_name="Test",
        last_name="User",
        role_id="admin",
        is_active=True
    )

@pytest.fixture
def test_staff_user(test_tenant, test_roles):
    """Create a test staff user"""
    return User.objects.create(
        tenant=test_tenant,
        email="staff@example.com",
        first_name="Staff",
        last_name="User",
        role_id="staff",
        is_active=True
    )

@pytest.fixture
def test_medicine(test_tenant):
    """Create a test medicine"""
    return Medicine.objects.create(
        tenant=test_tenant,
        name="Test Medicine",
        generic_name="Test Generic",
        category="tablet",
        description="Test medicine description"
    )

@pytest.fixture
def test_formulation(test_medicine):
    """Create a test formulation"""
    return MedicineFormulation.objects.create(
        medicine=test_medicine,
        strength="500mg",
        dosage_form="tablet",
        manufacturer="Test Manufacturer"
    )

@pytest.fixture
def test_unit():
    """Create a test unit"""
    return Unit.objects.create(
        name="tablet",
        short_name="tab",
        description="Tablet unit"
    )

@pytest.fixture
def test_batch(test_formulation, test_unit):
    """Create a test batch"""
    return InventoryBatch.objects.create(
        formulation=test_formulation,
        batch_number="BATCH001",
        quantity=100,
        unit=test_unit,
        cost_price=Decimal("1.50"),
        selling_price=Decimal("2.00"),
        expiry_date=timezone.now() + timedelta(days=365),
        manufacturing_date=timezone.now() - timedelta(days=30)
    )

@pytest.fixture
def test_supplier(test_tenant):
    """Create a test supplier"""
    return Supplier.objects.create(
        tenant=test_tenant,
        name="Test Supplier",
        contact_person="John Doe",
        email="supplier@example.com",
        phone="+1234567890",
        address="456 Supplier St, Supplier City"
    )

@pytest.fixture
def test_purchase_order(test_supplier):
    """Create a test purchase order"""
    return PurchaseOrder.objects.create(
        supplier=test_supplier,
        order_date=timezone.now(),
        expected_delivery=timezone.now() + timedelta(days=7),
        status="pending",
        total_amount=Decimal("150.00")
    )

@pytest.fixture
def test_sale(test_tenant, test_store):
    """Create a test sale"""
    return Sale.objects.create(
        tenant=test_tenant,
        store=test_store,
        sale_date=timezone.now(),
        total_amount=Decimal("50.00"),
        discount_amount=Decimal("5.00"),
        tax_amount=Decimal("2.50"),
        payment_method="cash"
    )

@pytest.fixture
def test_payment(test_sale):
    """Create a test payment"""
    return Payment.objects.create(
        sale=test_sale,
        amount=Decimal("47.50"),
        payment_method="cash",
        transaction_id="TXN001",
        status="completed"
    )

@pytest.fixture
def test_alert(test_tenant):
    """Create a test alert"""
    return Alert.objects.create(
        tenant=test_tenant,
        alert_type="low_stock",
        title="Low Stock Alert",
        message="Medicine stock is running low",
        severity="warning",
        is_active=True
    )

@pytest.fixture
def authenticated_client(api_client, test_user):
    """Create an authenticated API client"""
    api_client.force_authenticate(user=test_user)
    return api_client

@pytest.fixture
def staff_authenticated_client(api_client, test_staff_user):
    """Create a staff authenticated API client"""
    api_client.force_authenticate(user=test_staff_user)
    return api_client

@pytest.fixture
def mock_oauth_user_data():
    """Mock OAuth user data"""
    return {
        'id': str(uuid.uuid4()),
        'email': 'oauth@example.com',
        'name': 'OAuth User',
        'username': 'oauthuser'
    }

@pytest.fixture
def mock_signup_data():
    """Mock signup data"""
    return {
        'business_name': 'OAuth Test Pharmacy',
        'store_name': 'OAuth Store',
        'address': '789 OAuth Street, OAuth City',
        'phone': '+1987654321'
    }
