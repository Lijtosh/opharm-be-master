#!/usr/bin/env python
"""
Test the new public subscription plans endpoint.
"""

import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

def test_public_subscription_endpoint():
    """Test the public subscription plans endpoint."""
    
    print("🧪 Testing Public Subscription Plans Endpoint")
    print("="*60)
    
    # Test the public endpoint
    url = "http://localhost:8001/api/v1/public/subscription-plans/"
    
    try:
        print(f"🔗 Testing URL: {url}")
        response = requests.get(url)
        
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Success! Public endpoint is working.")
            data = response.json()
            
            if isinstance(data, list):
                plans = data
            else:
                plans = data.get('results', [])
            
            print(f"📋 Found {len(plans)} subscription plans:")
            
            for plan in plans:
                print(f"\n🔹 {plan['name']} ({plan['tier']})")
                print(f"   ID: {plan['id']}")
                print(f"   Price: ${plan['price_per_month']}/month")
                print(f"   Users: {plan['included_users']} included")
                print(f"   Stores: {plan['included_stores']} included")
                print(f"   Features: {len(plan['features'])} features")
                print(f"   Description: {plan.get('description', 'N/A')}")
        
        elif response.status_code == 403:
            print("❌ 403 Forbidden - Still requires authentication")
        elif response.status_code == 404:
            print("❌ 404 Not Found - Endpoint not found")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error - Make sure the server is running on port 8001")
        print("   Run: python manage.py runserver 8001")
    except Exception as e:
        print(f"❌ Error: {e}")

def test_original_endpoint():
    """Test the original admin-only endpoint for comparison."""
    
    print("\n🔍 Testing Original Admin-Only Endpoint")
    print("="*60)
    
    url = "http://localhost:8001/api/v1/subscription-plans/"
    
    try:
        print(f"🔗 Testing URL: {url}")
        response = requests.get(url)
        
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Success! Admin endpoint is working.")
        elif response.status_code == 403:
            print("❌ 403 Forbidden - Admin access required (expected)")
        elif response.status_code == 404:
            print("❌ 404 Not Found - Endpoint not found")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error - Make sure the server is running")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Main function to test the endpoints."""
    
    print("🚀 Testing Subscription Endpoints")
    print()
    
    try:
        # Test the new public endpoint
        test_public_subscription_endpoint()
        
        # Test the original endpoint for comparison
        test_original_endpoint()
        
        print("\n" + "="*60)
        print("💡 SUMMARY:")
        print("✅ Public endpoint: /api/v1/public/subscription-plans/")
        print("🔒 Admin endpoint: /api/v1/subscription-plans/ (requires admin)")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 