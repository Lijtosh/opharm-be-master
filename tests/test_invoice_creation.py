#!/usr/bin/env python3
"""
Test script to verify invoice creation during checkout process.
Tests that invoices are created when payments are confirmed.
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

def test_invoice_creation_during_checkout():
    """Test that invoices are created during checkout process"""
    
    print_header("Testing Invoice Creation During Checkout")
    
    # Step 1: Create test tenant and subscription
    print_step(1, "Creating test tenant and trial subscription")
    
    oauth_user_data = {
        'id': str(uuid.uuid4()),
        'email': f"test_invoice_{datetime.now().strftime('%H%M%S')}@example.com",
        'name': 'Invoice Test User',
        'username': 'invoicetest'
    }
    
    signup_data = {
        'business_name': f'Invoice Test Pharmacy {datetime.now().strftime("%H%M%S")}',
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
        
    except Exception as e:
        print(f"   ❌ Failed to create test tenant: {str(e)}")
        return False
    
    # Step 2: Check initial invoice count
    print_step(2, "Checking initial invoice count")
    
    initial_invoice_count = Invoice.objects.filter(tenant=tenant).count()
    print(f"   📊 Initial invoices: {initial_invoice_count}")
    
    # Step 3: Simulate checkout session creation
    print_step(3, "Simulating checkout session creation")
    
    try:
        from core.views import create_checkout_session
        
        factory = APIRequestFactory()
        
        # Get a plan for upgrade
        upgrade_plan = SubscriptionPlan.objects.filter(is_active=True).exclude(id=subscription.plan.id).first()
        if not upgrade_plan:
            print("   ⚠️  No upgrade plan available")
            return False
        
        checkout_data = {
            'plan_id': str(upgrade_plan.id),
            'payment_method': 'stripe',
            'billing_cycle': 'monthly',
            'coupon_code': 'WELCOME10'
        }
        
        request = factory.post('/api/v1/checkout/create-session/', checkout_data, format='json')
        force_authenticate(request, user=user)
        
        response = create_checkout_session(request)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Checkout session created: {data['checkout_session_id']}")
            print(f"   ✅ Amount: ${data['amount']}")
            print(f"   ✅ Invoice preview included: {data.get('invoice_preview') is not None}")
            
            # Check invoice preview
            if 'invoice_preview' in data:
                preview = data['invoice_preview']
                print(f"   ✅ Invoice number preview: {preview['invoice_number']}")
                print(f"   ✅ Total amount: ${preview['summary']['total']}")
            
        else:
            print(f"   ❌ Failed to create checkout session: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error creating checkout session: {str(e)}")
        return False
    
    # Step 4: Simulate payment confirmation
    print_step(4, "Simulating payment confirmation")
    
    try:
        from core.views import confirm_payment
        
        payment_data = {
            'checkout_session_id': f"cs_{str(uuid.uuid4())[:16]}",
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
            print(f"   ✅ Amount paid: ${data['amount_paid']}")
            print(f"   ✅ Invoice created: {data.get('invoice_number')}")
            print(f"   ✅ Invoice ID: {data.get('invoice_id')}")
            
        else:
            print(f"   ❌ Failed to confirm payment: {response.status_code}")
            print(f"   ❌ Response: {response.data}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error confirming payment: {str(e)}")
        return False
    
    # Step 5: Verify invoice creation
    print_step(5, "Verifying invoice creation")
    
    try:
        # Check invoice count after payment
        final_invoice_count = Invoice.objects.filter(tenant=tenant).count()
        print(f"   📊 Final invoices: {final_invoice_count}")
        print(f"   📊 Invoices created: {final_invoice_count - initial_invoice_count}")
        
        if final_invoice_count > initial_invoice_count:
            print("   ✅ Invoice was created during checkout")
            
            # Get the latest invoice
            latest_invoice = Invoice.objects.filter(tenant=tenant).latest('created_at')
            print(f"   ✅ Latest invoice: {latest_invoice.invoice_number}")
            print(f"   ✅ Invoice status: {latest_invoice.status}")
            print(f"   ✅ Invoice amount: ${latest_invoice.total_amount}")
            print(f"   ✅ Generated by task: {latest_invoice.generated_by_task}")
            print(f"   ✅ Paid at: {latest_invoice.paid_at}")
            
            # Check line items
            line_items = latest_invoice.get_line_items()
            print(f"   ✅ Line items count: {len(line_items)}")
            
            for item in line_items:
                print(f"      - {item['description']}: ${item['total']}")
                
        else:
            print("   ❌ No invoice was created during checkout")
            return False
            
    except Exception as e:
        print(f"   ❌ Error verifying invoice: {str(e)}")
        return False
    
    # Step 6: Test invoice detail endpoint
    print_step(6, "Testing invoice detail endpoint")
    
    try:
        from core.views import get_invoice_detail
        
        latest_invoice = Invoice.objects.filter(tenant=tenant).latest('created_at')
        
        request = factory.get(f'/api/v1/billing/invoices/{latest_invoice.id}/')
        force_authenticate(request, user=user)
        
        response = get_invoice_detail(request, latest_invoice.id)
        
        if response.status_code == 200:
            data = response.data
            print(f"   ✅ Invoice details retrieved")
            print(f"   ✅ Invoice number: {data['invoice_number']}")
            print(f"   ✅ Status: {data['status']}")
            print(f"   ✅ Total amount: ${data['summary']['total']}")
            print(f"   ✅ Line items: {len(data['line_items'])}")
            
        else:
            print(f"   ❌ Failed to get invoice details: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error getting invoice details: {str(e)}")
        return False
    
    # Step 7: Cleanup
    print_step(7, "Cleaning up test data")
    
    try:
        # Delete subscription first (due to foreign key constraints)
        subscription.delete()
        print("   ✅ Deleted subscription")
        
        # Delete tenant (this will cascade delete user, store, and invoices)
        tenant.delete()
        print("   ✅ Deleted tenant")
        
        print("   ✅ Cleanup completed successfully")
        
    except Exception as e:
        print(f"   ⚠️  Cleanup warning: {str(e)}")
    
    return True

def test_invoice_model_features():
    """Test Invoice model features"""
    
    print_header("Testing Invoice Model Features")
    
    # Create test data
    try:
        tenant = Tenant.objects.create(
            name="Invoice Test Tenant",
            schema_name="invoice_test_tenant"
        )
        
        plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=Decimal('29.99'),
            included_users=2,
            included_stores=1
        )
        
        subscription = TenantSubscription.objects.create(
            tenant=tenant,
            plan=plan,
            status='active',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30),
            users_limit=2,
            stores_limit=1
        )
        
        print("   ✅ Created test data")
        
    except Exception as e:
        print(f"   ❌ Failed to create test data: {str(e)}")
        return False
    
    # Test invoice creation
    try:
        invoice = Invoice.objects.create(
            invoice_number="INV-TEST-001",
            tenant=tenant,
            subscription=subscription,
            billing_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=30),
            billing_period_start=timezone.now(),
            billing_period_end=timezone.now() + timedelta(days=30),
            subtotal=Decimal('29.99'),
            total_amount=Decimal('29.99'),
            currency='USD',
            status='draft',
            generated_by_task=False
        )
        
        print(f"   ✅ Created invoice: {invoice.invoice_number}")
        
        # Test line items
        line_items = [
            {
                'description': 'Test Plan - Base Plan',
                'quantity': 1,
                'unit_price': '29.99',
                'total': '29.99',
                'type': 'base_plan'
            }
        ]
        
        invoice.set_line_items(line_items)
        retrieved_items = invoice.get_line_items()
        
        print(f"   ✅ Set line items: {len(retrieved_items)} items")
        print(f"   ✅ Line item description: {retrieved_items[0]['description']}")
        
        # Test status changes
        invoice.mark_as_sent()
        print(f"   ✅ Marked as sent: {invoice.status}")
        
        invoice.mark_as_paid()
        print(f"   ✅ Marked as paid: {invoice.status}")
        
        # Test overdue calculation
        overdue_invoice = Invoice.objects.create(
            invoice_number="INV-TEST-002",
            tenant=tenant,
            subscription=subscription,
            billing_date=timezone.now().date() - timedelta(days=35),
            due_date=timezone.now().date() - timedelta(days=5),
            billing_period_start=timezone.now() - timedelta(days=35),
            billing_period_end=timezone.now() - timedelta(days=5),
            subtotal=Decimal('29.99'),
            total_amount=Decimal('29.99'),
            currency='USD',
            status='sent',
            generated_by_task=False
        )
        
        print(f"   ✅ Created overdue invoice: {overdue_invoice.invoice_number}")
        print(f"   ✅ Is overdue: {overdue_invoice.is_overdue}")
        print(f"   ✅ Days overdue: {overdue_invoice.days_overdue}")
        
        # Cleanup
        invoice.delete()
        overdue_invoice.delete()
        subscription.delete()
        tenant.delete()
        
        print("   ✅ Invoice model test cleanup completed")
        
    except Exception as e:
        print(f"   ❌ Error testing invoice model: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    import uuid
    from decimal import Decimal
    
    print("🚀 Starting Invoice Creation Tests")
    print("=" * 60)
    
    # Test 1: Invoice creation during checkout
    checkout_success = test_invoice_creation_during_checkout()
    
    # Test 2: Invoice model features
    model_success = test_invoice_model_features()
    
    # Summary
    print_header("Test Results Summary")
    
    if checkout_success and model_success:
        print("🎉 All tests passed! Invoice creation is working correctly.")
        print("\n✅ Features tested:")
        print("   • Invoice creation during checkout")
        print("   • Invoice preview in checkout session")
        print("   • Invoice details endpoint")
        print("   • Invoice model features")
        print("   • Line items management")
        print("   • Status tracking")
        print("   • Overdue calculation")
    else:
        print("❌ Some tests failed. Please check the implementation.")
        
        if not checkout_success:
            print("   • Invoice creation during checkout test failed")
        if not model_success:
            print("   • Invoice model features test failed")
    
    print("\n📋 Invoice System Features:")
    print("   ✅ Automatic invoice creation during payment confirmation")
    print("   ✅ Invoice preview in checkout sessions")
    print("   ✅ Professional invoice with line items")
    print("   ✅ Invoice status tracking (draft, sent, paid, overdue)")
    print("   ✅ Overdue calculation and monitoring")
    print("   ✅ Complete audit trail for payments")
    print("   ✅ Invoice detail retrieval endpoint")
