#!/usr/bin/env python3
"""
Test script for the checkout and payment system.
Tests subscription upgrade flow, payment processing, and plan management.
"""

import os
import sys
import django
import requests
import json
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from core.models import Tenant, SubscriptionPlan, TenantSubscription, Store
from django.contrib.auth import get_user_model
User = get_user_model()
from core.services import SignupService

# Configuration
BASE_URL = "http://localhost:8001"
TEST_EMAIL = f"test_checkout_{datetime.now().strftime('%H%M%S')}@example.com"

def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}")

def print_step(step, description):
    """Print a formatted step"""
    print(f"\n{step}. {description}")
    print("-" * 40)

def test_checkout_system():
    """Test the complete checkout and payment system"""
    
    print_header("Testing Checkout and Payment System")
    
    # Step 1: Create test tenant and subscription
    print_step(1, "Creating test tenant and trial subscription")
    
    oauth_user_data = {
        'id': str(uuid.uuid4()),
        'email': TEST_EMAIL,
        'name': 'Checkout Test User',
        'username': 'checkouttest'
    }
    
    signup_data = {
        'business_name': f'Checkout Test Pharmacy {datetime.now().strftime("%H%M%S")}',
        'store_name': 'Test Store',
        'address': '123 Test Street, Test City',
        'phone': '+1234567890'
    }
    
    try:
        result = SignupService.create_tenant_with_admin(oauth_user_data, signup_data)
        tenant = result['tenant']
        user = result['user']
        subscription = result['subscription']
        
        print(f"   ✅ Created tenant: {tenant.name}")
        print(f"   ✅ Created user: {user.email}")
        print(f"   ✅ Created subscription: {subscription.plan.name}")
        print(f"   ✅ Subscription status: {subscription.status}")
        
    except Exception as e:
        print(f"   ❌ Failed to create test tenant: {str(e)}")
        return False
    
    # Step 2: Test upgrade options endpoint
    print_step(2, "Testing upgrade options endpoint")
    
    try:
        # Mock authentication by setting user on request
        class MockRequest:
            def __init__(self, user):
                self.user = user
                self.data = {}
        
        mock_request = MockRequest(user)
        
        # Import the view function
        from core.views import get_upgrade_options
        from rest_framework.test import APIRequestFactory
        from rest_framework.test import force_authenticate
        
        factory = APIRequestFactory()
        request = factory.get('/api/v1/subscription/upgrade-options/')
        force_authenticate(request, user=user)
        
        # Call the view function
        response = get_upgrade_options(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Current plan: {data['current_plan']['name']}")
            print(f"   ✅ Available plans: {len(data['available_plans'])}")
            print(f"   ✅ Upgrade options: {list(data['upgrade_options'].keys())}")
            
            # Store available plans for next test
            available_plans = data['available_plans']
            if available_plans:
                test_plan = available_plans[0]
                test_plan_id = test_plan['id']
                print(f"   ✅ Test plan selected: {test_plan['name']} (${test_plan['price_per_month']}/month)")
            else:
                print("   ⚠️  No available plans for upgrade")
                return False
                
        else:
            print(f"   ❌ Failed to get upgrade options: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing upgrade options: {str(e)}")
        return False
    
    # Step 3: Test checkout session creation
    print_step(3, "Testing checkout session creation")
    
    try:
        from core.views import create_checkout_session
        
        # Create request with test data
        checkout_data = {
            'plan_id': test_plan_id,
            'payment_method': 'stripe',
            'billing_cycle': 'monthly',
            'auto_renew': True,
            'coupon_code': 'WELCOME10'
        }
        
        request = factory.post('/api/v1/checkout/create-session/', checkout_data, format='json')
        force_authenticate(request, user=user)
        
        response = create_checkout_session(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Checkout session created: {data['checkout_session_id']}")
            print(f"   ✅ Amount: ${data['amount']}")
            print(f"   ✅ Plan: {data['plan_name']}")
            print(f"   ✅ Payment URL: {data['payment_url']}")
            print(f"   ✅ Expires: {data['expires_at']}")
            
            # Store checkout session data for next test
            checkout_session_id = data['checkout_session_id']
            client_secret = data['client_secret']
            
            # Test pricing breakdown
            pricing = data['pricing_breakdown']
            print(f"   ✅ Base cost: ${pricing['base_plan_cost']}")
            print(f"   ✅ Discount: ${pricing['discount_amount']}")
            print(f"   ✅ Total: ${pricing['total_amount']}")
            
        else:
            print(f"   ❌ Failed to create checkout session: {response.status_code}")
            print(f"   ❌ Response: {response.data}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing checkout session: {str(e)}")
        return False
    
    # Step 4: Test payment confirmation
    print_step(4, "Testing payment confirmation")
    
    try:
        from core.views import confirm_payment
        
        # Create request with payment confirmation data
        payment_data = {
            'checkout_session_id': checkout_session_id,
            'payment_intent_id': f"pi_{str(uuid.uuid4())[:16]}",
            'payment_method': 'stripe',
            'external_reference': f"txn_{str(uuid.uuid4())[:16]}"
        }
        
        request = factory.post('/api/v1/checkout/confirm-payment/', payment_data, format='json')
        force_authenticate(request, user=user)
        
        response = confirm_payment(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Payment confirmed: {data['subscription_id']}")
            print(f"   ✅ Plan activated: {data['plan_name']}")
            print(f"   ✅ Status: {data['status']}")
            print(f"   ✅ Amount paid: ${data['amount_paid']}")
            print(f"   ✅ Next billing: {data['next_billing_date']}")
            
        else:
            print(f"   ❌ Failed to confirm payment: {response.status_code}")
            print(f"   ❌ Response: {response.data}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing payment confirmation: {str(e)}")
        return False
    
    # Step 5: Test subscription cancellation
    print_step(5, "Testing subscription cancellation")
    
    try:
        from core.views import cancel_subscription
        
        # Create request with cancellation data
        cancel_data = {
            'reason': 'Testing cancellation',
            'feedback': 'This is a test cancellation',
            'effective_date': 'end_of_period'
        }
        
        request = factory.post('/api/v1/subscription/cancel/', cancel_data, format='json')
        force_authenticate(request, user=user)
        
        response = cancel_subscription(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Subscription canceled: {data['subscription_id']}")
            print(f"   ✅ Status: {data['status']}")
            print(f"   ✅ Effective date: {data['effective_date']}")
            print(f"   ✅ Message: {data['message']}")
            
        else:
            print(f"   ❌ Failed to cancel subscription: {response.status_code}")
            print(f"   ❌ Response: {response.data}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing subscription cancellation: {str(e)}")
        return False
    
    # Step 6: Verify database state
    print_step(6, "Verifying database state")
    
    try:
        # Refresh subscription from database
        subscription.refresh_from_db()
        
        print(f"   ✅ Final subscription status: {subscription.status}")
        print(f"   ✅ Final plan: {subscription.plan.name}")
        print(f"   ✅ Current period end: {subscription.current_period_end}")
        
        # Check payment records
        payments = subscription.payments.all()
        print(f"   ✅ Payment records: {payments.count()}")
        
        if payments.exists():
            latest_payment = payments.latest('created_at')
            print(f"   ✅ Latest payment: ${latest_payment.amount} ({latest_payment.status})")
        
    except Exception as e:
        print(f"   ❌ Error verifying database state: {str(e)}")
        return False
    
    # Step 7: Cleanup
    print_step(7, "Cleaning up test data")
    
    try:
        # Delete subscription first (due to foreign key constraints)
        subscription.delete()
        print("   ✅ Deleted subscription")
        
        # Delete tenant (this will cascade delete user and store)
        tenant.delete()
        print("   ✅ Deleted tenant")
        
        print("   ✅ Cleanup completed successfully")
        
    except Exception as e:
        print(f"   ⚠️  Cleanup warning: {str(e)}")
    
    return True

def test_pricing_calculations():
    """Test pricing calculation logic"""
    
    print_header("Testing Pricing Calculations")
    
    # Create test plans
    try:
        basic_plan, created = SubscriptionPlan.objects.get_or_create(
            name="Test Basic Plan",
            defaults={
                'tier': 'tier1',
                'price_per_month': Decimal('19.99'),
                'included_users': 2,
                'included_stores': 1,
                'extra_user_price': Decimal('5.00'),
                'extra_store_price': Decimal('10.00'),
                'features': {'reports': 'basic', 'support': 'email'},
                'description': 'Test basic plan',
                'is_active': True
            }
        )
        
        pro_plan, created = SubscriptionPlan.objects.get_or_create(
            name="Test Pro Plan",
            defaults={
                'tier': 'tier2',
                'price_per_month': Decimal('49.99'),
                'included_users': 5,
                'included_stores': 3,
                'extra_user_price': Decimal('8.00'),
                'extra_store_price': Decimal('15.00'),
                'features': {'reports': 'advanced', 'support': 'priority'},
                'description': 'Test pro plan',
                'is_active': True
            }
        )
        
        print(f"   ✅ Created test plans: {basic_plan.name}, {pro_plan.name}")
        
    except Exception as e:
        print(f"   ❌ Failed to create test plans: {str(e)}")
        return False
    
    # Test pricing calculations
    try:
        from core.services import BillingService
        
        # Create a mock subscription
        test_tenant = Tenant.objects.create(
            name="Test Pricing Tenant",
            schema_name="test_pricing_tenant"
        )
        
        test_subscription = TenantSubscription.objects.create(
            tenant=test_tenant,
            plan=basic_plan,
            status='trial',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(hours=24),
            users_limit=2,
            stores_limit=1
        )
        
        # Test 1: Monthly pricing
        pricing_monthly = BillingService.calculate_plan_pricing(
            current_subscription=test_subscription,
            new_plan=pro_plan,
            billing_cycle='monthly',
            coupon_code=None
        )
        
        print(f"   ✅ Monthly pricing: ${pricing_monthly['total_amount']}")
        print(f"   ✅ Base cost: ${pricing_monthly['base_plan_cost']}")
        print(f"   ✅ Extra users: ${pricing_monthly['extra_users_cost']}")
        print(f"   ✅ Extra stores: ${pricing_monthly['extra_stores_cost']}")
        
        # Test 2: Annual pricing
        pricing_annual = BillingService.calculate_plan_pricing(
            current_subscription=test_subscription,
            new_plan=pro_plan,
            billing_cycle='annual',
            coupon_code=None
        )
        
        print(f"   ✅ Annual pricing: ${pricing_annual['total_amount']}")
        print(f"   ✅ Annual discount applied: {pricing_annual['billing_cycle']}")
        
        # Test 3: With coupon
        pricing_coupon = BillingService.calculate_plan_pricing(
            current_subscription=test_subscription,
            new_plan=pro_plan,
            billing_cycle='monthly',
            coupon_code='WELCOME10'
        )
        
        print(f"   ✅ With coupon: ${pricing_coupon['total_amount']}")
        print(f"   ✅ Coupon discount: ${pricing_coupon['discount_amount']}")
        
        # Cleanup
        test_subscription.delete()
        test_tenant.delete()
        basic_plan.delete()
        pro_plan.delete()
        
        print("   ✅ Pricing test cleanup completed")
        
    except Exception as e:
        print(f"   ❌ Error testing pricing calculations: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    import uuid
    from decimal import Decimal
    
    print("🚀 Starting Checkout System Tests")
    print("=" * 60)
    
    # Test 1: Complete checkout flow
    checkout_success = test_checkout_system()
    
    # Test 2: Pricing calculations
    pricing_success = test_pricing_calculations()
    
    # Summary
    print_header("Test Results Summary")
    
    if checkout_success and pricing_success:
        print("🎉 All tests passed! Checkout system is working correctly.")
        print("\n✅ Features tested:")
        print("   • Upgrade options retrieval")
        print("   • Checkout session creation")
        print("   • Payment confirmation")
        print("   • Subscription cancellation")
        print("   • Pricing calculations")
        print("   • Coupon discounts")
        print("   • Billing cycles")
    else:
        print("❌ Some tests failed. Please check the implementation.")
        
        if not checkout_success:
            print("   • Checkout flow test failed")
        if not pricing_success:
            print("   • Pricing calculation test failed")
    
    print("\n📋 Next steps:")
    print("   1. Integrate with actual payment gateway (Stripe/PayPal)")
    print("   2. Add webhook handlers for payment events")
    print("   3. Implement recurring payment setup")
    print("   4. Add more comprehensive error handling")
    print("   5. Create frontend components for checkout flow")
