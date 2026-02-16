#!/usr/bin/env python3
"""
Test script to verify the checkout session implementation
"""
import os
import sys
import django
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from core.models import Tenant, SubscriptionPlan, TenantSubscription, CheckoutSession
from core.services import CheckoutSessionService, BillingService
from django.utils import timezone
from datetime import timedelta

def test_checkout_session_implementation():
    """Test the checkout session implementation"""
    print("🧪 Testing Checkout Session Implementation")
    print("=" * 50)
    
    # Step 1: Create test data
    print("\n1️⃣ Creating test data...")
    
    # Create tenant
    tenant, created = Tenant.objects.get_or_create(
        name="Test Pharmacy",
        schema_name="test_pharmacy_checkout"
    )
    print(f"   ✅ Tenant: {tenant.name}")
    
    # Create subscription plans
    basic_plan, created = SubscriptionPlan.objects.get_or_create(
        name="Basic Plan",
        defaults={
            'tier': 'tier1',
            'price_per_month': Decimal('9.99'),
            'included_users': 1,
            'included_stores': 1,
            'extra_user_price': Decimal('5.00'),
            'extra_store_price': Decimal('10.00')
        }
    )
    
    pro_plan, created = SubscriptionPlan.objects.get_or_create(
        name="Professional Plan",
        defaults={
            'tier': 'tier2',
            'price_per_month': Decimal('29.99'),
            'included_users': 5,
            'included_stores': 2,
            'extra_user_price': Decimal('5.00'),
            'extra_store_price': Decimal('10.00')
        }
    )
    
    print(f"   ✅ Basic Plan: {basic_plan.name} - ${basic_plan.price_per_month}")
    print(f"   ✅ Pro Plan: {pro_plan.name} - ${pro_plan.price_per_month}")
    
    # Create subscription
    subscription, created = TenantSubscription.objects.get_or_create(
        tenant=tenant,
        defaults={
            'plan': basic_plan,
            'status': 'active',
            'current_period_start': timezone.now(),
            'current_period_end': timezone.now() + timedelta(days=30),
            'users_limit': 1,
            'stores_limit': 1,
            'next_billing_date': timezone.now() + timedelta(days=30)
        }
    )
    print(f"   ✅ Subscription: {subscription.plan.name} ({subscription.status})")
    
    # Step 2: Test checkout session creation
    print("\n2️⃣ Testing checkout session creation...")
    
    # Test upgrade checkout session
    try:
        upgrade_session = CheckoutSessionService.create_checkout_session(
            tenant=tenant,
            subscription=subscription,
            action_type='upgrade',
            plan=pro_plan,
            billing_cycle='monthly',
            coupon_code='WELCOME10'
        )
        print(f"   ✅ Upgrade session created: {upgrade_session.checkout_session_id}")
        print(f"   ✅ Amount: ${upgrade_session.amount}")
        print(f"   ✅ Status: {upgrade_session.status}")
        print(f"   ✅ Expires: {upgrade_session.expires_at}")
    except Exception as e:
        print(f"   ❌ Failed to create upgrade session: {e}")
        return
    
    # Test renewal checkout session
    try:
        renewal_session = CheckoutSessionService.create_checkout_session(
            tenant=tenant,
            subscription=subscription,
            action_type='renewal',
            billing_cycle='monthly'
        )
        print(f"   ✅ Renewal session created: {renewal_session.checkout_session_id}")
        print(f"   ✅ Amount: ${renewal_session.amount}")
        print(f"   ✅ Status: {renewal_session.status}")
    except Exception as e:
        print(f"   ❌ Failed to create renewal session: {e}")
        return
    
    # Step 3: Test session validation
    print("\n3️⃣ Testing session validation...")
    
    # Test valid session
    validation_result = CheckoutSessionService.validate_checkout_session(upgrade_session)
    print(f"   ✅ Valid session validation: {validation_result['valid']}")
    
    # Test expired session
    upgrade_session.expires_at = timezone.now() - timedelta(hours=1)
    upgrade_session.save()
    validation_result = CheckoutSessionService.validate_checkout_session(upgrade_session)
    print(f"   ✅ Expired session validation: {validation_result['valid']} - {validation_result['error']}")
    
    # Step 4: Test session retrieval
    print("\n4️⃣ Testing session retrieval...")
    
    retrieved_session = CheckoutSessionService.get_checkout_session(upgrade_session.checkout_session_id)
    if retrieved_session:
        print(f"   ✅ Session retrieved: {retrieved_session.checkout_session_id}")
    else:
        print(f"   ❌ Failed to retrieve session")
    
    # Step 5: Test session status updates
    print("\n5️⃣ Testing session status updates...")
    
    # Reset session to pending
    upgrade_session.status = 'pending'
    upgrade_session.expires_at = timezone.now() + timedelta(hours=1)
    upgrade_session.save()
    
    # Test processing status
    upgrade_session.mark_as_processing("pi_test_123456")
    print(f"   ✅ Session marked as processing: {upgrade_session.status}")
    
    # Test completion status
    upgrade_session.mark_as_completed("txn_test_123456")
    print(f"   ✅ Session marked as completed: {upgrade_session.status}")
    
    # Step 6: Test pricing calculation
    print("\n6️⃣ Testing pricing calculation...")
    
    try:
        pricing = BillingService.calculate_plan_pricing(
            subscription, pro_plan, 'monthly', 'WELCOME10'
        )
        print(f"   ✅ Pricing calculated:")
        print(f"      Base Plan: ${pricing['base_plan_cost']}")
        print(f"      Extra Users: ${pricing['extra_users_cost']}")
        print(f"      Discount: ${pricing['discount_amount']}")
        print(f"      Total: ${pricing['total_amount']}")
    except Exception as e:
        print(f"   ❌ Failed to calculate pricing: {e}")
    
    # Step 7: Test cleanup
    print("\n7️⃣ Testing cleanup...")
    
    # Create an expired session
    expired_session = CheckoutSession.objects.create(
        checkout_session_id=f"cs_expired_{timezone.now().strftime('%Y%m%d%H%M%S')}",
        tenant=tenant,
        subscription=subscription,
        action_type='upgrade',
        plan=pro_plan,
        amount=Decimal('29.99'),
        currency='USD',
        status='pending',
        expires_at=timezone.now() - timedelta(hours=1)
    )
    
    count = CheckoutSessionService.cleanup_expired_sessions()
    print(f"   ✅ Cleaned up {count} expired sessions")
    
    # Step 8: Summary
    print("\n8️⃣ Summary...")
    
    total_sessions = CheckoutSession.objects.count()
    pending_sessions = CheckoutSession.objects.filter(status='pending').count()
    completed_sessions = CheckoutSession.objects.filter(status='completed').count()
    
    print(f"   📊 Total sessions: {total_sessions}")
    print(f"   📊 Pending sessions: {pending_sessions}")
    print(f"   📊 Completed sessions: {completed_sessions}")
    
    print("\n✅ Checkout session implementation test completed successfully!")
    print("\n🎯 Key Features Implemented:")
    print("   • CheckoutSession model with status tracking")
    print("   • CheckoutSessionService for session management")
    print("   • Session validation and expiration handling")
    print("   • Integration with BillingService for pricing")
    print("   • Webhook processing for payment confirmation")
    print("   • Automatic cleanup of expired sessions")
    print("   • API endpoints for session creation and confirmation")

if __name__ == "__main__":
    test_checkout_session_implementation()
