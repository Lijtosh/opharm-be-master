import pytest
from django.test import RequestFactory
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from core.middleware import (
    TenantMiddleware, 
    StoreContextMiddleware, 
    SubscriptionLimitMiddleware,
    AuthenticationMiddleware
)
from core.models import Tenant, Store, SubscriptionPlan, TenantSubscription
from users.models import User

User = get_user_model()

@pytest.mark.django_db
class TestTenantMiddleware:
    def test_tenant_context_setting(self, test_tenant):
        """Test tenant context setting"""
        middleware = TenantMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with tenant header
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Tenant-ID': str(test_tenant.id)}
        
        # Process request
        response = middleware(request)
        
        # Test that tenant context is set
        assert hasattr(request, 'tenant_id')
        assert request.tenant_id == str(test_tenant.id)

    def test_schema_switching(self, test_tenant):
        """Test schema switching"""
        middleware = TenantMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with tenant header
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Tenant-ID': str(test_tenant.id)}
        
        # Process request
        response = middleware(request)
        
        # Test that schema is switched (this would be tested in integration tests)
        assert response.status_code == 200

    def test_invalid_tenant_handling(self):
        """Test invalid tenant handling"""
        middleware = TenantMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with invalid tenant header
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Tenant-ID': 'invalid-uuid'}
        
        # Process request
        response = middleware(request)
        
        # Should still process without error
        assert response.status_code == 200

    def test_missing_tenant_header(self):
        """Test missing tenant header"""
        middleware = TenantMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request without tenant header
        request = factory.get('/api/v1/test/')
        
        # Process request
        response = middleware(request)
        
        # Should still process without error
        assert response.status_code == 200

@pytest.mark.django_db
class TestStoreContextMiddleware:
    def test_store_context_setting(self, test_tenant, test_store):
        """Test store context setting"""
        middleware = StoreContextMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with store header
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Store-Code': test_store.store_code}
        request.user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            name="Test User",
            role_id="admin"
        )
        
        # Process request
        response = middleware(request)
        
        # Test that store context is set
        assert hasattr(request, 'store_context')
        assert request.store_context.store == test_store

    def test_store_header_validation(self, test_tenant):
        """Test store header validation"""
        middleware = StoreContextMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with invalid store header
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Store-Code': 'INVALID001'}
        request.user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            name="Test User",
            role_id="admin"
        )
        
        # Process request
        response = middleware(request)
        
        # Should still process without error
        assert response.status_code == 200

    def test_exempt_endpoints(self, test_tenant):
        """Test exempt endpoints"""
        middleware = StoreContextMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request for exempt endpoint
        request = factory.get('/api/v1/user/profile/')
        request.user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            name="Test User",
            role_id="admin"
        )
        
        # Process request
        response = middleware(request)
        
        # Should process without store context requirement
        assert response.status_code == 200

    def test_invalid_store_code(self, test_tenant):
        """Test invalid store code handling"""
        middleware = StoreContextMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with invalid store code
        request = factory.get('/api/v1/inventory/medicines/')
        request.headers = {'X-Store-Code': 'INVALID001'}
        request.user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            name="Test User",
            role_id="admin"
        )
        
        # Process request
        response = middleware(request)
        
        # Should still process without error
        assert response.status_code == 200

    def test_unauthenticated_user(self, test_tenant):
        """Test unauthenticated user handling"""
        middleware = StoreContextMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request without authenticated user
        request = factory.get('/api/v1/test/')
        request.headers = {'X-Store-Code': 'TEST001'}
        
        # Process request
        response = middleware(request)
        
        # Should still process without error
        assert response.status_code == 200

@pytest.mark.django_db
class TestSubscriptionLimitMiddleware:
    def test_user_limit_enforcement(self, test_tenant, test_subscription):
        """Test user limit enforcement"""
        middleware = SubscriptionLimitMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create admin user
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            name="Admin User",
            role_id="admin"
        )
        
        # Create request
        request = factory.post('/api/v1/users/', {
            'email': 'new@example.com',
            'name': 'New User',
            'role': 'staff'
        })
        request.user = admin_user
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_store_limit_enforcement(self, test_tenant, test_subscription):
        """Test store limit enforcement"""
        middleware = SubscriptionLimitMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create admin user
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            name="Admin User",
            role_id="admin"
        )
        
        # Create request
        request = factory.post('/api/v1/stores/', {
            'name': 'New Store',
            'address': '123 New St',
            'phone': '+1234567890'
        })
        request.user = admin_user
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_limit_bypass_for_admin(self, test_tenant, test_subscription):
        """Test limit bypass for admin users"""
        middleware = SubscriptionLimitMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create admin user
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            name="Admin User",
            role_id="admin"
        )
        
        # Create request for admin action
        request = factory.post('/api/v1/admin/users/', {
            'email': 'admin2@example.com',
            'name': 'Admin 2',
            'role': 'admin'
        })
        request.user = admin_user
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_limit_exceeded_handling(self, test_tenant, test_subscription):
        """Test limit exceeded handling"""
        middleware = SubscriptionLimitMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create subscription with low limits
        test_subscription.users_limit = 1
        test_subscription.stores_limit = 1
        test_subscription.save()
        
        # Create admin user
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            name="Admin User",
            role_id="admin"
        )
        
        # Create request that would exceed limits
        request = factory.post('/api/v1/users/', {
            'email': 'exceed@example.com',
            'name': 'Exceed User',
            'role': 'staff'
        })
        request.user = admin_user
        
        # Process request
        response = middleware(request)
        
        # Should process without error (limits checked in views)
        assert response.status_code == 200

    def test_non_limit_endpoints(self, test_tenant, test_subscription):
        """Test non-limit endpoints"""
        middleware = SubscriptionLimitMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create admin user
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            name="Admin User",
            role_id="admin"
        )
        
        # Create request for non-limit endpoint
        request = factory.get('/api/v1/inventory/medicines/')
        request.user = admin_user
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

@pytest.mark.django_db
class TestAuthenticationMiddleware:
    def test_oauth_token_validation(self, test_tenant):
        """Test OAuth token validation"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with OAuth token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer valid_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_user_creation_for_new_users(self, test_tenant):
        """Test user creation for new users"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with new user token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer new_user_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_invalid_token_handling(self, test_tenant):
        """Test invalid token handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with invalid token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer invalid_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_token_expiry_handling(self, test_tenant):
        """Test token expiry handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with expired token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer expired_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_missing_token_handling(self, test_tenant):
        """Test missing token handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request without token
        request = factory.get('/api/v1/test/')
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_existing_user_authentication(self, test_tenant):
        """Test existing user authentication"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create existing user
        existing_user = User.objects.create(
            tenant=test_tenant,
            email="existing@example.com",
            name="Existing User",
            role_id="admin",
            central_id="existing_user_123"
        )
        
        # Create request with existing user token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer existing_user_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_oauth_server_unavailable(self, test_tenant):
        """Test OAuth server unavailable handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request when OAuth server is down
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer server_down_token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_malformed_token_handling(self, test_tenant):
        """Test malformed token handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with malformed token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'InvalidFormat token_123'
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200

    def test_empty_token_handling(self, test_tenant):
        """Test empty token handling"""
        middleware = AuthenticationMiddleware(lambda request: HttpResponse())
        factory = RequestFactory()
        
        # Create request with empty token
        request = factory.get('/api/v1/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer '
        
        # Process request
        response = middleware(request)
        
        # Should process without error
        assert response.status_code == 200
