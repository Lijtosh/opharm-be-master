import requests
import logging
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
from users.models import User
from django.db import connection
from .services import SignupService

logger = logging.getLogger(__name__)

class OAuth2Authentication(BaseAuthentication):
    def authenticate(self, request):
        logger.info(f"🔍 OAuth2Authentication: Processing {request.path}")
        
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or not auth_header.startswith('Bearer '):
            logger.info(f"🔍 OAuth2Authentication: No Bearer token found for {request.path}")
            return None
        
        token = auth_header.split(' ')[1]
        logger.info(f"🔍 OAuth2Authentication: Token found, checking with OAuth server")
        logger.info(f"🔍 OAuth2Authentication: OAuth server URL: {settings.AUTH_USERINFO_URL}")
        
        try:
            # Always use public schema for authentication
            with connection.cursor() as cursor:
                cursor.execute("SET search_path TO public")
                logger.info(f"🔍 OAuth2Authentication: Set search_path to public")
                
                logger.info(f"🔍 OAuth2Authentication: Making request to OAuth server...")
                response = requests.get(
                    settings.AUTH_USERINFO_URL,
                    headers={'Authorization': f'Bearer {token}'}
                )
                logger.info(f"🔍 OAuth2Authentication: OAuth server response status: {response.status_code}")
                
                if response.status_code != 200:
                    logger.warning(f"🔍 OAuth2Authentication: Invalid token, status: {response.status_code}")
                    raise AuthenticationFailed('Invalid token')
                
                user_data = response.json()
                logger.info(f"🔍 OAuth2Authentication: OAuth server returned user data: {user_data}")
                
                # Try to find existing user in public schema
                try:
                    user = User.objects.get(central_id=user_data['id'])
                    logger.info(f"🔍 OAuth2Authentication: Found existing user: {user.email}")
                    # Set the user on the request for Django's middleware
                    request.user = user
                    # Also set the backend to make Django recognize it as authenticated
                    user.backend = 'django.contrib.auth.backends.ModelBackend'
                    return (user, token)
                except User.DoesNotExist:
                    # New user - check if they need to complete signup
                    logger.info(f"🔍 OAuth2Authentication: User not found, requires signup: {user_data.get('email', 'unknown')}")
                    request.oauth_user_data = user_data
                    request.requires_signup = True
                    return (None, token)
                    
        except requests.RequestException as e:
            logger.error(f"🔍 OAuth2Authentication: RequestException: {e}")
            raise AuthenticationFailed('OAuth server unavailable', code=401)
        except Exception as e:
            logger.error(f"🔍 OAuth2Authentication: Unexpected error: {e}")
            raise AuthenticationFailed(f'Authentication error: {str(e)}', code=401)

class SignupRequiredAuthentication(BaseAuthentication):
    """Allow access to signup endpoint and auth status for new users"""
    def authenticate(self, request):
        logger.info(f"🔍 SignupRequiredAuthentication: Processing {request.path}")
        
        # Allow access to auth status endpoint for unauthenticated users
        if request.path == '/api/v1/auth/status/':
            logger.info(f"🔍 SignupRequiredAuthentication: Allowing access to auth status endpoint")
            return (None, None)  # Allow access to auth status check
        
        # Allow access to signup flow for users who need to complete signup
        if hasattr(request, 'requires_signup') and request.requires_signup:
            logger.info(f"🔍 SignupRequiredAuthentication: Allowing access to signup flow")
            return (None, None)  # Allow access to signup flow
        
        logger.info(f"🔍 SignupRequiredAuthentication: No special access granted")
        return None