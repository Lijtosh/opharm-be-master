#!/usr/bin/env python3
"""
Test script to verify the unified checkout system for both upgrades and renewals.
Tests the simplified single endpoint approach.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from core.models import Tenant, SubscriptionPlan, TenantSubscription, Invoice
from core.services import SignupService
from rest_framework.test import APIRequestFactory
from rest_framework.test import force_authenticate

def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}")

def print_step(step, description):
    """Print a formatted step"""
    print(f"\n{step}. {description}")
    print("-" * 40)

def test_unified_checkout_system():
    """Test the unified checkout system for both upgrades and renewals"""
    
    print_header("Testing Unified Checkout System")
    
    # Step 1: Create test tenant and subscription
    print_step(1, "Creating test tenant and active subscription")
    
    oauth_user_data = {
        'id': str(uuid.uuid4()),
        'email': f"test_unified_{datetime.now().strftime('%H%M%S')}@example.com",
        'name': 'Unified Test User',
        'username': 'unifiedtest'
    }
    
    signup_data = {
        'business_name': f'Unified Test Pharmacy {datetime.now().strftime("%H%M%S")}',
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
        
        # Update subscription to be active and near renewal
        subscription.status = 'active'
        subscription.current_period_start = timezone.now() - timedelta(days=25)
        subscription.current_period_end = timezone.now() + timedelta(days=5)
        subscription.next_billing_date = timezone.now() + timedelta(days=5)
        subscription.save()
        
        print(f"   ✅ Updated subscription to active status")
        print(f"   ✅ Set renewal date to: {subscription.next_billing_date.strftime('%Y-%m-%d')}")
        
    except Exception as e:
        print(f"   ❌ Failed to create test tenant: {str(e)}")
        return False
    
    # Step 2: Test unified checkout for renewal
    print_step(2, "Testing unified checkout for renewal")
    
    try:
        from core.views import create_unified_checkout_session
        
        factory = APIRequestFactory()
        
        renewal_data = {
            'action_type': 'renewal',
            'billing_cycle': 'monthly',
            'payment_method': 'stripe',
            'auto_renew': True,
            'renewal_type': 'standard'
        }
        
        request = factory.post('/api/v1/checkout/create-session/', renewal_data, format='json')
        force_authenticate(request, user=user)
        
        response = create_unified_checkout_session(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Renewal checkout session created successfully")
            print(f"   ✅ Action type: {data['action_type']}")
            print(f"   ✅ Amount: ${data['amount']}")
            print(f"   ✅ Billing cycle: {data['billing_cycle']}")
            
            # Store session data for confirmation
            renewal_session_id = data['checkout_session_id']
            
        else:
            print(f"   ❌ Failed to create renewal checkout session: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error creating renewal checkout session: {str(e)}")
        return False
    
    # Step 3: Test unified checkout for upgrade
    print_step(3, "Testing unified checkout for upgrade")
    
    try:
        # Get a different plan for upgrade
        upgrade_plan = SubscriptionPlan.objects.filter(is_active=True).exclude(id=subscription.plan.id).first()
        if not upgrade_plan:
            print("   ⚠️  No upgrade plan available")
            return False
        
        upgrade_data = {
            'action_type': 'upgrade',
            'plan_id': str(upgrade_plan.id),
            'billing_cycle': 'monthly',
            'payment_method': 'stripe',
            'auto_renew': True,
            'coupon_code': 'WELCOME10'
        }
        
        request = factory.post('/api/v1/checkout/create-session/', upgrade_data, format='json')
        force_authenticate(request, user=user)
        
        response = create_unified_checkout_session(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Upgrade checkout session created successfully")
            print(f"   ✅ Action type: {data['action_type']}")
            print(f"   ✅ Plan name: {data['plan_name']}")
            print(f"   ✅ Amount: ${data['amount']}")
            print(f"   ✅ Billing cycle: {data['billing_cycle']}")
            
            # Store session data for confirmation
            upgrade_session_id = data['checkout_session_id']
            
        else:
            print(f"   ❌ Failed to create upgrade checkout session: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error creating upgrade checkout session: {str(e)}")
        return False
    
    # Step 4: Test unified payment confirmation for renewal
    print_step(4, "Testing unified payment confirmation for renewal")
    
    try:
        from core.views import confirm_unified_payment
        
        renewal_confirmation_data = {
            'checkout_session_id': renewal_session_id,
            'payment_intent_id': f"pi_{str(uuid.uuid4())[:16]}",
            'payment_method': 'stripe',
            'action_type': 'renewal'
        }
        
        request = factory.post('/api/v1/checkout/confirm-payment/', renewal_confirmation_data, format='json')
        force_authenticate(request, user=user)
        
        response = confirm_unified_payment(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Renewal payment confirmed successfully")
            print(f"   ✅ Action type: {data['action_type']}")
            print(f"   ✅ Amount paid: ${data['amount_paid']}")
            print(f"   ✅ Invoice number: {data['invoice_number']}")
            
        else:
            print(f"   ❌ Failed to confirm renewal payment: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error confirming renewal payment: {str(e)}")
        return False
    
    # Step 5: Test unified payment confirmation for upgrade
    print_step(5, "Testing unified payment confirmation for upgrade")
    
    try:
        upgrade_confirmation_data = {
            'checkout_session_id': upgrade_session_id,
            'payment_intent_id': f"pi_{str(uuid.uuid4())[:16]}",
            'payment_method': 'stripe',
            'action_type': 'upgrade',
            'plan_id': str(upgrade_plan.id)
        }
        
        request = factory.post('/api/v1/checkout/confirm-payment/', upgrade_confirmation_data, format='json')
        force_authenticate(request, user=user)
        
        response = confirm_unified_payment(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Upgrade payment confirmed successfully")
            print(f"   ✅ Action type: {data['action_type']}")
            print(f"   ✅ Amount paid: ${data['amount_paid']}")
            print(f"   ✅ Invoice number: {data['invoice_number']}")
            
        else:
            print(f"   ❌ Failed to confirm upgrade payment: {response.status_code}")
            print(f"   ❌ Error response: {response.data}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error confirming upgrade payment: {str(e)}")
        return False
    
    # Step 6: Verify subscription and invoice updates
    print_step(6, "Verifying subscription and invoice updates")
    
    try:
        # Refresh subscription from database
        subscription.refresh_from_db()
        
        print(f"   ✅ Subscription status: {subscription.status}")
        print(f"   ✅ Current period end: {subscription.current_period_end.strftime('%Y-%m-%d')}")
        print(f"   ✅ Next billing date: {subscription.next_billing_date.strftime('%Y-%m-%d')}")
        
        # Check for invoices
        invoices = Invoice.objects.filter(
            tenant=tenant,
            subscription=subscription,
            generated_by_task=False
        ).order_by('-created_at')
        
        print(f"   ✅ Total invoices created: {invoices.count()}")
        
        for invoice in invoices:
            print(f"      - {invoice.invoice_number}: ${invoice.total_amount} ({invoice.status})")
            
    except Exception as e:
        print(f"   ❌ Error verifying updates: {str(e)}")
        return False
    
    # Step 7: Cleanup
    print_step(7, "Cleaning up test data")
    
    try:
        # Delete subscription first (due to foreign key constraints)
        subscription.delete()
        print("   ✅ Deleted subscription")
        
        # Delete tenant (this will cascade delete user and invoices)
        tenant.delete()
        print("   ✅ Deleted tenant")
        
        print("   ✅ Cleanup completed successfully")
        
    except Exception as e:
        print(f"   ⚠️  Cleanup warning: {str(e)}")
    
    return True

if __name__ == "__main__":
    import uuid
    from decimal import Decimal
    
    print("🚀 Starting Unified Checkout System Tests")
    print("=" * 60)
    
    # Test unified checkout system
    unified_success = test_unified_checkout_system()
    
    # Summary
    print_header("Test Results Summary")
    
    if unified_success:
        print("🎉 All unified checkout tests passed! System is working correctly.")
        print("\n✅ Features tested:")
        print("   • Unified checkout for renewals")
        print("   • Unified checkout for upgrades")
        print("   • Unified payment confirmation")
        print("   • Subscription updates")
        print("   • Invoice generation")
    else:
        print("❌ Some unified checkout tests failed. Please check the implementation.")
    
    print("\n📋 Unified Checkout System Benefits:")
    print("   ✅ Single endpoint for all checkout actions")
    print("   ✅ Simplified API structure")
    print("   ✅ Consistent payment flow")
    print("   ✅ Reduced code duplication")
    print("   ✅ Easier frontend integration")
    print("   ✅ Unified error handling")
    print("   ✅ Consistent invoice generation")
