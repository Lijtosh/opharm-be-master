#!/usr/bin/env python
"""
Example implementation of staff registration using the updated OAuth service
This follows the User Registration Guide specifications
"""

import requests
import json
import uuid
from users.services import OAuthRegistrationService, StaffInvitationService

class StaffRegistrationExample:
    """Example class demonstrating staff registration according to the guide"""
    
    def __init__(self, oauth_server_url="http://localhost:8000"):
        self.oauth_server_url = oauth_server_url
    
    def register_staff_directly(self, staff_data):
        """
        Register staff directly using the OAuth server endpoint
        This follows the guide's /auth/register/staff/ endpoint
        """
        print("=== Direct Staff Registration ===")
        
        # Prepare request according to guide
        registration_data = {
            "username": staff_data['username'],
            "email": staff_data['email'],
            "password": staff_data['password'],
            "password_confirm": staff_data['password_confirm'],
            "phone_number": staff_data.get('phone_number', ''),
            "provider_uuid": staff_data['provider_uuid'],
            "terms_agreement": True  # Required field
        }
        
        try:
            response = requests.post(
                f"{self.oauth_server_url}/auth/register/staff/",
                json=registration_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                print("✅ Staff Registration Successful!")
                print(f"   UUID: {data['uuid']}")
                print(f"   User ID: {data['user_id']}")
                print(f"   Email: {data['email']}")
                print(f"   Role: {data['role']}")
                print(f"   Provider UUID: {data.get('provider_uuid')}")
                print(f"   Redirect URL: {data.get('redirect_url')}")
                return data
            else:
                print(f"❌ Staff Registration Failed: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error Details: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"   Error Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Registration Error: {str(e)}")
            return None
    
    def register_staff_via_service(self, invitation_data, invited_by):
        """
        Register staff using the updated service layer
        This uses the StaffInvitationService with OAuth integration
        """
        print("=== Staff Registration via Service ===")
        
        try:
            result = StaffInvitationService.create_invitation_with_oauth_registration(
                invitation_data=invitation_data,
                invited_by=invited_by
            )
            
            if result['success']:
                print("✅ Staff Registration via Service Successful!")
                print(f"   OAuth Result: {result.get('oauth_result', {})}")
                return result
            else:
                print(f"❌ Staff Registration via Service Failed: {result['error']}")
                return None
                
        except Exception as e:
            print(f"❌ Service Error: {str(e)}")
            return None

def example_usage():
    """Example usage following the guide specifications"""
    
    # Example 1: Direct OAuth server registration
    print("Example 1: Direct Staff Registration")
    print("=" * 50)
    
    staff_registration = StaffRegistrationExample()
    
    # Sample staff data according to guide
    staff_data = {
        "username": "nurse_jane",
        "email": "jane@hospital.com",
        "password": "NursePass123!",
        "password_confirm": "NursePass123!",
        "phone_number": "+1234567890",
        "provider_uuid": "550e8400-e29b-41d4-a716-446655440002"  # Existing provider UUID
    }
    
    # Register staff directly
    result = staff_registration.register_staff_directly(staff_data)
    
    if result:
        print("\n✅ Registration successful!")
        print(f"Staff can now login with:")
        print(f"  Email: {result['email']}")
        print(f"  Password: {staff_data['password']}")
        print(f"  Redirect URL: {result.get('redirect_url', '/auth/dashboard/')}")
    
    print("\n" + "=" * 50)
    print("Example 2: Error Handling")
    print("=" * 50)
    
    # Example with validation errors
    invalid_staff_data = {
        "username": "invalid_user",
        "email": "invalid-email",  # Invalid email
        "password": "weak",  # Weak password
        "password_confirm": "different",  # Mismatched passwords
        "provider_uuid": "invalid-uuid",  # Invalid provider UUID
        "terms_agreement": False  # Not agreed to terms
    }
    
    print("Testing with invalid data...")
    error_result = staff_registration.register_staff_directly(invalid_staff_data)
    
    print("\n" + "=" * 50)
    print("Example 3: Using the Service Layer")
    print("=" * 50)
    
    # Example using the service layer (requires a User object as invited_by)
    # This would typically be called from a view or management command
    print("Service layer integration would be used in views or management commands")
    print("See users/views.py for implementation examples")

if __name__ == "__main__":
    example_usage()
