#!/usr/bin/env python
"""
Test script to demonstrate OAuth integration with staff invitations
"""
import requests
import json
import uuid

def test_oauth_registration():
    """Test OAuth registration directly"""
    print("=== Testing OAuth Registration ===")
    
    # Generate unique email
    unique_email = f"teststaff{uuid.uuid4().hex[:8]}@example.com"
    
    registration_data = {
        'username': f"testuser_{uuid.uuid4().hex[:8]}",
        'email': unique_email,
        'password': 'testpass123',
        'password_confirm': 'testpass123',
        'role': 'staff',
        'phone_number': ''
    }
    
    try:
        response = requests.post(
            'http://localhost:8000/register/',
            json=registration_data,
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ OAuth Registration Successful!")
            print(f"   UUID: {data['uuid']}")
            print(f"   User ID: {data['user_id']}")
            print(f"   Email: {data['email']}")
            print(f"   Role: {data['role']}")
            return data
        else:
            print(f"❌ OAuth Registration Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ OAuth Registration Error: {str(e)}")
        return None

def test_staff_invitation_with_oauth():
    """Test staff invitation with OAuth integration"""
    print("\n=== Testing Staff Invitation with OAuth ===")
    
    # Generate unique email
    unique_email = f"invitedstaff{uuid.uuid4().hex[:8]}@example.com"
    
    invitation_data = {
        'email': unique_email,
        'name': 'Invited Staff User',
        'role': 'manager',
        'store_ids': ['550e8400-e29b-41d4-a716-446655440002']
    }
    
    try:
        response = requests.post(
            'http://localhost:8001/api/v1/staff-invitations/',
            json=invitation_data,
            headers={
                'Content-Type': 'application/json',
                'X-Store-Code': 'MAIN001',
                'Authorization': 'Bearer test-token-admin'
            },
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ Staff Invitation with OAuth Successful!")
            print(f"   Message: {data['message']}")
            print(f"   User ID: {data['user']['id']}")
            print(f"   Email: {data['user']['email']}")
            print(f"   OAuth UUID: {data['oauth_registration']['uuid']}")
            return data
        else:
            print(f"❌ Staff Invitation Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Staff Invitation Error: {str(e)}")
        return None

def test_users_endpoint_with_oauth():
    """Test users endpoint with OAuth registration"""
    print("\n=== Testing Users Endpoint with OAuth ===")
    
    # Generate unique email
    unique_email = f"userendpoint{uuid.uuid4().hex[:8]}@example.com"
    
    user_data = {
        'email': unique_email,
        'first_name': 'John',
        'last_name': 'Doe',
        'role': 'manager',
        'store_ids': ['550e8400-e29b-41d4-a716-446655440002'],
        'register_with_oauth': True  # Enable OAuth registration
    }
    
    try:
        response = requests.post(
            'http://localhost:8001/api/v1/users/',
            json=user_data,
            headers={
                'Content-Type': 'application/json',
                'X-Store-Code': 'MAIN001',
                'Authorization': 'Bearer test-token-admin'
            },
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ Users Endpoint with OAuth Successful!")
            print(f"   Message: {data['message']}")
            print(f"   User ID: {data['user']['id']}")
            print(f"   Email: {data['user']['email']}")
            print(f"   OAuth UUID: {data['oauth_registration']['uuid']}")
            return data
        else:
            print(f"❌ Users Endpoint Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Users Endpoint Error: {str(e)}")
        return None

def main():
    """Run all tests"""
    print("🚀 Testing OAuth Integration with Staff Invitations and Users Endpoint")
    print("=" * 70)
    
    # Test 1: Direct OAuth registration
    oauth_result = test_oauth_registration()
    
    # Test 2: Staff invitation with OAuth integration
    invitation_result = test_staff_invitation_with_oauth()
    
    # Test 3: Users endpoint with OAuth integration
    users_result = test_users_endpoint_with_oauth()
    
    print("\n" + "=" * 70)
    print("📋 Summary:")
    
    if oauth_result:
        print("✅ OAuth registration is working correctly")
    else:
        print("❌ OAuth registration has issues")
    
    if invitation_result:
        print("✅ Staff invitation with OAuth integration is working")
    else:
        print("❌ Staff invitation with OAuth integration has issues")
    
    if users_result:
        print("✅ Users endpoint with OAuth integration is working")
    else:
        print("❌ Users endpoint with OAuth integration has issues")
    
    print("\n🎯 Key Benefits of This Integration:")
    print("1. Users are automatically registered with OAuth server")
    print("2. OAuth UUID is used as central_id for local user")
    print("3. Proper authentication flow from the start")
    print("4. No manual OAuth ID assignment needed")
    print("5. Secure password generation and management")
    print("6. Both staff invitations and direct user creation support OAuth")

if __name__ == "__main__":
    main() 