from rest_framework import permissions
from users.models import UserStore
from users.models import User
from django.conf import settings
from datetime import datetime


class IsAdminOrStoreUser(permissions.BasePermission):
    """
    Admin can access all stores in tenant
    Regular users can only access their assigned stores
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return True
    
    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # Admin can access everything in their tenant
        if user.role_id == 'admin':
            # Check if object has store field
            if hasattr(obj, 'store'):
                return obj.store.tenant == user.tenant
            # Check if object has tenant field directly (e.g., Customer model)
            elif hasattr(obj, 'tenant'):
                return obj.tenant == user.tenant or obj.tenant is None
            else:
                return True
        
        # Regular users can only access their assigned stores
        if hasattr(obj, 'store'):
            return UserStore.objects.filter(
                user=user, 
                store=obj.store
            ).exists()
        
        # For tenant-based objects (like Customer), allow access if in same tenant
        if hasattr(obj, 'tenant'):
            return obj.tenant == user.tenant or obj.tenant is None
        
        return False

class StoreAccessMixin:
    """Mixin to filter queryset by user's accessible stores"""
    
    def get_user_stores(self):
        user = self.request.user
        if user.role_id == 'admin':
            # Admin can access all stores in tenant
            return user.tenant.store_set.filter(is_active=True)
        else:
            # Regular users only their assigned stores
            return user.stores.filter(is_active=True)
    
    def filter_by_store_access(self, queryset):
        user_stores = self.get_user_stores()
        
        # Check if the queryset model is User
        if queryset.model == User:
            # For User model, filter by stores through the many-to-many relationship
            return queryset.filter(stores__in=user_stores).distinct()
        else:
            # For other models that have a direct store field
            return queryset.filter(store__in=user_stores)


class ExemptEndpointPermission(permissions.BasePermission):
    """
    Custom permission class that allows exempt endpoints to bypass authentication.
    """
    
    def has_permission(self, request, view):
        # Add debug logging
        with open('/tmp/permission_debug.log', 'a') as f:
            f.write(f"\n=== PERMISSION DEBUG LOG ===\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Request path: {request.path}\n")
            f.write(f"Request method: {request.method}\n")
            f.write(f"Request user: {getattr(request, 'user', 'NO_USER')}\n")
            f.write(f"Request authenticated: {getattr(request, 'user', None) and request.user.is_authenticated}\n")
            f.write(f"Request requires_signup: {getattr(request, 'requires_signup', 'NOT_SET')}\n")
            f.write(f"Request oauth_user_data: {getattr(request, 'oauth_user_data', 'NOT_SET')}\n")
        
        print(f"🔍 PERMISSION DEBUG: Checking {request.method} {request.path}")
        print(f"🔍 PERMISSION DEBUG: User: {getattr(request, 'user', 'NO_USER')}")
        print(f"🔍 PERMISSION DEBUG: Requires signup: {getattr(request, 'requires_signup', 'NOT_SET')}")
        print(f"🔍 PERMISSION DEBUG: OAuth user data: {getattr(request, 'oauth_user_data', 'NOT_SET')}")
        
        # Check if this endpoint is exempt from authentication
        exempt_endpoints = getattr(settings, 'AUTHENTICATION_EXEMPT_ENDPOINTS', [])
        print(f"🔍 PERMISSION DEBUG: Exempt endpoints: {exempt_endpoints}")
        
        for endpoint in exempt_endpoints:
            if request.path.startswith(endpoint):
                # This endpoint is exempt from authentication
                print(f"🔍 PERMISSION DEBUG: ✅ Path {request.path} matches exempt endpoint {endpoint}")
                with open('/tmp/permission_debug.log', 'a') as f:
                    f.write(f"✅ Path {request.path} matches exempt endpoint {endpoint}\n")
                return True
        
        print(f"🔍 PERMISSION DEBUG: ❌ Path {request.path} does not match any exempt endpoints")
        with open('/tmp/permission_debug.log', 'a') as f:
            f.write(f"❌ Path {request.path} does not match any exempt endpoints\n")
            f.write(f"User authenticated: {request.user and request.user.is_authenticated}\n")
        
        # For non-exempt endpoints, require authentication
        return request.user and request.user.is_authenticated