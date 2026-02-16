#!/usr/bin/env python3
"""
Test Store Header Functionality
This script tests the X-Store-Code header functionality with the mock auth server
"""
import requests
import json
import time
import sys

# Configuration
MOCK_AUTH_URL = "http://localhost:5001"
PHARMACY_API_URL = "http://localhost:8001"
TEST_USER_EMAIL = "staff@pharm.com"

def get_auth_token():
    """Get authentication token from mock auth server"""
    try:
        response = requests.post(f"{MOCK_AUTH_URL}/auth/login", json={
            "email": TEST_USER_EMAIL
        })
        
        if response.status_code == 200:
            data = response.json()
            return data.get('access_token')
        else:
            print(f"❌ Failed to get auth token: {response.status_code}")
            print(response.text)
            return None
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to mock auth server. Make sure it's running on port 5001")
        return None

def test_endpoint(url, headers, expected_status, description):
    """Test an endpoint with given headers"""
    print(f"\n🔍 Testing: {description}")
    print(f"   URL: {url}")
    print(f"   Headers: {headers}")
    
    try:
        response = requests.get(url, headers=headers)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == expected_status:
            print(f"   ✅ Expected status {expected_status}")
        else:
            print(f"   ❌ Expected status {expected_status}, got {response.status_code}")
        
        if response.text:
            try:
                data = response.json()
                print(f"   Response: {json.dumps(data, indent=2)}")
            except:
                print(f"   Response: {response.text}")
        
        return response.status_code == expected_status
    except requests.exceptions.ConnectionError:
        print(f"   ❌ Cannot connect to pharmacy API. Make sure it's running on port 8000")
        return False

def test_store_header_functionality():
    """Test the store header functionality"""
    print("🧪 Testing Store Header Functionality")
    print("=" * 50)
    
    # Get auth token
    print("\n1️⃣ Getting authentication token...")
    token = get_auth_token()
    if not token:
        print("❌ Cannot proceed without auth token")
        return False
    
    print(f"✅ Got token: {token[:20]}...")
    
    # Base headers
    base_headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test cases
    test_cases = [
        # Test 1: Endpoint that requires store context - NO HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/inventory/medicines/",
            "headers": base_headers,
            "expected_status": 400,
            "description": "Inventory endpoint WITHOUT store header (should fail)"
        },
        
        # Test 2: Endpoint that requires store context - WITH HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/inventory/medicines/",
            "headers": {**base_headers, "X-Store-Code": "MAINPH001"},
            "expected_status": 200,
            "description": "Inventory endpoint WITH store header (should work)"
        },
        
        # Test 3: Exempt endpoint - NO HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/user/profile/",
            "headers": base_headers,
            "expected_status": 200,
            "description": "User profile endpoint WITHOUT store header (should work - exempt)"
        },
        
        # Test 4: Exempt endpoint - WITH HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/user/profile/",
            "headers": {**base_headers, "X-Store-Code": "MAIN001"},
            "expected_status": 200,
            "description": "User profile endpoint WITH store header (should work - exempt)"
        },
        
        # Test 5: Sales endpoint - NO HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/sales/sales/",
            "headers": base_headers,
            "expected_status": 400,
            "description": "Sales endpoint WITHOUT store header (should fail)"
        },
        
        # Test 6: Sales endpoint - WITH HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/sales/sales/",
            "headers": {**base_headers, "X-Store-Code": "MAINPH001"},
            "expected_status": 200,
            "description": "Sales endpoint WITH store header (should work)"
        },
        
        # Test 7: Alerts endpoint - NO HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/alerts/alerts/",
            "headers": base_headers,
            "expected_status": 400,
            "description": "Alerts endpoint WITHOUT store header (should fail)"
        },
        
        # Test 8: Alerts endpoint - WITH HEADER
        {
            "url": f"{PHARMACY_API_URL}/api/v1/alerts/alerts/",
            "headers": {**base_headers, "X-Store-Code": "MAINPH001"},
            "expected_status": 200,
            "description": "Alerts endpoint WITH store header (should work)"
        },
        
        # Test 9: Invalid store code
        {
            "url": f"{PHARMACY_API_URL}/api/v1/inventory/medicines/",
            "headers": {**base_headers, "X-Store-Code": "INVALID123"},
            "expected_status": 400,
            "description": "Inventory endpoint WITH invalid store code (should fail)"
        },
        
        # Test 10: Exempt endpoint - suppliers
        {
            "url": f"{PHARMACY_API_URL}/api/v1/suppliers/suppliers/",
            "headers": base_headers,
            "expected_status": 200,
            "description": "Suppliers endpoint WITHOUT store header (should work - exempt)"
        },
    ]
    
    # Run tests
    passed = 0
    total = len(test_cases)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"Test {i}/{total}")
        success = test_endpoint(
            test_case["url"],
            test_case["headers"],
            test_case["expected_status"],
            test_case["description"]
        )
        
        if success:
            passed += 1
        else:
            print(f"   ❌ Test {i} FAILED")
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! Store header functionality is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return passed == total

def test_middleware_debug():
    """Test middleware debugging by adding debug output"""
    print("\n🔧 Testing Middleware Debug Output")
    print("=" * 50)
    
    # Get auth token
    token = get_auth_token()
    if not token:
        return False
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Store-Code": "MAIN001"
    }
    
    print("Testing with store header...")
    try:
        response = requests.get(f"{PHARMACY_API_URL}/api/v1/inventory/medicines/", headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("🚀 Store Header Test Suite")
    print("=" * 50)
    
    # Check if servers are running
    print("Checking server availability...")
    
    try:
        auth_response = requests.get(f"{MOCK_AUTH_URL}/health", timeout=2)
        print(f"✅ Mock Auth Server: {auth_response.status_code}")
    except:
        print("❌ Mock Auth Server not available. Run: python mock_auth_server.py")
        sys.exit(1)
    
    try:
        api_response = requests.get(f"{PHARMACY_API_URL}/api/schema/", timeout=2)
        print(f"✅ Pharmacy API: {api_response.status_code}")
    except:
        print("❌ Pharmacy API not available. Make sure Django server is running")
        sys.exit(1)
    
    # Run tests
    success = test_store_header_functionality()
    
    if not success:
        print("\n🔧 Running debug test...")
        test_middleware_debug()
    
    print("\n" + "="*60)
    print("Test completed!") 