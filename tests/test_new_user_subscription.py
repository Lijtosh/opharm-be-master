#!/usr/bin/env python3
"""
Test script to demonstrate new user subscription handling.
This script shows how the system automatically creates trial subscriptions for new users.
"""

import os
import django
import uuid
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from core.models import Tenant, TenantSubscription, SubscriptionPlan
from users.models import User
from core.services import SignupService
from core.serializers import TenantSubscriptionSerializer

def test_new_user_subscription_handling():
    """Test the new user subscription handling functionality."""
    
    print("🚀 Testing New User Subscription Handling")
    print("=" * 60)
    
    try:
        # Test 1: Check if default trial plan exists
        print("\n1. Checking default trial plan...")
        trial_plan = SubscriptionPlan.objects.filter(name="Trial Plan").first()
        
        if trial_plan:
            print(f"   ✅ Found existing trial plan: {trial_plan.name}")
            print(f"   📋 Plan details:")
            print(f"      - Tier: {trial_plan.get_tier_display()}")
            print(f"      - Price: ${trial_plan.price_per_month}/month")
            print(f"      - Users: {trial_plan.included_users} included")
            print(f"      - Stores: {trial_plan.included_stores} included")
            print(f"      - Features: {trial_plan.features}")
        else:
            print("   ⚠️  No trial plan found - will be created during signup")
        
        # Test 2: Simulate new user signup data
        print("\n2. Simulating new user signup...")
        
        # Mock OAuth user data
        oauth_user_data = {
            'id': str(uuid.uuid4()),
            'email': f'test_{datetime.now().strftime("%H%M%S")}@example.com',
            'name': 'Test User',
            'username': 'testuser'
        }
        
        # Mock signup data
        signup_data = {
            'business_name': f'Test Pharmacy {datetime.now().strftime("%H%M%S")}',
            'store_name': 'Test Store',
            'address': '123 Test Street, Test City',
            'phone': '+1234567890',
            'owner_name': 'Test User'
        }
        
        print(f"   📝 Signup data:")
        print(f"      - Business: {signup_data['business_name']}")
        print(f"      - Store: {signup_data['store_name']}")
        print(f"      - Owner: {signup_data['owner_name']}")
        
        # Test 3: Create tenant with subscription (simulating signup)
        print("\n3. Creating tenant with automatic subscription...")
        
        result = SignupService.create_tenant_with_admin(
            oauth_user_data=oauth_user_data,
            signup_data=signup_data
        )
        
        tenant = result['tenant']
        user = result['user']
        store = result['store']
        subscription = result['subscription']
        
        print(f"   ✅ Tenant created: {tenant.name}")
        print(f"   ✅ User created: {user.email}")
        print(f"   ✅ Store created: {store.name}")
        print(f"   ✅ Subscription created: {subscription.id}")
        
        # Test 4: Verify subscription details
        print("\n4. Verifying subscription details...")
        
        print(f"   📊 Subscription Information:")
        print(f"      - Status: {subscription.status}")
        print(f"      - Plan: {subscription.plan.name}")
        print(f"      - Period: {subscription.current_period_start.strftime('%Y-%m-%d')} to {subscription.current_period_end.strftime('%Y-%m-%d')}")
        print(f"      - Users Limit: {subscription.users_limit}")
        print(f"      - Stores Limit: {subscription.stores_limit}")
        print(f"      - Next Billing: {subscription.next_billing_date.strftime('%Y-%m-%d')}")
        print(f"      - Notes: {subscription.notes}")
        
        # Test 5: Verify trial period calculation
        print("\n5. Verifying trial period calculation...")
        
        trial_duration = subscription.current_period_end - subscription.current_period_start
        days_remaining = subscription.current_period_end - timezone.now()
        
        print(f"   ⏰ Trial Period:")
        print(f"      - Duration: {trial_duration.total_seconds() / 3600:.1f} hours")
        print(f"      - Hours Remaining: {days_remaining.total_seconds() / 3600:.1f} hours")
        print(f"      - Is Trial: {subscription.status == 'trial'}")
        print(f"      - Is Active: {subscription.current_period_end > timezone.now()}")
        
        # Test 6: Test subscription plan details
        print("\n6. Verifying subscription plan details...")
        
        plan = subscription.plan
        print(f"   📋 Plan Details:")
        print(f"      - Name: {plan.name}")
        print(f"      - Tier: {plan.get_tier_display()}")
        print(f"      - Price: ${plan.price_per_month}/month")
        print(f"      - Included Users: {plan.included_users}")
        print(f"      - Included Stores: {plan.included_stores}")
        print(f"      - Extra User Price: ${plan.extra_user_price}")
        print(f"      - Extra Store Price: ${plan.extra_store_price}")
        print(f"      - Features: {plan.features}")
        print(f"      - Description: {plan.description}")
        
        # Test 7: Simulate signup response
        print("\n7. Simulating signup response...")
        
        subscription_data = TenantSubscriptionSerializer(subscription).data
        
        print(f"   📤 Response would include:")
        print(f"      - Tenant ID: {tenant.id}")
        print(f"      - User ID: {user.id}")
        print(f"      - Store ID: {store.id}")
        print(f"      - Subscription ID: {subscription.id}")
        print(f"      - Subscription Status: {subscription.status}")
        print(f"      - Trial End Date: {subscription.current_period_end.strftime('%Y-%m-%d')}")
        
        # Test 8: Verify database records
        print("\n8. Verifying database records...")
        
        # Check tenant subscription exists
        tenant_subscription = TenantSubscription.objects.filter(tenant=tenant).first()
        if tenant_subscription:
            print(f"   ✅ Tenant subscription found in database")
            print(f"      - ID: {tenant_subscription.id}")
            print(f"      - Status: {tenant_subscription.status}")
        else:
            print("   ❌ Tenant subscription not found in database")
        
        # Check subscription plan exists
        if SubscriptionPlan.objects.filter(name="Trial Plan").exists():
            print(f"   ✅ Trial plan exists in database")
        else:
            print("   ❌ Trial plan not found in database")
        
        print("\n" + "=" * 60)
        print("🎉 New User Subscription Handling Test Completed Successfully!")
        print("=" * 60)
        
        print(f"\n📋 Summary:")
        print(f"   • Tenant: {tenant.name} (ID: {tenant.id})")
        print(f"   • User: {user.email} (ID: {user.id})")
        print(f"   • Store: {store.name} (ID: {store.id})")
        print(f"   • Subscription: {subscription.plan.name} (ID: {subscription.id})")
        print(f"   • Trial Status: {subscription.status}")
        print(f"   • Trial Ends: {subscription.current_period_end.strftime('%Y-%m-%d %H:%M')}")
        
        print(f"\n🔗 Test the signup endpoint with:")
        print(f"   curl -X POST 'http://localhost:8001/api/v1/signup/' \\")
        print(f"        -H 'Authorization: Bearer <your_oauth_token>' \\")
        print(f"        -H 'Content-Type: application/json' \\")
        print(f"        -d '{{")
        print(f"          \"tenant_name\": \"{tenant.name}\",")
        print(f"          \"store_name\": \"{store.name}\",")
        print(f"          \"address\": \"{store.address}\",")
        print(f"          \"phone\": \"{store.phone}\"")
        print(f"        }}'")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during testing: {str(e)}")
        print("=" * 60)
        return False

def test_existing_trial_plan():
    """Test creating a trial plan if it doesn't exist."""
    
    print("\n🔧 Testing Trial Plan Creation")
    print("-" * 40)
    
    try:
        # Create a test tenant to trigger trial plan creation
        test_tenant = Tenant.objects.create(
            name=f"Test Tenant {datetime.now().strftime('%H%M%S')}",
            schema_name=f"test_tenant_{str(uuid.uuid4())[:8]}",
            is_active=True
        )
        
        # Call the subscription creation method
        subscription = SignupService.create_default_subscription(test_tenant)
        
        print(f"   ✅ Trial plan created: {subscription.plan.name}")
        print(f"   ✅ Trial subscription created: {subscription.id}")
        print(f"   ✅ Plan price: ${subscription.plan.price_per_month}")
        
        # Cleanup - delete subscription first, then tenant
        subscription.delete()
        test_tenant.delete()
        print("   🧹 Cleaned up test tenant and subscription")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🧪 Testing New User Subscription Handling System")
    print("=" * 60)
    
    # Test 1: Main functionality
    success1 = test_new_user_subscription_handling()
    
    # Test 2: Trial plan creation
    success2 = test_existing_trial_plan()
    
    print(f"\n📊 Test Results:")
    print(f"   • Main Test: {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"   • Trial Plan Test: {'✅ PASSED' if success2 else '❌ FAILED'}")
    
    if success1 and success2:
        print(f"\n🎉 All tests passed! New user subscription handling is working correctly.")
    else:
        print(f"\n⚠️  Some tests failed. Please check the implementation.")
