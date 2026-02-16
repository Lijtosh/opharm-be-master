import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from django.utils import timezone
from core.models import Tenant, Store, User, TenantSubscription, SubscriptionPlan, SubscriptionPayment
from django.contrib.auth import get_user_model

UserModel = get_user_model()

@pytest.mark.django_db
def test_tenant_signup_flow():
    client = APIClient()
    # Simulate OAuth2 token
    token = "test-oauth2-token"
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    signup_data = {
        "tenant_name": "Test Pharmacy",
        "store_name": "Main Branch",
        "address": "123 Main St",
        "phone": "+1234567890"
    }
    response = client.post(reverse('signup'), signup_data, format='json')
    assert response.status_code == 201
    data = response.json()
    assert data['tenant_info']['tenant_name'] == "Test Pharmacy"
    assert Tenant.objects.filter(name="Test Pharmacy").exists()
    assert Store.objects.filter(name="Main Branch").exists()

@pytest.mark.django_db
def test_subscription_limit_middleware_user_limit(settings):
    from users.models import User
    from core.models import Tenant, TenantSubscription
    # Setup tenant, admin user, and subscription
    tenant = Tenant.objects.create(name="LimitTest", schema_name="limittest")
    admin_user = UserModel.objects.create(tenant=tenant, email="admin@limittest.com", name="Admin", role_id="admin", is_active=True)
    sub = TenantSubscription.objects.create(
        tenant=tenant,
        plan=SubscriptionPlan.objects.create(name="Tier 1", tier="tier1", price_per_month=10, included_users=1, included_stores=1),
        status="active",
        current_period_start=timezone.now(),
        current_period_end=timezone.now() + timezone.timedelta(days=30),
        users_limit=1,
        stores_limit=1
    )
    client = APIClient()
    client.force_authenticate(user=admin_user)
    # Already 1 user exists, next should fail
    response = client.post('/api/v1/users/', {
        "email": "new@pharmacy.com",
        "name": "New User",
        "role": "staff"
    }, format='json')
    assert response.status_code == 403
    assert "User limit reached" in response.json()['error']

@pytest.mark.django_db
def test_create_subscription_plan():
    from django.contrib.auth import get_user_model
    User = get_user_model()
    admin_user = User.objects.create(email="admin@plan.com", name="Admin", role_id="admin", is_active=True)
    client = APIClient()
    client.force_authenticate(user=admin_user)
    plan_data = {
        "name": "Tier 1",
        "tier": "tier1",
        "price_per_month": "29.99",
        "included_users": 1,
        "included_stores": 1,
        "features": {"reports": "monthly"}
    }
    response = client.post('/api/v1/core/subscription-plans/', plan_data, format='json')
    assert response.status_code == 201
    assert SubscriptionPlan.objects.filter(name="Tier 1").exists()

@pytest.mark.django_db
def test_subscription_payment_flow():
    tenant = Tenant.objects.create(name="PayTest", schema_name="paytest")
    plan = SubscriptionPlan.objects.create(name="Tier 1", tier="tier1", price_per_month=10, included_users=1, included_stores=1)
    sub = TenantSubscription.objects.create(
        tenant=tenant,
        plan=plan,
        status="active",
        current_period_start=timezone.now(),
        current_period_end=timezone.now() + timezone.timedelta(days=30),
        users_limit=1,
        stores_limit=1
    )
    payment = SubscriptionPayment.objects.create(
        tenant=tenant,
        subscription=sub,
        amount=10.00,
        currency="USD",
        status="completed",
        payment_method="manual",
        paid_at=timezone.now()
    )
    assert payment.status == "completed"
    assert payment.amount == 10.00
    assert payment.tenant == tenant
    assert payment.subscription == sub
