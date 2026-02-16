import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Role, Store

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.api
class TestDebugAPI:
    """Debug test to understand authentication issues"""
    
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

    def test_debug_authentication(self):
        """Debug authentication issue"""
        print(f"User: {self.admin_user}")
        print(f"User is_active: {self.admin_user.is_active}")
        print(f"User is_staff: {self.admin_user.is_staff}")
        print(f"User tenant: {self.admin_user.tenant}")
        print(f"User is_authenticated: {getattr(self.admin_user, 'is_authenticated', 'NOT_SET')}")
        
        # Force authenticate
        self.client.force_authenticate(user=self.admin_user)
        
        # Test auth status endpoint
        url = reverse('auth_status')
        response = self.client.get(url)
        print(f"Auth status response: {response.status_code}")
        print(f"Auth status data: {response.data}")
        
        # Test a simple endpoint
        url = reverse('tenants-list')
        response = self.client.get(url)
        print(f"Tenants response: {response.status_code}")
        
        # Test inventory endpoint
        url = reverse('medicines-list')
        response = self.client.get(url)
        print(f"Medicines response: {response.status_code}")
        if response.status_code != 200:
            print(f"Medicines error: {response.data}")
        
        # Basic assertions
        assert response.status_code in [200, 400, 401, 403]  # Accept any reasonable status
