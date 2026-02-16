import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Role, Store, SubscriptionPlan, TenantSubscription, SubscriptionPayment, Invoice
from decimal import Decimal
from datetime import date, timedelta

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.api
class TestBillingAPI:
    """Test billing and subscription APIs"""
    
    def setup_method(self):
        """Set up test data"""
        self.client = APIClient()
        
        # Create admin role
        self.admin_role = Role.objects.create(
            code="admin",
            display_name="Administrator"
        )
        
        # Create test tenant
        self.tenant = Tenant.objects.create(
            name="Test Pharmacy",
            schema_name="test_pharmacy"
        )
        
        # Create test store
        self.store = Store.objects.create(
            tenant=self.tenant,
            name="Test Store",
            address="123 Test St",
            phone="+1234567890",
            store_code="TEST001"
        )
        
        # Create admin user
        self.admin_user = User.objects.create(
            tenant=self.tenant,
            email="admin@test.com",
            first_name="Admin",
            last_name="User",
            role=self.admin_role,
            is_active=True,
            is_staff=True
        )
        
        # Create subscription plans
        self.basic_plan = SubscriptionPlan.objects.create(
            name="Basic Plan",
            tier="tier1",
            price_per_month=Decimal("29.99"),
            included_users=5,
            included_stores=2,
            is_active=True
        )
        
        self.premium_plan = SubscriptionPlan.objects.create(
            name="Premium Plan",
            tier="tier2",
            price_per_month=Decimal("99.99"),
            included_users=20,
            included_stores=10,
            is_active=True
        )
        
        # Create subscription with required fields
        self.subscription = TenantSubscription.objects.create(
            tenant=self.tenant,
            plan=self.basic_plan,
            status="active",
            current_period_start=date.today() - timedelta(days=30),
            current_period_end=date.today() + timedelta(days=335)
        )

    def test_subscription_plan_list_authenticated(self):
        """Test listing subscription plans when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionplan-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the subscription plan data
        plan_data = response.data['results'] if 'results' in response.data else response.data
        assert len(plan_data) >= 2  # basic and premium plans
        assert any(p['name'] == self.basic_plan.name for p in plan_data)
        assert any(p['name'] == self.premium_plan.name for p in plan_data)

    def test_public_subscription_plan_list(self):
        """Test listing public subscription plans (no auth required)"""
        url = reverse('public-subscriptionplan-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the subscription plan data
        plan_data = response.data['results'] if 'results' in response.data else response.data
        assert len(plan_data) >= 2  # basic and premium plans

    def test_subscription_plan_create_authenticated(self):
        """Test creating a new subscription plan when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionplan-list')
        
        plan_data = {
            'name': 'Enterprise Plan',
            'tier': 'tier3',
            'price_per_month': '199.99',
            'included_users': 50,
            'included_stores': 25,
            'is_active': True
        }
        
        response = self.client.post(url, plan_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Enterprise Plan'
        assert response.data['price_per_month'] == '199.99'
        
        # Verify plan was created in database
        new_plan = SubscriptionPlan.objects.get(name='Enterprise Plan')
        assert new_plan.tier == 'tier3'

    def test_subscription_plan_detail_authenticated(self):
        """Test getting subscription plan details when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionplan-detail', kwargs={'pk': self.basic_plan.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == self.basic_plan.name
        assert response.data['tier'] == self.basic_plan.tier
        assert response.data['price_per_month'] == str(self.basic_plan.price_per_month)

    def test_tenant_subscription_list_authenticated(self):
        """Test listing tenant subscriptions when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenantsubscription-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the subscription data
        subscription_data = response.data['results'] if 'results' in response.data else response.data
        assert len(subscription_data) >= 1
        assert any(s['plan']['name'] == self.basic_plan.name for s in subscription_data)

    def test_tenant_subscription_create_authenticated(self):
        """Test creating a new tenant subscription when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenantsubscription-list')
        
        subscription_data = {
            'tenant': self.tenant.pk,
            'plan': self.premium_plan.pk,
            'status': 'active',
            'current_period_start': date.today().isoformat(),
            'current_period_end': (date.today() + timedelta(days=365)).isoformat()
        }
        
        response = self.client.post(url, subscription_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'active'
        assert response.data['plan']['name'] == self.premium_plan.name

    def test_subscription_payment_list_authenticated(self):
        """Test listing subscription payments when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionpayment-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_subscription_payment_create_authenticated(self):
        """Test creating a subscription payment when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionpayment-list')
        
        payment_data = {
            'subscription': self.subscription.pk,
            'amount': '29.99',
            'payment_method': 'card',
            'status': 'completed',
            'reference_number': 'PAY001'
        }
        
        response = self.client.post(url, payment_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['amount'] == '29.99'
        assert response.data['status'] == 'completed'

    def test_billing_calculate_endpoint(self):
        """Test billing calculation endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('calculate_bill')
        
        billing_data = {
            'tenant_id': self.tenant.pk,
            'plan_id': self.basic_plan.pk,
            'current_users': 3,
            'current_stores': 1
        }
        
        response = self.client.post(url, billing_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_amount' in response.data or 'summary' in response.data

    def test_billing_invoice_generation(self):
        """Test invoice generation endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('generate_invoice')
        
        invoice_data = {
            'tenant_id': self.tenant.pk,
            'subscription_id': self.subscription.pk,
            'billing_period': 'monthly'
        }
        
        response = self.client.post(url, invoice_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'invoice_id' in response.data or 'summary' in response.data

    def test_billing_history_endpoint(self):
        """Test billing history endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('billing_history')
        
        response = self.client.get(url, {'tenant_id': self.tenant.pk})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_upcoming_bills_endpoint(self):
        """Test upcoming bills endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('upcoming_bills')
        
        response = self.client.get(url, {'tenant_id': self.tenant.pk})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_process_payment_endpoint(self):
        """Test payment processing endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('process_payment')
        
        payment_data = {
            'subscription_id': self.subscription.pk,
            'amount': '29.99',
            'payment_method': 'card',
            'reference_number': 'PAY002'
        }
        
        response = self.client.post(url, payment_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'status' in response.data or 'payment_id' in response.data

    def test_list_invoices_endpoint(self):
        """Test list invoices endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('list_invoices')
        
        response = self.client.get(url, {'tenant_id': self.tenant.pk})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_get_invoice_detail_endpoint(self):
        """Test get invoice detail endpoint"""
        # Create an invoice first
        invoice = Invoice.objects.create(
            tenant=self.tenant,
            subscription=self.subscription,
            amount=Decimal("29.99"),
            status="pending"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('get_invoice_detail', kwargs={'invoice_id': invoice.id})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['amount'] == str(invoice.amount)

    def test_expiring_subscriptions_endpoint(self):
        """Test expiring subscriptions endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('expiring_subscriptions')
        
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_billing_dashboard_endpoint(self):
        """Test billing dashboard endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('billing_dashboard')
        
        response = self.client.get(url, {'tenant_id': self.tenant.pk})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'summary' in response.data or 'stats' in response.data

    def test_unified_checkout_create_session(self):
        """Test unified checkout session creation"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('create_unified_checkout_session')
        
        checkout_data = {
            'plan_id': self.premium_plan.pk,
            'tenant_id': self.tenant.pk,
            'payment_method': 'card'
        }
        
        response = self.client.post(url, checkout_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'session_id' in response.data or 'checkout_url' in response.data

    def test_unified_checkout_confirm_payment(self):
        """Test unified checkout payment confirmation"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('confirm_unified_payment')
        
        confirmation_data = {
            'session_id': 'test_session_123',
            'payment_intent_id': 'pi_test_123'
        }
        
        response = self.client.post(url, confirmation_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'status' in response.data or 'subscription_id' in response.data

    def test_get_upgrade_options(self):
        """Test getting upgrade options"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('get_upgrade_options')
        
        response = self.client.get(url, {'current_plan_id': self.basic_plan.pk})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'options' in response.data or isinstance(response.data, list)

    def test_cancel_subscription(self):
        """Test subscription cancellation"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('cancel_subscription')
        
        cancel_data = {
            'subscription_id': self.subscription.pk,
            'reason': 'Switching to different plan'
        }
        
        response = self.client.post(url, cancel_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'status' in response.data or 'cancelled_at' in response.data

    def test_manage_auto_renewal(self):
        """Test auto-renewal management"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('manage_auto_renewal')
        
        renewal_data = {
            'subscription_id': self.subscription.pk,
            'auto_renew': False
        }
        
        response = self.client.post(url, renewal_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'auto_renew' in response.data or 'status' in response.data

    def test_billing_validation_errors(self):
        """Test billing creation with validation errors"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test subscription plan creation with missing required fields
        url = reverse('subscriptionplan-list')
        response = self.client.post(url, {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # Test subscription plan creation with negative price
        plan_data = {
            'name': 'Invalid Plan',
            'tier': 'tier1',
            'price_per_month': '-29.99'
        }
        response = self.client.post(url, plan_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_billing_permissions(self):
        """Test billing access permissions"""
        # Create a user from a different tenant
        other_tenant = Tenant.objects.create(
            name="Other Pharmacy",
            schema_name="other_pharmacy"
        )
        
        other_user = User.objects.create(
            tenant=other_tenant,
            email="other@test.com",
            first_name="Other",
            last_name="User",
            role=self.admin_role,
            is_active=True
        )
        
        # Test that user cannot access other tenant's billing
        self.client.force_authenticate(user=other_user)
        url = reverse('subscriptionplan-detail', kwargs={'pk': self.basic_plan.pk})
        response = self.client.get(url)
        
        # This might be 403 or 404 depending on your permissions setup
        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]

    def test_billing_search_filtering(self):
        """Test billing search and filtering"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test subscription plan search
        url = reverse('subscriptionplan-list')
        response = self.client.get(url, {'search': 'Basic'})
        assert response.status_code == status.HTTP_200_OK
        
        # Test filtering by tier
        response = self.client.get(url, {'tier': 'tier1'})
        assert response.status_code == status.HTTP_200_OK
        
        # Test filtering by active status
        response = self.client.get(url, {'is_active': 'true'})
        assert response.status_code == status.HTTP_200_OK

    def test_billing_pagination(self):
        """Test billing list pagination"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('subscriptionplan-list')
        
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Check if pagination is implemented
        if 'results' in response.data:
            assert 'count' in response.data
            assert 'next' in response.data
            assert 'previous' in response.data

    def test_billing_api_versioning(self):
        """Test API versioning for billing endpoints"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test v1 endpoint
        url = reverse('subscriptionplan-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Test with version header if implemented
        response = self.client.get(url, HTTP_ACCEPT='application/json; version=1.0')
        assert response.status_code == status.HTTP_200_OK

    def test_usage_based_billing(self):
        """Test usage-based billing calculations"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('calculate_bill')
        
        # Test usage-based billing with overages
        billing_data = {
            'tenant_id': self.tenant.pk,
            'plan_id': self.basic_plan.pk,
            'current_users': 10,  # Over the 5 included users
            'current_stores': 5   # Over the 2 included stores
        }
        
        response = self.client.post(url, billing_data)
        
        assert response.status_code == status.HTTP_200_OK
        # Should include overage charges
        assert 'total_amount' in response.data or 'summary' in response.data

    def test_subscription_upgrade_downgrade(self):
        """Test subscription upgrade and downgrade"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test upgrade
        upgrade_url = reverse('tenantsubscription-list')
        upgrade_data = {
            'tenant': self.tenant.pk,
            'plan': self.premium_plan.pk,
            'status': 'active',
            'current_period_start': date.today().isoformat(),
            'current_period_end': (date.today() + timedelta(days=365)).isoformat()
        }
        
        response = self.client.post(upgrade_url, upgrade_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['plan']['name'] == self.premium_plan.name
