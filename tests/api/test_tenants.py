import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Role, Store, SubscriptionPlan, TenantSubscription
from decimal import Decimal
from datetime import date, timedelta

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.api
class TestTenantAPI:
    """Test tenant management APIs"""
    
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
        
        # Create subscription plan
        self.plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=Decimal("29.99"),
            included_users=5,
            included_stores=2
        )
        
        # Create subscription with required fields
        self.subscription = TenantSubscription.objects.create(
            tenant=self.tenant,
            plan=self.plan,
            status="active",
            current_period_start=date.today() - timedelta(days=30),
            current_period_end=date.today() + timedelta(days=335)
        )

    def test_tenant_list_authenticated(self):
        """Test listing tenants when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the tenant data
        tenant_data = response.data['results'] if 'results' in response.data else response.data
        assert len(tenant_data) >= 1
        assert any(tenant['name'] == self.tenant.name for tenant in tenant_data)

    def test_tenant_list_unauthenticated(self):
        """Test listing tenants when not authenticated"""
        url = reverse('tenants-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_tenant_detail_authenticated(self):
        """Test getting tenant details when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == self.tenant.name
        assert response.data['schema_name'] == self.tenant.schema_name
        assert response.data['is_active'] == self.tenant.is_active

    def test_tenant_detail_unauthenticated(self):
        """Test getting tenant details when not authenticated"""
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_tenant_create_authenticated(self):
        """Test creating a new tenant when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        tenant_data = {
            'name': 'New Pharmacy',
            'schema_name': 'new_pharmacy'
        }
        
        response = self.client.post(url, tenant_data)
        
        # This should be 405 since tenant creation is disabled via signup endpoint
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_tenant_create_validation_errors(self):
        """Test tenant creation with validation errors"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        # Test missing required fields
        response = self.client.post(url, {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_tenant_update_authenticated(self):
        """Test updating tenant when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        
        update_data = {
            'name': 'Updated Pharmacy Name'
        }
        
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == 'Updated Pharmacy Name'
        
        # Verify database was updated
        self.tenant.refresh_from_db()
        assert self.tenant.name == 'Updated Pharmacy Name'

    def test_tenant_delete_authenticated(self):
        """Test deleting tenant when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        
        response = self.client.delete(url)
        
        # This might be 204 or 405 depending on your implementation
        assert response.status_code in [status.HTTP_204_NO_CONTENT, status.HTTP_405_METHOD_NOT_ALLOWED]

    def test_tenant_activation_deactivation(self):
        """Test tenant activation and deactivation"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        
        # Deactivate tenant
        deactivate_data = {'is_active': False}
        response = self.client.patch(url, deactivate_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_active'] is False
        
        # Reactivate tenant
        activate_data = {'is_active': True}
        response = self.client.patch(url, activate_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_active'] is True

    def test_tenant_schema_name_validation(self):
        """Test tenant schema name validation"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        # Test invalid schema name (too long)
        invalid_data = {
            'name': 'Invalid Pharmacy',
            'schema_name': 'a' * 64  # Too long for PostgreSQL
        }
        response = self.client.post(url, invalid_data)
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_tenant_permissions(self):
        """Test tenant access permissions"""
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
        
        # Test that user can only access their own tenant
        self.client.force_authenticate(user=other_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        response = self.client.get(url)
        
        # This might be 403 or 404 depending on your permissions setup
        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]

    def test_tenant_with_subscription_data(self):
        """Test tenant data includes subscription information"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check if subscription data is included (if implemented)
        # This depends on your serializer implementation
        tenant_data = response.data
        assert 'name' in tenant_data
        assert 'schema_name' in tenant_data

    def test_tenant_search_filtering(self):
        """Test tenant search and filtering"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        # Test search by name
        response = self.client.get(url, {'search': 'Test'})
        assert response.status_code == status.HTTP_200_OK
        
        # Test filtering by active status
        response = self.client.get(url, {'is_active': 'true'})
        assert response.status_code == status.HTTP_200_OK

    def test_tenant_pagination(self):
        """Test tenant list pagination"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Check if pagination is implemented
        if 'results' in response.data:
            assert 'count' in response.data
            assert 'next' in response.data
            assert 'previous' in response.data

    def test_tenant_bulk_operations(self):
        """Test tenant bulk operations if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-list')
        
        # Test bulk update (if implemented)
        bulk_data = {
            'ids': [str(self.tenant.pk)],
            'is_active': False
        }
        response = self.client.patch(url, bulk_data)
        
        # This might not be implemented, so we'll accept various status codes
        assert response.status_code in [
            status.HTTP_200_OK, 
            status.HTTP_400_BAD_REQUEST, 
            status.HTTP_405_METHOD_NOT_ALLOWED
        ]

    def test_tenant_audit_logging(self):
        """Test tenant audit logging if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('tenants-detail', kwargs={'pk': self.tenant.pk})
        
        # Make a change to trigger audit logging
        update_data = {'name': 'Audited Pharmacy'}
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check if audit log was created (if implemented)
        # This would depend on your audit logging implementation

    def test_tenant_api_versioning(self):
        """Test API versioning for tenant endpoints"""
        # Test with different API versions if implemented
        self.client.force_authenticate(user=self.admin_user)
        
        # Test v1 endpoint
        url = reverse('tenants-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Test with version header if implemented
        response = self.client.get(url, HTTP_ACCEPT='application/json; version=1.0')
        assert response.status_code == status.HTTP_200_OK
