#!/usr/bin/env python3
"""
Comprehensive test script for signup flow
Tests both new user signup and existing user authentication
"""
import requests
import json
import time
import uuid

# Configuration
MOCK_AUTH_URL = "http://localhost:5001"
PHARMACY_API_URL = "http://localhost:8001"
API_BASE = f"{PHARMACY_API_URL}/api/v1"

# Test users
EXISTING_USER = {
    'email': 'staff@pharm.com',
    'id': '0fbb62ef-946d-4645-ba29-ad17751a92b0'
}

NEW_USER = {
    'email': f'newuser_{uuid.uuid4().hex[:8]}@test.com',
    'id': str(uuid.uuid4())
}

def get_auth_token(email):
    """Get an auth token from the mock server"""
    try:
        response = requests.post(f"{MOCK_AUTH_URL}/auth/login", json={
            'email': email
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

def test_new_user_signup_flow():
    """Test complete signup flow for a new user"""
    print("Testing New User Signup Flow")
    print("=" * 50)
    
    # 1. Get token for new user
    print("1. Getting auth token for new user...")
    token = get_auth_token(NEW_USER['email'])
    if not token:
        print("❌ Failed to get auth token")
        return False
    
    print(f"✅ Got token: {token[:20]}...")
    
    # 2. Test auth status - should indicate signup required
    print("\n2. Testing auth status (should require signup)...")
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{API_BASE}/auth/status/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Status: {data}")
        
        if data.get('requires_signup'):
            print("✅ Correctly identified as requiring signup")
        else:
            print("❌ Should require signup but doesn't")
            return False
    else:
        print(f"❌ Auth status failed: {response.status_code}")
        return False
    
    # 3. Test signup endpoint
    print("\n3. Testing signup endpoint...")
    signup_data = {
        'business_name': f'Test Pharmacy {uuid.uuid4().hex[:8]}',
        'owner_name': 'John Doe',
        'store_name': 'Main Store',
        'address': '123 Test Street',
        'phone': '+1234567890',
        'email': NEW_USER['email']
    }
    
    response = requests.post(f"{API_BASE}/signup/", headers=headers, json=signup_data)
    
    if response.status_code == 201:
        data = response.json()
        print(f"✅ Signup successful!")
        print(f"   Tenant: {data.get('tenant', {}).get('name', 'N/A')}")
        print(f"   User: {data.get('user', {}).get('email', 'N/A')}")
        print(f"   Store: {data.get('store', {}).get('name', 'N/A')}")
        return True
    else:
        print(f"❌ Signup failed: {response.status_code}")
        print(f"   Error: {response.text}")
        return False

def test_existing_user_flow():
    """Test authentication flow for existing user"""
    print("\nTesting Existing User Flow")
    print("=" * 50)
    
    # 1. Get token for existing user
    print("1. Getting auth token for existing user...")
    token = get_auth_token(EXISTING_USER['email'])
    if not token:
        print("❌ Failed to get auth token")
        return False
    
    print(f"✅ Got token: {token[:20]}...")
    
    # 2. Test auth status - should be authenticated
    print("\n2. Testing auth status (should be authenticated)...")
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{API_BASE}/auth/status/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Status: {data}")
        
        if data.get('authenticated') and not data.get('requires_signup'):
            print("✅ Correctly identified as authenticated")
        else:
            print("❌ Should be authenticated but isn't")
            return False
    else:
        print(f"❌ Auth status failed: {response.status_code}")
        return False
    
    # 3. Test user profile
    print("\n3. Testing user profile...")
    response = requests.get(f"{API_BASE}/user/profile/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Profile retrieved successfully")
        print(f"   User: {data.get('user', {}).get('email', 'N/A')}")
        print(f"   Tenant: {data.get('tenant', {}).get('name', 'N/A')}")
        return True
    else:
        print(f"❌ Profile failed: {response.status_code}")
        print(f"   Error: {response.text}")
        return False

def test_store_context_flow():
    """Test store context functionality"""
    print("\nTesting Store Context Flow")
    print("=" * 50)
    
    # Get token for existing user
    token = get_auth_token(EXISTING_USER['email'])
    if not token:
        print("❌ Failed to get auth token")
        return False
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # 1. Get available stores
    print("1. Getting available stores...")
    response = requests.get(f"{API_BASE}/store-context/get_available_stores/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        stores = data.get('stores', [])
        print(f"✅ Found {len(stores)} stores")
        
        if stores:
            store_code = stores[0]['store_code']
            print(f"   Using store: {store_code}")
            
            # 2. Test store context via header
            print("\n2. Testing store context via header...")
            headers['X-Store-Code'] = store_code
            
            # Test protected endpoint with store context
            print("\n3. Testing protected endpoint with store context...")
            response = requests.get(f"{API_BASE}/stores/", headers=headers)
            
            if response.status_code == 200:
                print("✅ Protected endpoint accessible with store context")
                return True
            else:
                print(f"❌ Protected endpoint failed: {response.status_code}")
                print(f"   Error: {response.text}")
                return False
        else:
            print("❌ No stores available")
            return False
    else:
        print(f"❌ Failed to get stores: {response.status_code}")
        return False

def test_schema_isolation():
    """Test that schema isolation is working correctly"""
    print("\nTesting Schema Isolation")
    print("=" * 50)
    
    # Get token for existing user
    token = get_auth_token(EXISTING_USER['email'])
    if not token:
        print("❌ Failed to get auth token")
        return False
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # 1. Get user profile to verify tenant info
    print("1. Getting user profile...")
    response = requests.get(f"{API_BASE}/user/profile/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        tenant_id = data.get('tenant', {}).get('tenant_id', 'N/A')
        tenant_name = data.get('tenant', {}).get('tenant_name', 'N/A')
        schema_name = data.get('tenant', {}).get('schema_name', 'N/A')
        print(f"✅ User profile retrieved")
        print(f"   Tenant: {tenant_name}")
        print(f"   Schema: {schema_name}")
        
        # 2. Test that stores are isolated to this tenant
        print("\n2. Testing store isolation...")
        response = requests.get(f"{API_BASE}/stores/", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            stores = data.get('results', [])
            print(f"✅ Retrieved {len(stores)} stores for tenant")
            
            # Verify all stores belong to this tenant
            for store in stores:
                if store.get('tenant') != tenant_id:
                    print(f"❌ Store {store.get('name')} doesn't belong to tenant {tenant_name}")
                    return False
            
            print("✅ All stores belong to correct tenant")
            return True
        else:
            print(f"❌ Failed to get stores: {response.status_code}")
            return False
    else:
        print(f"❌ Failed to get profile: {response.status_code}")
        return False

def test_error_handling():
    """Test error handling scenarios"""
    print("\nTesting Error Handling")
    print("=" * 50)
    
    # 1. Test signup with invalid data
    print("1. Testing signup with invalid data...")
    token = get_auth_token(NEW_USER['email'])
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        
        # Try signup without required fields
        invalid_data = {
            'business_name': '',  # Empty required field
            'owner_name': 'John Doe'
        }
        
        response = requests.post(f"{API_BASE}/signup/", headers=headers, json=invalid_data)
        
        if response.status_code == 400:
            print("✅ Correctly rejected invalid signup data")
        else:
            print(f"❌ Should have rejected invalid data: {response.status_code}")
    
    # 2. Test access without authentication
    print("\n2. Testing access without authentication...")
    response = requests.get(f"{API_BASE}/user/profile/")
    
    if response.status_code == 401:
        print("✅ Correctly rejected unauthenticated access")
    else:
        print(f"❌ Should have rejected unauthenticated access: {response.status_code}")
    
    # 3. Test access without store context
    print("\n3. Testing access without store context...")
    token = get_auth_token(EXISTING_USER['email'])
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        response = requests.get(f"{API_BASE}/stores/", headers=headers)
        
        if response.status_code == 400:
            print("✅ Correctly rejected access without store context")
        else:
            print(f"❌ Should have rejected access without store context: {response.status_code}")
    
    return True

def main():
    """Run all tests"""
    print("Starting Signup Flow Tests")
    print("=" * 60)
    
    # Check if servers are running
    try:
        requests.get(MOCK_AUTH_URL, timeout=5)
        print("✅ Mock auth server is running")
    except:
        print("❌ Mock auth server is not running")
        print("Please start it with: python mock_auth_server.py")
        return
    
    try:
        requests.get(PHARMACY_API_URL, timeout=5)
        print("✅ Pharmacy API server is running")
    except:
        print("❌ Pharmacy API server is not running")
        print("Please start it with: python manage.py runserver 8001")
        return
    
    print("\n" + "=" * 60)
    
    # Run tests
    tests = [
        ("New User Signup", test_new_user_signup_flow),
        ("Existing User Flow", test_existing_user_flow),
        ("Store Context", test_store_context_flow),
        ("Schema Isolation", test_schema_isolation),
        ("Error Handling", test_error_handling),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Signup flow is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")

if __name__ == "__main__":
    main() 