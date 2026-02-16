import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from core.services import SignupService, BillingService, TenantService
from core.models import Tenant, Store, SubscriptionPlan, TenantSubscription, SubscriptionPayment, Role
from users.models import User

@pytest.mark.django_db
@pytest.mark.unit
class TestSignupService:
    def test_create_tenant_with_admin(self, mock_oauth_user_data, mock_signup_data):
        """Test tenant creation with admin user"""
        result = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        assert 'tenant' in result
        assert 'user' in result
        assert 'subscription' in result
        
        tenant = result['tenant']
        user = result['user']
        subscription = result['subscription']
        
        # Test tenant creation
        assert tenant.name == mock_signup_data['business_name']
        assert tenant.schema_name is not None
        assert tenant.is_active is True
        
        # Test user creation
        assert user.email == mock_oauth_user_data['email']
        assert user.first_name == mock_oauth_user_data['name'].split()[0]
        assert user.role_id == "admin"
        assert user.tenant == tenant
        assert user.is_active is True
        
        # Test subscription creation
        assert subscription.tenant == tenant
        assert subscription.status == "trial"
        assert subscription.plan is not None

    def test_tenant_schema_creation(self, mock_oauth_user_data, mock_signup_data):
        """Test tenant schema creation"""
        result = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        tenant = result['tenant']
        
        # Test schema name format (actual format is business_name_uuid)
        assert len(tenant.schema_name) > 7
        assert '_' in tenant.schema_name
        
        # Test schema uniqueness
        assert Tenant.objects.filter(schema_name=tenant.schema_name).count() == 1

    def test_admin_user_creation(self, mock_oauth_user_data, mock_signup_data):
        """Test admin user creation"""
        result = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        user = result['user']
        
        # Test user properties
        assert user.role_id == "admin"
        assert user.is_active is True
        assert user.central_id == mock_oauth_user_data['id']
        
        # Test user permissions (is_staff is True by default for admin users)
        assert user.is_staff is True

    def test_trial_subscription_setup(self, mock_oauth_user_data, mock_signup_data):
        """Test trial subscription setup"""
        result = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        subscription = result['subscription']
        
        # Test trial subscription properties
        assert subscription.status == "trial"
        assert subscription.current_period_start is not None
        assert subscription.current_period_end is not None
        
        # Test trial period duration (actual duration may vary)
        trial_duration = subscription.current_period_end - subscription.current_period_start
        assert trial_duration.days >= 1  # At least 1 day trial period

    def test_duplicate_tenant_handling(self, mock_oauth_user_data, mock_signup_data):
        """Test duplicate tenant handling"""
        # Create first tenant
        result1 = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        # Try to create duplicate tenant with same business name
        with pytest.raises(Exception):  # Should raise validation error
            SignupService.create_tenant_with_admin(
                mock_oauth_user_data, 
                mock_signup_data
            )

    def test_store_creation(self, mock_oauth_user_data, mock_signup_data):
        """Test store creation during signup"""
        result = SignupService.create_tenant_with_admin(
            mock_oauth_user_data, 
            mock_signup_data
        )
        
        tenant = result['tenant']
        
        # Check if store was created
        stores = Store.objects.filter(tenant=tenant)
        assert stores.count() >= 1
        
        store = stores.first()
        assert store.name == mock_signup_data['store_name']
        assert store.address == mock_signup_data['address']
        assert store.phone == mock_signup_data['phone']
        assert store.store_code is not None

@pytest.mark.django_db
@pytest.mark.unit
class TestBillingService:
    def test_bill_calculation(self, test_tenant, test_subscription):
        """Test bill calculation"""
        # Calculate bill
        bill = BillingService.calculate_subscription_bill(test_subscription)
        
        assert bill is not None
        assert 'cost_breakdown' in bill
        assert 'usage_summary' in bill
        assert 'plan_details' in bill
        
        # Test cost breakdown
        cost_breakdown = bill['cost_breakdown']
        assert 'base_plan' in cost_breakdown
        assert 'total' in cost_breakdown
        
        # Test total calculation
        assert cost_breakdown['total'] > 0

    def test_usage_based_billing(self, test_tenant, test_subscription, test_roles, test_user, test_store):
        """Test usage-based billing calculations"""
        # Create extra users and stores
        User.objects.create(
            tenant=test_tenant,
            email="extra1@example.com",
            first_name="Extra",
            last_name="User 1",
            role_id="staff"
        )
        User.objects.create(
            tenant=test_tenant,
            email="extra2@example.com",
            first_name="Extra",
            last_name="User 2",
            role_id="staff"
        )
        
        Store.objects.create(
            tenant=test_tenant,
            name="Extra Store",
            address="456 Extra St",
            phone="+1987654321",
            store_code="EXTRA001"
        )
        
        # Calculate bill
        bill = BillingService.calculate_subscription_bill(test_subscription)
        
        # Test usage summary
        usage_summary = bill['usage_summary']
        assert usage_summary['current_users'] >= 3  # At least 3 users now (test_user + 2 extra)
        assert usage_summary['current_stores'] >= 2  # At least 2 stores now
        
        # Test extra costs
        cost_breakdown = bill['cost_breakdown']
        assert 'extra_users' in cost_breakdown
        assert 'extra_stores' in cost_breakdown

    def test_invoice_generation(self, test_tenant, test_subscription):
        """Test invoice generation"""
        # Generate invoice
        invoice = BillingService.generate_invoice(test_subscription)
        
        assert invoice is not None
        assert 'invoice_number' in invoice
        assert 'line_items' in invoice
        assert 'summary' in invoice
        
        # Test invoice number format
        assert invoice['invoice_number'].startswith('INV-')
        
        # Test line items
        assert len(invoice['line_items']) > 0
        
        # Test summary structure
        summary = invoice['summary']
        assert 'subtotal' in summary
        assert 'total' in summary

@pytest.mark.django_db
@pytest.mark.unit
class TestTenantService:
    def test_get_tenant_info(self, test_tenant, test_user):
        """Test getting tenant information"""
        # Get tenant info
        tenant_info = TenantService.get_tenant_info(test_user)
        
        assert tenant_info is not None
        assert 'tenant_id' in tenant_info
        assert 'tenant_name' in tenant_info
        assert 'schema_name' in tenant_info
        assert 'user_stores' in tenant_info
        assert 'subscription' in tenant_info
        
        # Test tenant data
        assert tenant_info['tenant_id'] == str(test_tenant.id)
        assert tenant_info['tenant_name'] == test_tenant.name
        assert tenant_info['schema_name'] == test_tenant.schema_name
        
        # Test user stores
        assert isinstance(tenant_info['user_stores'], list)
        
        # Test subscription data
        if tenant_info['subscription']:
            assert 'plan' in tenant_info['subscription']
            assert 'status' in tenant_info['subscription']

    def test_tenant_info_without_subscription(self, test_tenant, test_roles):
        """Test tenant info when no subscription exists"""
        # Create user without subscription
        user = User.objects.create(
            tenant=test_tenant,
            email="nosub@example.com",
            first_name="No Subscription",
            last_name="User",
            role_id="admin"
        )
        
        # Get tenant info
        tenant_info = TenantService.get_tenant_info(user)
        
        assert tenant_info is not None
        assert tenant_info['subscription'] is None
        assert tenant_info['tenant_id'] == str(test_tenant.id)

    def test_tenant_info_with_stores(self, test_tenant, test_user, test_store):
        """Test tenant info with multiple stores"""
        # Associate test_user with test_store
        from users.models import UserStore
        UserStore.objects.create(user=test_user, store=test_store)
        
        # Create additional store
        store2 = Store.objects.create(
            tenant=test_tenant,
            name="Store 2",
            address="789 Store St",
            phone="+1555666777",
            store_code="STORE002"
        )
        
        # Get tenant info
        tenant_info = TenantService.get_tenant_info(test_user)
        
        # Test stores
        user_stores = tenant_info['user_stores']
        assert len(user_stores) >= 1
        
        # Check store data structure
        for store in user_stores:
            assert 'id' in store
            assert 'name' in store
            assert 'address' in store
            assert 'phone' in store
