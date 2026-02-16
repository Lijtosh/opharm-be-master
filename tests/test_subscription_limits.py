#!/usr/bin/env python
"""
Script to test subscription limits by attempting to create users and stores.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from core.models import Tenant, SubscriptionPlan, TenantSubscription, Store
from users.models import User as UserModel

def test_subscription_limits():
    """Test the subscription limit middleware."""
    
    print("🧪 Testing Subscription Limits")
    print("="*60)
    
    # Get the test tenant
    tenant = Tenant.objects.first()
    if not tenant:
        print("❌ No tenant found!")
        return
    
    print(f"📋 Testing with tenant: {tenant.name}")
    
    # Get the subscription
    subscription = TenantSubscription.objects.filter(tenant=tenant).first()
    if not subscription:
        print("❌ No subscription found!")
        return
    
    print(f"📊 Current subscription: {subscription.plan.name}")
    print(f"   Users limit: {subscription.users_limit} + {subscription.extra_users} extra = {subscription.users_limit + subscription.extra_users}")
    print(f"   Stores limit: {subscription.stores_limit} + {subscription.extra_stores} extra = {subscription.stores_limit + subscription.extra_stores}")
    
    # Count current users and stores
    current_users = UserModel.objects.filter(tenant=tenant, is_active=True).count()
    current_stores = Store.objects.filter(tenant=tenant, is_active=True).count()
    
    print(f"\n📈 Current usage:")
    print(f"   Users: {current_users}/{subscription.users_limit + subscription.extra_users}")
    print(f"   Stores: {current_stores}/{subscription.stores_limit + subscription.extra_stores}")
    
    # Test user creation
    print(f"\n👥 Testing user creation...")
    
    # Try to create users up to the limit
    for i in range(subscription.users_limit + subscription.extra_users + 2):
        try:
            user = UserModel.objects.create(
                tenant=tenant,
                email=f"testuser{i}@example.com",
                first_name=f"Test",
                last_name=f"User {i}",
                role_id="staff",
                is_active=True
            )
            print(f"   ✅ Created user {i+1}: {user.email}")
        except Exception as e:
            print(f"   ❌ Failed to create user {i+1}: {str(e)}")
            break
    
    # Test store creation
    print(f"\n🏪 Testing store creation...")
    
    # Try to create stores up to the limit
    for i in range(subscription.stores_limit + subscription.extra_stores + 2):
        try:
            store = Store.objects.create(
                tenant=tenant,
                name=f"Test Store {i}",
                address=f"Test Address {i}",
                phone=f"+123456789{i}",
                store_code=f"TEST{i:03d}",
                is_active=True
            )
            print(f"   ✅ Created store {i+1}: {store.name} ({store.store_code})")
        except Exception as e:
            print(f"   ❌ Failed to create store {i+1}: {str(e)}")
            break
    
    # Final count
    final_users = UserModel.objects.filter(tenant=tenant, is_active=True).count()
    final_stores = Store.objects.filter(tenant=tenant, is_active=True).count()
    
    print(f"\n📊 Final usage:")
    print(f"   Users: {final_users}/{subscription.users_limit + subscription.extra_users}")
    print(f"   Stores: {final_stores}/{subscription.stores_limit + subscription.extra_stores}")
    
    # Check if limits were enforced
    if final_users <= subscription.users_limit + subscription.extra_users:
        print(f"✅ User limits properly enforced!")
    else:
        print(f"❌ User limits not enforced properly!")
    
    if final_stores <= subscription.stores_limit + subscription.extra_stores:
        print(f"✅ Store limits properly enforced!")
    else:
        print(f"❌ Store limits not enforced properly!")

def simulate_subscription_upgrade():
    """Simulate upgrading a subscription to test limit changes."""
    
    print(f"\n🔄 Simulating subscription upgrade...")
    
    tenant = Tenant.objects.first()
    subscription = TenantSubscription.objects.filter(tenant=tenant).first()
    
    if not subscription:
        print("❌ No subscription found!")
        return
    
    # Get a higher tier plan
    premium_plan = SubscriptionPlan.objects.filter(tier='tier3').first()
    if not premium_plan:
        print("❌ No premium plan found!")
        return
    
    print(f"📈 Upgrading from {subscription.plan.name} to {premium_plan.name}")
    
    # Update subscription
    subscription.plan = premium_plan
    subscription.users_limit = premium_plan.included_users
    subscription.stores_limit = premium_plan.included_stores
    subscription.extra_users = 0
    subscription.extra_stores = 0
    subscription.save()
    
    print(f"✅ Upgraded! New limits:")
    print(f"   Users: {subscription.users_limit} + {subscription.extra_users} extra = {subscription.users_limit + subscription.extra_users}")
    print(f"   Stores: {subscription.stores_limit} + {subscription.extra_stores} extra = {subscription.stores_limit + subscription.extra_stores}")
    
    # Now try to create more users and stores
    print(f"\n🧪 Testing limits after upgrade...")
    
    current_users = UserModel.objects.filter(tenant=tenant, is_active=True).count()
    current_stores = Store.objects.filter(tenant=tenant, is_active=True).count()
    
    print(f"   Current users: {current_users}")
    print(f"   Current stores: {current_stores}")
    
    # Try to create additional users
    for i in range(3):
        try:
            user = UserModel.objects.create(
                tenant=tenant,
                email=f"upgradeuser{i}@example.com",
                first_name=f"Upgrade",
                last_name=f"User {i}",
                role_id="staff",
                is_active=True
            )
            print(f"   ✅ Created upgrade user {i+1}: {user.email}")
        except Exception as e:
            print(f"   ❌ Failed to create upgrade user {i+1}: {str(e)}")
            break
    
    # Try to create additional stores
    for i in range(2):
        try:
            store = Store.objects.create(
                tenant=tenant,
                name=f"Upgrade Store {i}",
                address=f"Upgrade Address {i}",
                phone=f"+198765432{i}",
                store_code=f"UPGR{i:03d}",
                is_active=True
            )
            print(f"   ✅ Created upgrade store {i+1}: {store.name} ({store.store_code})")
        except Exception as e:
            print(f"   ❌ Failed to create upgrade store {i+1}: {str(e)}")
            break

def main():
    """Main function to test subscription limits."""
    
    print("🚀 Starting subscription limit tests...")
    print()
    
    try:
        # Test current limits
        test_subscription_limits()
        
        # Simulate upgrade
        simulate_subscription_upgrade()
        
        print("\n" + "="*60)
        print("✅ Subscription limit tests completed!")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 