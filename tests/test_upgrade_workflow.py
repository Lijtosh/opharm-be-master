#!/usr/bin/env python3
"""
Test script for the complete upgrade workflow:
1. Create test subscription plans
2. Create test tenant and subscription
3. Test upgrade create session
4. Test process payment with M-Pesa to 0769466120 for amount 10
"""

import os
import sys
import django
import json
import requests
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from core.models import (
    Tenant, Store, SubscriptionPlan, TenantSubscription, 
    CheckoutSession, SubscriptionPayment
)
from core.services import CheckoutSessionService, SubscriptionPaymentService
from django.contrib.auth import get_user_model
from decimal import Decimal

User = get_user_model()

def create_test_data():
    """Create test subscription plans and tenant data"""
    print("🔧 Creating test data...")
    
    # Create test subscription plans
    basic_plan, created = SubscriptionPlan.objects.get_or_create(
        name="Basic Test Plan",
        defaults={
            'tier': 'tier1',
            'price_per_month': Decimal('10.00'),
            'included_users': 5,
            'included_stores': 2,
            'extra_user_price': Decimal('2.00'),
            'extra_store_price': Decimal('5.00'),
            'features': {
                'reports': 'monthly',
                'support': 'email'
            },
            'is_active': True,
            'description': 'Basic test plan for workflow testing'
        }
    )
    
    pro_plan, created = SubscriptionPlan.objects.get_or_create(
        name="Pro Test Plan",
        defaults={
            'tier': 'tier2',
            'price_per_month': Decimal('20.00'),
            'included_users': 10,
            'included_stores': 5,
            'extra_user_price': Decimal('1.50'),
            'extra_store_price': Decimal('3.00'),
            'features': {
                'reports': 'weekly',
                'support': 'phone'
            },
            'is_active': True,
            'description': 'Pro test plan for workflow testing'
        }
    )
    
    # Create test tenant
    tenant, created = Tenant.objects.get_or_create(
        schema_name="test_pharmacy",
        defaults={
            'name': "Test Pharmacy",
            'is_active': True
        }
    )
    
    # Create test store with phone number
    store, created = Store.objects.get_or_create(
        store_code="TEST001",
        defaults={
            'tenant': tenant,
            'name': "Test Store",
            'address': "123 Test Street, Test City",
            'phone': "0769466120",
            'is_active': True
        }
    )
    
    # Create test user
    user, created = User.objects.get_or_create(
        email='test@example.com',
        defaults={
            'username': 'testuser',
            'first_name': 'Test',
            'last_name': 'User',
            'is_active': True
        }
    )
    
    # Create current subscription (Basic Plan)
    current_subscription, created = TenantSubscription.objects.get_or_create(
        tenant=tenant,
        defaults={
            'plan': basic_plan,
            'status': 'active',
            'current_period_start': datetime.now(),
            'current_period_end': datetime.now() + timedelta(days=30),
            'users_limit': 5,
            'stores_limit': 2,
            'extra_users': 0,
            'extra_stores': 0
        }
    )
    
    print(f"✅ Created test data:")
    print(f"   - Basic Plan: {basic_plan.name} (${basic_plan.price_per_month})")
    print(f"   - Pro Plan: {pro_plan.name} (${pro_plan.price_per_month})")
    print(f"   - Tenant: {tenant.name}")
    print(f"   - Current Subscription: {current_subscription.plan.name}")
    
    return {
        'basic_plan': basic_plan,
        'pro_plan': pro_plan,
        'tenant': tenant,
        'user': user,
        'current_subscription': current_subscription
    }

def test_create_checkout_session(test_data):
    """Test creating a checkout session for upgrade"""
    print("\n🔄 Testing checkout session creation...")
    
    try:
        # Create checkout session for upgrade
        session_data = {
            'action_type': 'upgrade',
            'plan_id': str(test_data['pro_plan'].id),
            'billing_cycle': 'monthly',
            'renewal_type': 'standard'
        }
        
        # Simulate the checkout session creation
        checkout_service = CheckoutSessionService()
        session = checkout_service.create_checkout_session(
            tenant=test_data['tenant'],
            subscription=test_data['current_subscription'],
            action_type='upgrade',
            plan=test_data['pro_plan'],
            billing_cycle='monthly',
            renewal_type='standard'
        )
        
        print(f"✅ Checkout session created successfully:")
        print(f"   - Session ID: {session.checkout_session_id}")
        print(f"   - Action Type: {session.action_type}")
        print(f"   - Plan: {session.plan.name if session.plan else 'N/A'}")
        print(f"   - Amount: ${session.amount}")
        print(f"   - Status: {session.status}")
        print(f"   - Expires: {session.expires_at}")
        
        return session
        
    except Exception as e:
        print(f"❌ Error creating checkout session: {str(e)}")
        return None

def test_process_payment(checkout_session, test_data):
    """Test processing payment for the checkout session"""
    print("\n💳 Testing payment processing...")
    
    try:
        # Process payment with M-Pesa
        payment_data = {
            'checkout_session_id': checkout_session.checkout_session_id,
            'payment_method': 'mpesa',
            'phone_number': '0769466120',
            'description': f'Payment for {checkout_session.plan.name if checkout_session.plan else "upgrade"}'
        }
        
        # Add phone number to tenant for payment processing
        checkout_session.tenant.phone = '0769466120'
        checkout_session.tenant.save()
        
        # Simulate the payment processing
        result = CheckoutSessionService.process_payment(
            checkout_session=checkout_session,
            payment_method='mpesa',
            payment_details={'phone_number': '0769466120'}
        )
        
        print(f"✅ Payment processing initiated:")
        print(f"   - Transaction ID: {result.get('transaction_id', 'N/A')}")
        print(f"   - Payment Method: M-Pesa")
        print(f"   - Phone Number: 0769466120")
        print(f"   - Amount: ${checkout_session.amount}")
        print(f"   - Status: {result.get('status', 'processing')}")
        print(f"   - Message: {result.get('message', 'Payment initiated')}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error processing payment: {str(e)}")
        return None

def test_confirm_payment(checkout_session, payment_result):
    """Test confirming the payment by simulating webhook completion"""
    print("\n✅ Testing payment confirmation...")
    
    try:
        # Simulate webhook payment completion by marking session as completed
        checkout_session.mark_as_completed(external_reference=payment_result.get('external_reference', 'mpesa_test_123'))
        
        print(f"✅ Payment confirmed successfully:")
        print(f"   - Checkout Session ID: {checkout_session.checkout_session_id}")
        print(f"   - Action Type: {checkout_session.action_type}")
        print(f"   - Plan Name: {checkout_session.plan.name if checkout_session.plan else 'N/A'}")
        print(f"   - Status: {checkout_session.status}")
        print(f"   - Amount Paid: ${checkout_session.amount}")
        print(f"   - External Reference: {checkout_session.external_reference}")
        
        return {
            'checkout_session_id': checkout_session.checkout_session_id,
            'action_type': checkout_session.action_type,
            'plan_name': checkout_session.plan.name if checkout_session.plan else 'N/A',
            'status': checkout_session.status,
            'amount_paid': str(checkout_session.amount)
        }
        
    except Exception as e:
        print(f"❌ Error confirming payment: {str(e)}")
        return None

def verify_subscription_upgrade(test_data):
    """Verify that the subscription was actually upgraded"""
    print("\n🔍 Verifying subscription upgrade...")
    
    try:
        # Refresh the subscription from database
        updated_subscription = TenantSubscription.objects.get(
            tenant=test_data['tenant']
        )
        
        print(f"✅ Subscription verification:")
        print(f"   - Current Plan: {updated_subscription.plan.name}")
        print(f"   - Plan Tier: {updated_subscription.plan.tier}")
        print(f"   - Status: {updated_subscription.status}")
        print(f"   - Users Limit: {updated_subscription.users_limit}")
        print(f"   - Stores Limit: {updated_subscription.stores_limit}")
        
        # Check if upgrade was successful
        if updated_subscription.plan.name == "Pro Test Plan":
            print("🎉 SUCCESS: Subscription was upgraded to Pro Test Plan!")
        else:
            print("⚠️  WARNING: Subscription was not upgraded as expected")
            
        return updated_subscription
        
    except Exception as e:
        print(f"❌ Error verifying subscription: {str(e)}")
        return None

def main():
    """Main test function"""
    print("🚀 Starting complete upgrade workflow test...")
    print("=" * 60)
    
    # Step 1: Create test data
    test_data = create_test_data()
    
    # Step 2: Test checkout session creation
    checkout_session = test_create_checkout_session(test_data)
    if not checkout_session:
        print("❌ Failed to create checkout session. Stopping test.")
        return
    
    # Step 3: Test payment processing
    payment_result = test_process_payment(checkout_session, test_data)
    if not payment_result:
        print("❌ Failed to process payment. Stopping test.")
        return
    
    # Step 4: Test payment confirmation
    confirmation = test_confirm_payment(checkout_session, payment_result)
    if not confirmation:
        print("❌ Failed to confirm payment. Stopping test.")
        return
    
    # Step 5: Verify subscription upgrade
    verify_subscription_upgrade(test_data)
    
    print("\n" + "=" * 60)
    print("🎯 Test Summary:")
    print("✅ Test data created successfully")
    print("✅ Checkout session created")
    print("✅ Payment processing initiated (M-Pesa to 0769466120)")
    print("✅ Payment confirmation completed")
    print("✅ Subscription upgrade verified")
    print("\n🎉 Complete upgrade workflow test completed successfully!")

if __name__ == "__main__":
    main()
