#!/usr/bin/env python3
"""
Comprehensive test script using mock auth server
"""
import requests
import json
import time

# Configuration
MOCK_AUTH_URL = "http://localhost:5001"
PHARMACY_API_URL = "http://localhost:8001"
API_BASE = f"{PHARMACY_API_URL}/api/v1"

# Test user
TEST_USER = {
    'email': 'staff@pharm.com',
    'id': '0fbb62ef-946d-4645-ba29-ad17751a92b0'
}

def get_auth_token():
    """Get an auth token from the mock server"""
    try:
        response = requests.post(f"{MOCK_AUTH_URL}/auth/login", json={
            'email': TEST_USER['email']
        })
        
        if response.status_code == 200:
            data = response.json()
            return data['access_token']
        else:
            print(f"Failed to get token: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to mock auth server: {e}")
        return None

def test_auth_flow():
    """Test the complete auth flow"""
    print("Testing Authentication Flow")
    print("=" * 40)
    
    # 1. Get token from mock auth server
    print("1. Getting auth token...")
    token = get_auth_token()
    if not token:
        print("❌ Failed to get auth token")
        return None
    
    print(f"✅ Got token: {token[:20]}...")
    
    # 2. Test userinfo endpoint
    print("\n2. Testing userinfo endpoint...")
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{MOCK_AUTH_URL}/auth/userinfo", headers=headers)
    
    if response.status_code == 200:
        user_data = response.json()
        print(f"✅ User info: {user_data['email']}")
        return token
    else:
        print(f"❌ Failed to get user info: {response.status_code}")
        return None

def test_pharmacy_api(token):
    """Test pharmacy API endpoints"""
    print("\nTesting Pharmacy API")
    print("=" * 40)
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # Test auth status
    print("1. Testing auth status...")
    response = requests.get(f"{API_BASE}/auth/status/", headers=headers)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   Response: {data}")
    
    # Test user profile
    print("\n2. Testing user profile...")
    response = requests.get(f"{API_BASE}/user/profile/", headers=headers)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   User: {data.get('user', {}).get('email', 'N/A')}")
        print(f"   Tenant: {data.get('tenant', {}).get('name', 'N/A')}")
    else:
        print(f"   Error: {response.text}")
    
    # Test other endpoints
    endpoints = [
        ('users', 'Users'),
        ('stores', 'Stores'),
        ('medicines', 'Medicines'),
        ('sales', 'Sales'),
        ('suppliers', 'Suppliers'),
        ('alerts', 'Alerts'),
    ]
    
    print("\n3. Testing other endpoints...")
    for endpoint, name in endpoints:
        try:
            response = requests.get(f"{API_BASE}/{endpoint}/", headers=headers)
            status = "✅" if response.status_code == 200 else "❌"
            print(f"   {name}: {status} {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                if 'count' in data:
                    print(f"      Count: {data['count']}")
                elif isinstance(data, list):
                    print(f"      Count: {len(data)}")
        except requests.exceptions.RequestException as e:
            print(f"   {name}: ❌ Error - {e}")

def test_without_auth():
    """Test endpoints without authentication"""
    print("\nTesting Without Authentication")
    print("=" * 40)
    
    endpoints = [
        ('auth/status', 'Auth Status'),
        ('user/profile', 'User Profile'),
        ('users', 'Users'),
        ('stores', 'Stores'),
    ]
    
    for endpoint, name in endpoints:
        try:
            response = requests.get(f"{API_BASE}/{endpoint}/")
            expected_status = 401 if endpoint != 'auth/status' else 200
            status = "✅" if response.status_code == expected_status else "❌"
            print(f"   {name}: {status} {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"   {name}: ❌ Error - {e}")

def test_mock_auth_server():
    """Test the mock auth server directly"""
    print("Testing Mock Auth Server")
    print("=" * 40)
    
    # Test health endpoint
    try:
        response = requests.get(f"{MOCK_AUTH_URL}/health")
        if response.status_code == 200:
            print("✅ Mock auth server is running")
        else:
            print(f"❌ Mock auth server error: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to mock auth server: {e}")
        return False
    
    # Test login
    response = requests.post(f"{MOCK_AUTH_URL}/auth/login", json={
        'email': TEST_USER['email']
    })
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Login successful, token: {data['access_token'][:20]}...")
        return True
    else:
        print(f"❌ Login failed: {response.status_code}")
        return False

def main():
    """Main test function"""
    print("Pharmacy API Comprehensive Test")
    print("=" * 50)
    print(f"Mock Auth Server: {MOCK_AUTH_URL}")
    print(f"Pharmacy API: {PHARMACY_API_URL}")
    print(f"Test User: {TEST_USER['email']}")
    print()
    
    # Test mock auth server
    if not test_mock_auth_server():
        print("\n❌ Mock auth server is not available!")
        print("Please start the mock auth server first:")
        print("python mock_auth_server.py")
        return
    
    # Test auth flow
    token = test_auth_flow()
    if not token:
        print("\n❌ Authentication flow failed!")
        return
    
    # Test pharmacy API with auth
    test_pharmacy_api(token)
    
    # Test without auth
    test_without_auth()
    
    print("\n" + "=" * 50)
    print("Test completed!")
    print("\nNext steps:")
    print("1. If tests pass, your API is working correctly")
    print("2. If you get 403 errors, check your environment variables")
    print("3. Update your auth server URL in settings.py")
    print("4. Test with your real auth server")

if __name__ == "__main__":
    main() 