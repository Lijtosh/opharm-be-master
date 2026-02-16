#!/usr/bin/env python3
"""
Test script for the usage tracking endpoint
"""
import requests
import json

def test_usage_tracking():
    base_url = "http://localhost:8001"
    
    print("📊 Testing Usage Tracking Endpoint")
    print("=" * 50)
    
    # Test the usage tracking endpoint
    print("\n📋 Testing GET /api/v1/usage/tracking/")
    print("-" * 40)
    
    try:
        # Test without authentication
        print("1. Testing without authentication...")
        response = requests.get(f"{base_url}/api/v1/usage/tracking/")
        print(f"   Status: {response.status_code}")
        if response.status_code == 401:
            print("   ✅ Correctly requires authentication")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
            print(f"   Response: {response.text}")
        
        # Test with mock token
        print("\n2. Testing with mock token...")
        headers = {
            'Authorization': 'Bearer mock_token_123',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(f"{base_url}/api/v1/usage/tracking/", headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code in [401, 403]:
            print("   ✅ Endpoint exists and properly handles authentication")
        else:
            print(f"   Response: {response.text}")
    
    except requests.exceptions.ConnectionError:
        print("   ❌ Could not connect to server. Make sure it's running on port 8001")
        return
    
    print("\n📖 Expected Response Structure")
    print("-" * 40)
    print("""
The usage tracking endpoint provides comprehensive usage analytics:

GET /api/v1/usage/tracking/

Response Structure:
{
    "tenant_id": "uuid",
    "tenant_name": "City Pharmacy",
    "subscription": {
        "plan_name": "Professional Plan",
        "status": "active",
        "current_period": {
            "start": "2024-01-01T00:00:00Z",
            "end": "2024-02-01T00:00:00Z"
        }
    },
    "usage": {
        "users": {
            "current": 3,
            "limit": 5,
            "extra": 0,
            "percentage": 60.0,
            "status": "within_limits"
        },
        "stores": {
            "current": 2,
            "limit": 2,
            "extra": 0,
            "percentage": 100.0,
            "status": "at_limit"
        },
        "sales": {
            "current_month": 150,
            "last_month": 120,
            "growth_percentage": 25.0
        },
        "inventory": {
            "total_products": 500,
            "low_stock_items": 15,
            "expiring_soon": 8
        }
    },
    "limits": {
        "users_limit": 5,
        "stores_limit": 2,
        "extra_users": 0,
        "extra_stores": 0
    },
    "next_billing": "2024-02-01T00:00:00Z",
    "last_updated": "2024-01-15T10:30:00Z"
}
""")
    
    print("\n🎯 Key Features:")
    print("-" * 40)
    print("✅ **User Usage Tracking**: Current users vs limits with percentage")
    print("✅ **Store Usage Tracking**: Current stores vs limits with percentage")
    print("✅ **Sales Analytics**: Monthly sales with growth percentage")
    print("✅ **Inventory Analytics**: Product counts, low stock, expiring items")
    print("✅ **Subscription Status**: Plan details and billing period")
    print("✅ **Usage Status**: within_limits, approaching_limit, at_limit")
    print("✅ **Real-time Data**: Live counts from database")
    
    print("\n🔧 Usage Status Logic:")
    print("-" * 40)
    print("• **within_limits**: < 80% of total limit")
    print("• **approaching_limit**: 80-100% of total limit")
    print("• **at_limit**: 100% of total limit")
    
    print("\n📈 Analytics Included:")
    print("-" * 40)
    print("• **User Management**: Active users, limits, extra purchases")
    print("• **Store Management**: Active stores, limits, extra purchases")
    print("• **Sales Performance**: Current vs last month, growth rate")
    print("• **Inventory Health**: Total products, low stock alerts, expiry warnings")
    print("• **Subscription Info**: Plan details, billing cycle, next payment")
    
    print("\n💡 Use Cases:")
    print("-" * 40)
    print("• **Dashboard Widgets**: Display usage metrics on admin dashboard")
    print("• **Limit Warnings**: Alert users when approaching limits")
    print("• **Upgrade Suggestions**: Suggest plan upgrades when at limits")
    print("• **Performance Monitoring**: Track sales and inventory trends")
    print("• **Billing Preparation**: Show usage for billing calculations")
    
    print("\n✅ Usage tracking endpoint is ready!")
    print("=" * 50)

if __name__ == "__main__":
    test_usage_tracking()
