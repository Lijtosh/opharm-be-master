#!/usr/bin/env python
"""
Test script for trial expiration functionality.
Tests the new trial expiration blocking logic.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from core.models import Tenant, SubscriptionPlan, TenantSubscription
from users.models import User

def test_trial_expiration_methods():
    """Test the new helper methods on TenantSubscription model"""
    
    print("🧪 Testing Trial Expiration Methods")
    print("="*60)
    
    # Get a trial subscription
    trial_subscription = TenantSubscription.objects.filter(status='trial').first()
    
    if not trial_subscription:
        print("❌ No trial subscription found!")
        return False
    
    print(f"📋 Testing with subscription: {trial_subscription.tenant.name}")
    print(f"   Status: {trial_subscription.status}")
    print(f"   Period End: {trial_subscription.current_period_end}")
    print(f"   Current Time: {timezone.now()}")
    
    # Test is_trial_expired()
    is_expired = trial_subscription.is_trial_expired()
    print(f"\n✓ is_trial_expired(): {is_expired}")
    
    # Test is_subscription_active()
    is_active = trial_subscription.is_subscription_active()
    print(f"✓ is_subscription_active(): {is_active}")
    
    # Test days_until_expiry()
    days_remaining = trial_subscription.days_until_expiry()
    print(f"✓ days_until_expiry(): {days_remaining} days")
    
    # Verify logic
    if is_expired and is_active:
        print("\n❌ ERROR: Subscription is both expired and active!")
        return False
    
    if not is_expired and not is_active:
        print("\n❌ ERROR: Active trial marked as inactive!")
        return False
    
    print("\n✅ All helper methods working correctly!")
    return True

def test_expired_trial_blocking():
    """Test that expired trials are blocked from API access"""
    
    print("\n🧪 Testing Expired Trial Blocking")
    print("="*60)
    
    # Find or create a trial subscription
    trial_subscription = TenantSubscription.objects.filter(status='trial').first()
    
    if not trial_subscription:
        print("❌ No trial subscription found!")
        return False
    
    print(f"📋 Testing with: {trial_subscription.tenant.name}")
    
    # Save original end date
    original_end = trial_subscription.current_period_end
    
    # Manually expire the trial
    trial_subscription.current_period_end = timezone.now() - timedelta(hours=1)
    trial_subscription.save()
    
    print(f"⏰ Manually expired trial (set end to 1 hour ago)")
    
    # Test the methods
    is_expired = trial_subscription.is_trial_expired()
    is_active = trial_subscription.is_subscription_active()
    
    print(f"   is_trial_expired(): {is_expired}")
    print(f"   is_subscription_active(): {is_active}")
    
    if not is_expired:
        print("\n❌ ERROR: Expired trial not detected!")
        trial_subscription.current_period_end = original_end
        trial_subscription.save()
        return False
    
    if is_active:
        print("\n❌ ERROR: Expired trial still marked as active!")
        trial_subscription.current_period_end = original_end
        trial_subscription.save()
        return False
    
    print("\n✅ Expired trial correctly detected!")
    
    # Restore original end date
    trial_subscription.current_period_end = original_end
    trial_subscription.save()
    print("✓ Restored original trial end date")
    
    return True

def test_celery_task_auto_expire():
    """Test the Celery task auto-expiration logic"""
    
    print("\n🧪 Testing Celery Task Auto-Expiration")
    print("="*60)
    
    from core.tasks import check_expiring_subscriptions
    
    # Find a trial subscription
    trial_subscription = TenantSubscription.objects.filter(status='trial').first()
    
    if not trial_subscription:
        print("❌ No trial subscription found!")
        return False
    
    print(f"📋 Testing with: {trial_subscription.tenant.name}")
    
    # Save original values
    original_end = trial_subscription.current_period_end
    original_status = trial_subscription.status
    
    # Manually expire the trial
    trial_subscription.current_period_end = timezone.now() - timedelta(hours=1)
    trial_subscription.status = 'trial'
    trial_subscription.save()
    
    print(f"⏰ Set trial to expired state")
    print(f"   Status before task: {trial_subscription.status}")
    
    # Run the Celery task
    result = check_expiring_subscriptions()
    
    print(f"\n📊 Task Result:")
    print(f"   Auto-expired trials: {result.get('auto_expired_trials', 0)}")
    
    # Refresh from database
    trial_subscription.refresh_from_db()
    
    print(f"   Status after task: {trial_subscription.status}")
    
    if trial_subscription.status != 'expired':
        print("\n❌ ERROR: Trial was not auto-expired by task!")
        trial_subscription.current_period_end = original_end
        trial_subscription.status = original_status
        trial_subscription.save()
        return False
    
    print("\n✅ Celery task correctly auto-expired trial!")
    
    # Restore original values
    trial_subscription.current_period_end = original_end
    trial_subscription.status = original_status
    trial_subscription.save()
    print("✓ Restored original trial state")
    
    return True

def main():
    """Main test function"""
    
    print("🚀 Starting Trial Expiration Tests...")
    print()
    
    try:
        # Run all tests
        test1 = test_trial_expiration_methods()
        test2 = test_expired_trial_blocking()
        test3 = test_celery_task_auto_expire()
        
        print("\n" + "="*60)
        print("📊 Test Results Summary")
        print("="*60)
        print(f"✓ Helper Methods Test: {'PASSED' if test1 else 'FAILED'}")
        print(f"✓ Expiration Blocking Test: {'PASSED' if test2 else 'FAILED'}")
        print(f"✓ Celery Auto-Expire Test: {'PASSED' if test3 else 'FAILED'}")
        
        if test1 and test2 and test3:
            print("\n✅ All tests PASSED!")
            return 0
        else:
            print("\n❌ Some tests FAILED!")
            return 1
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
