import os
import requests
import logging
from django.conf import settings
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from users.models import User, UserStore
from core.models import Store
from django.db import connection
from core.models import TenantSubscription
from .store_context import StoreContext

logger = logging.getLogger(__name__)

class CSRFExemptMiddleware:
    """
    Middleware to exempt certain endpoints from CSRF protection
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Check if this endpoint is exempt from CSRF
        csrf_exempt_endpoints = getattr(settings, 'CSRF_EXEMPT_ENDPOINTS', [])
        for endpoint in csrf_exempt_endpoints:
            if request.path.startswith(endpoint):
                # This endpoint is exempt from CSRF
                request._dont_enforce_csrf_checks = True
                break
        
        response = self.get_response(request)
        return response

class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tenant_id = request.headers.get('X-Tenant-ID')
        if tenant_id:
            with connection.cursor() as cursor:
                cursor.execute(f"SET search_path TO tenant_{tenant_id}")
        
        response = self.get_response(request)
        return response

class CustomAuthenticationMiddleware:
    """
    Middleware to handle custom OAuth2 authentication before Django's auth middleware.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Check if this endpoint is exempt from authentication
        exempt_endpoints = getattr(settings, 'AUTHENTICATION_EXEMPT_ENDPOINTS', [])
        for endpoint in exempt_endpoints:
            if request.path.startswith(endpoint):
                # This endpoint is exempt from authentication
                with open('/tmp/middleware_debug.log', 'a') as f:
                    f.write(f"🔍 CustomAuthMiddleware: Exempt endpoint: {request.path}\n")
                print(f"🔍 CustomAuthMiddleware: Exempt endpoint: {request.path}")
                response = self.get_response(request)
                return response
        
        # Check for Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            
            try:
                response = requests.get(
                    settings.AUTH_USERINFO_URL,
                    headers={'Authorization': f'Bearer {token}'}
                )
                print(response)
                if response.status_code == 200:
                    user_data = response.json()
                    print(f"whichone: {user_data}")
                    # Try to find existing user
                    try:
                        user = User.objects.get(central_id=user_data['id'])
                        print("user", user)

                        # Set the user on the request
                        request.user = user
                        # Set the backend to make Django recognize it as authenticated
                        user.backend = 'django.contrib.auth.backends.ModelBackend'
                        
                        # Write to log for debugging
                        with open('/tmp/middleware_debug.log', 'a') as f:
                            f.write(f"🔍 CustomAuthMiddleware: User authenticated: {user.email}\n")
                        
                        print(f"🔍 CustomAuthMiddleware: User authenticated: {user.email}")
                    except User.DoesNotExist:
                        # User not found
                        with open('/tmp/middleware_debug.log', 'a') as f:
                            f.write(f"🔍 CustomAuthMiddleware: User not found: {user_data['id']}\n")
                        print(f"🔍 CustomAuthMiddleware: User not found: {user_data['id']}")
                        
            except Exception as e:
                with open('/tmp/middleware_debug.log', 'a') as f:
                    f.write(f"🔍 CustomAuthMiddleware: Error: {str(e)}\n")
                print(f"🔍 CustomAuthMiddleware: Error: {str(e)}")
        
        response = self.get_response(request)
        return response

class StoreContextMiddleware:
    """
    Middleware to handle store context from X-Store-Code header.
    Automatically sets the current store context for the user.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Write to a log file for debugging
        with open('/tmp/middleware_debug.log', 'a') as f:
            f.write(f"🔍 StoreContextMiddleware: CALLED\n")
            f.write(f"PATH: {request.path}\n")
            f.write(f"USER: {getattr(request, 'user', 'NO_USER')}\n")
        
        # print("🔍 StoreContextMiddleware: CALLED")
        # print("PATH:", request.path)
        # print("USER:", getattr(request, 'user', 'NO_USER'))
        
        # Check if user is authenticated (either through Django or our custom auth)
        user_authenticated = False
        if hasattr(request, 'user') and request.user:
            user_authenticated = True
            print(f"   User: {request.user}")
        elif hasattr(request, 'user') and hasattr(request.user, 'central_id'):
            # Our custom authentication set the user but Django doesn't recognize it as authenticated
            user_authenticated = True
            print(f"   User (custom auth): {request.user}")
        
        if user_authenticated:
            store_header = getattr(settings, 'STORE_CONTEXT_HEADER', 'X-Store-Code')
            store_code = request.headers.get(store_header)
            # print(f"   Store header '{store_header}': {store_code}")
            
            if store_code:
                # Set store context from header
                store = StoreContext.set_current_store(request.user.id, store_code)
                print(f"   Store lookup result: {store}")
                if store:
                    request.current_store = store
                    # print(f"   ✅ Store context set: {store}")
                else:
                    request.store_not_found = True
                    # print(f"   ❌ Store not found: {store_code}")
            else:
                print(f"   ⚠️  No store header provided")
        else:
            print(f"   ⚠️  User not authenticated")
        
        response = self.get_response(request)
        return response

class SubscriptionLimitMiddleware(MiddlewareMixin):
    """
    Middleware to enforce subscription tier limits for users and stores per tenant.
    Blocks creation if limits are exceeded.
    """
    def process_request(self, request):
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated or not hasattr(user, 'tenant'):
            return None  # Not authenticated or not a tenant user

        # Get subscription
        try:
            subscription = TenantSubscription.objects.get(tenant=user.tenant)
        except TenantSubscription.DoesNotExist:
            return JsonResponse({'error': 'No active subscription for tenant.'}, status=403)
        
        # Check if subscription is active (includes trial expiration check)
        if not subscription.is_subscription_active():
            return JsonResponse({
                'error': 'Subscription expired',
                'message': 'Your subscription has expired. Please upgrade to continue using the service.',
                'status': subscription.status,
                'expired_at': subscription.current_period_end.isoformat(),
                'code': 'SUBSCRIPTION_EXPIRED'
            }, status=403)

        # Only enforce limits on POST/PUT/PATCH requests (creation/modification)
        if request.method not in ['POST', 'PUT', 'PATCH']:
            return None

        # Only enforce for user and store creation endpoints
        path = request.path.lower()
        if not (
            path.endswith('/users/') or path.endswith('/stores/')
        ):
            return None

        # Enforce user limit
        if path.endswith('/users/'):
            user_count = User.objects.filter(tenant=user.tenant, is_active=True).count()
            allowed = subscription.users_limit + subscription.extra_users
            if user_count >= allowed:
                return JsonResponse({
                    'error': f'User limit reached for your subscription plan ({allowed} users). Please upgrade your plan.'
                }, status=403)

        # Enforce store limit
        if path.endswith('/stores/'):
            store_count = Store.objects.filter(tenant=user.tenant, is_active=True).count()
            allowed = subscription.stores_limit + subscription.extra_stores
            if store_count >= allowed:
                return JsonResponse({
                    'error': f'Store limit reached for your subscription plan ({allowed} stores). Please upgrade your plan.'
                }, status=403)

        return None


class StoreContextValidationMiddleware:
    """
    Middleware to validate store context for endpoints that require it.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        print(f"🔍 StoreContextValidationMiddleware: Processing {request.path}")
        
        # Check if this endpoint is exempt from store context requirement
        path = request.path
        exempt_endpoints = getattr(settings, 'STORE_CONTEXT_EXEMPT_ENDPOINTS', [])
        # print(f"   Exempt endpoints: {exempt_endpoints}")
        
        # Check if this path is exempt from store context requirement
        is_exempt = False
        for endpoint in exempt_endpoints:
            if path.startswith(endpoint):
                is_exempt = True
                # print(f"   ✅ Path is exempt (matches: {endpoint})")
                break
        
        if not is_exempt:
            # print(f"   ❌ Path is NOT exempt")
            if not hasattr(request, 'current_store'):
                # print(f"   ❌ No store context found - returning error")
                return JsonResponse({
                    'error': 'Store context required',
                    'message': f'Please include {getattr(settings, "STORE_CONTEXT_HEADER", "X-Store-Code")} header',
                    'code': 'STORE_CONTEXT_REQUIRED'
                }, status=400)
            else:
                print(f"   ✅ Store context found: {request.current_store}")
        else:
            print(f"   ✅ Path is exempt - no store context required")
        
        # Check if store was not found when header was provided
        if hasattr(request, 'store_not_found'):
            print(f"   ❌ Store not found error - returning error")
            return JsonResponse({
                'error': 'Invalid store code',
                'message': 'The provided store code does not exist or is not active',
                'code': 'INVALID_STORE_CODE'
            }, status=400)
        
        response = self.get_response(request)
        return response

class AuthenticationMiddleware:
    """
    Middleware to always use the public schema for authentication and set user/tenant on the request.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        from users.models import User
        import requests
        from rest_framework.exceptions import AuthenticationFailed
        from django.db import connection
        
        # Check if this endpoint is exempt from authentication
        exempt_endpoints = getattr(settings, 'AUTHENTICATION_EXEMPT_ENDPOINTS', [])
        for endpoint in exempt_endpoints:
            if request.path.startswith(endpoint):
                # This endpoint is exempt from authentication
                with open('/tmp/middleware_debug.log', 'a') as f:
                    f.write(f"🔍 AuthenticationMiddleware: Exempt endpoint: {request.path}\n")
                print(f"🔍 AuthenticationMiddleware: Exempt endpoint: {request.path}")
                response = self.get_response(request)
                return response
        
        # Always use public schema for authentication
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO public")
            auth_header = request.META.get('HTTP_AUTHORIZATION')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                try:
                    response = requests.get(
                        settings.AUTH_USERINFO_URL,
                        headers={'Authorization': f'Bearer {token}'}
                    )
                    if response.status_code != 200:
                        raise AuthenticationFailed('Invalid token')
                    user_data = response.json()
                    try:
                        user = User.objects.get(central_id=user_data['id'])
                        request.user = user
                        request.tenant = user.tenant
                        user.backend = 'django.contrib.auth.backends.ModelBackend'
                    except User.DoesNotExist:
                        request.user = None
                        request.tenant = None
                        request.oauth_user_data = user_data
                        request.requires_signup = True
                except Exception:
                    request.user = None
                    request.tenant = None
            else:
                request.user = None
                request.tenant = None
        response = self.get_response(request)
        return response

class TenantContextMiddleware:
    """
    Middleware to set the search_path to the user's tenant schema after authentication.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.db import connection
        # Set tenant schema if user is authenticated and has a tenant
        if hasattr(request, 'user') and request.user and hasattr(request.user, 'tenant') and request.user.tenant:
            schema_name = request.user.tenant.schema_name
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
        response = self.get_response(request)
        return response