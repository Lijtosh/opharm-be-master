import requests
import secrets
import string
from django.conf import settings
from django.db import transaction
from .models import User, UserStore, StaffInvitation
from core.models import Store
from django.utils import timezone
import uuid

class OAuthRegistrationService:
    """Service for integrating with external OAuth server registration"""
    
    @staticmethod
    def generate_random_password(length=12):
        """Generate a secure random password"""
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    @staticmethod
    def register_user_with_oauth(email, name, provider_uuid=None, phone_number='', role='STAFF'):
        """Register user with external OAuth server"""
        try:
            # Generate random password
            password = OAuthRegistrationService.generate_random_password()
            
            # Prepare registration data according to guide specifications
            registration_data = {
                'username': email.split('@')[0] + '_' + str(uuid.uuid4())[:8],
                'email': email,
                'password': password,
                'password_confirm': password,
                'phone_number': phone_number,
                'terms_agreement': True  # Required field according to guide
            }
            
            # Add provider_uuid for staff registration
            if provider_uuid:
                registration_data['provider_uuid'] = str(provider_uuid)
            
            # Use correct endpoint based on guide
            endpoint = "/auth/register/staff/" if provider_uuid else "/auth/register/"
            
            # Make request to OAuth server
            response = requests.post(
                f"{settings.OAUTH_SERVER_URL}{endpoint}",
                json=registration_data,
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                print("OAuth registration successful:", data)
                return {
                    'success': True,
                    'uuid': data.get('uuid'),
                    'user_id': data.get('user_id'),
                    'email': data.get('email'),
                    'role': data.get('role'),
                    'redirect_url': data.get('redirect_url'),
                    'provider_uuid': data.get('provider_uuid'),  # For staff registration
                    'password': password  # Return for logging purposes
                }
            elif response.status_code == 400:
                # Handle validation errors according to guide
                try:
                    error_data = response.json()
                    return {
                        'success': False,
                        'error': 'Validation errors',
                        'details': error_data,
                        'status_code': 400
                    }
                except:
                    return {
                        'success': False,
                        'error': 'Validation errors',
                        'details': response.text,
                        'status_code': 400
                    }
            else:
                return {
                    'success': False,
                    'error': f'OAuth registration failed: {response.status_code}',
                    'details': response.text,
                    'status_code': response.status_code
                }
                
        except requests.RequestException as e:
            return {
                'success': False,
                'error': f'OAuth server connection failed: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Registration error: {str(e)}'
            }

class StaffInvitationService:
    """Service for managing staff invitations with OAuth integration"""
    
    @staticmethod
    @transaction.atomic
    def create_invitation_with_oauth_registration(invitation_data, invited_by):
        """Create staff invitation and register user with OAuth server"""
        try:
            # Get provider UUID from the inviting user (assuming they are a provider)
            provider_uuid = getattr(invited_by, 'central_id', None)
            if not provider_uuid:
                return {
                    'success': False,
                    'error': 'Provider UUID not found. Only providers can invite staff.'
                }
            
            # First, register user with OAuth server
            oauth_result = OAuthRegistrationService.register_user_with_oauth(
                email=invitation_data['email'],
                name=invitation_data['name'],
                provider_uuid=provider_uuid,
                phone_number=invitation_data.get('phone_number', ''),
                role='STAFF'
            )

            print("step 1")
            
            if not oauth_result['success']:
                return {
                    'success': False,
                    'error': oauth_result['error']
                }
            print("step 2")
            # Create local user with OAuth UUID as central_id
            user = User.objects.create(
                central_id=str(oauth_result['uuid']),
                tenant=invited_by.tenant,
                email=invitation_data['email'],
                first_name=invitation_data['name'].split()[0] if invitation_data['name'] else '',
                last_name=' '.join(invitation_data['name'].split()[1:]) if invitation_data['name'] and len(invitation_data['name'].split()) > 1 else '',
                username=f"{invitation_data['email'].split('@')[0]}_{str(uuid.uuid4())[:8]}",
                role=invitation_data['role'],
                is_active=True
            )
            print("step 3")
            
            # Assign stores to user
            store_ids = invitation_data.get('store_ids', [])
            for store_id in store_ids:
                try:
                    store = Store.objects.get(id=store_id, tenant=invited_by.tenant)
                    UserStore.objects.create(user=user, store=store)
                except Store.DoesNotExist:
                    pass
            print("step 4")
            # Create invitation record
            # invitation = StaffInvitation.objects.create(
            #     tenant=invited_by.tenant,
            #     invited_by=invited_by,
            #     email=invitation_data['email'],
            #     name=invitation_data['name'],
            #     role_id=invitation_data['role'],
            #     store_ids=store_ids,
            #     message=invitation_data.get('message', ''),
            #     status='accepted',  # Already accepted since user is created
            #     accepted_at=timezone.now(),
            #     accepted_by=invited_by
            # )
            print("step 5")
            
            return {
                'success': True,
                # 'user': user,
                # 'invitation': invitation,
                'oauth_result': oauth_result
            }
            
        except Exception as e:
            print("err: ", e)
            return {
                'success': False,
                'error': f'Failed to create invitation: {str(e)}'
            } 