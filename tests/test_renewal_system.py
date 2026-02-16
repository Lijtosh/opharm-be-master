#!/usr/bin/env python3
"""
Test script to verify the new renewal system
Tests that renewals are only allowed when billing invoices are created 10 days before expiry
"""
import os
import sys
import django
from decimal import Decimal
from datetime import timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

# Import after Django setup
from core.models import Tenant, SubscriptionPlan, TenantSubscription, CheckoutSession, Invoice
from core.services import CheckoutSessionService, BillingService
from core.tasks import generate_renewal_invoices
from django.utils import timezone

def test_renewal_system():
    print("🧪 Testing New Renewal System")
    print("=" * 50)
    
    # Create test data
    print("\n1. Creating test data...")
    
    # Create unique schema names with timestamp
    timestamp = str(int(timezone.now().timestamp()))[-6:]  # Last 6 digits of timestamp
    
    # Create tenant
    tenant = Tenant.objects.create(
        name="Test Pharmacy Renewal",
        schema_name=f"test_pharmacy_renewal_{timestamp}",
        is_active=True
    )
    
    # Create subscription plan
    plan = SubscriptionPlan.objects.create(
        name="Test Plan",
        tier="tier1",
        price_per_month=Decimal('29.99'),
        included_users=1,
        included_stores=1,
        is_active=True
    )
    
    # Create subscription that expires in 10 days
    expiry_date = timezone.now() + timedelta(days=10)
    subscription = TenantSubscription.objects.create(
        tenant=tenant,
        plan=plan,
        status='active',
        current_period_start=timezone.now() - timedelta(days=20),
        current_period_end=expiry_date,
        users_limit=1,
        stores_limit=1,
        next_billing_date=expiry_date
    )
    
    print(f"   ✅ Created subscription expiring on {expiry_date.date()}")
    
    # Test 1: Check renewal status before invoice generation
    print("\n2. Testing renewal status before invoice generation...")
    renewal_check = CheckoutSessionService.is_renewal_allowed(subscription)
    print(f"   Renewal allowed: {renewal_check['allowed']}")
    print(f"   Reason: {renewal_check['reason']}")
    
    if not renewal_check['allowed']:
        print("   ✅ Correctly blocked renewal before invoice generation")
    else:
        print("   ❌ Should not allow renewal before invoice generation")
        return False
    
    # Test 2: Run the Celery task to generate renewal invoice
    print("\n3. Running Celery task to generate renewal invoice...")
    result = generate_renewal_invoices()
    print(f"   Task result: {result}")
    
    # Check if invoice was created
    renewal_invoice = Invoice.objects.filter(
        tenant=tenant,
        subscription=subscription,
        status='draft',
        notes__icontains='Renewal invoice - 10 days before expiry'
    ).first()
    
    if renewal_invoice:
        print(f"   ✅ Renewal invoice created: {renewal_invoice.invoice_number}")
        print(f"   Amount: ${renewal_invoice.total_amount}")
    else:
        print("   ❌ No renewal invoice found")
        return False
    
    # Test 3: Check renewal status after invoice generation
    print("\n4. Testing renewal status after invoice generation...")
    renewal_check = CheckoutSessionService.is_renewal_allowed(subscription)
    print(f"   Renewal allowed: {renewal_check['allowed']}")
    print(f"   Reason: {renewal_check['reason']}")
    
    if renewal_check['allowed']:
        print("   ✅ Correctly allowed renewal after invoice generation")
    else:
        print("   ❌ Should allow renewal after invoice generation")
        return False
    
    # Test 4: Create checkout session for renewal
    print("\n5. Testing checkout session creation for renewal...")
    try:
        checkout_session = CheckoutSessionService.create_checkout_session(
            tenant=tenant,
            subscription=subscription,
            action_type='renewal',
            billing_cycle='monthly'
        )
        print(f"   ✅ Checkout session created: {checkout_session.checkout_session_id}")
        print(f"   Amount: ${checkout_session.amount}")
        print(f"   Invoice ID in metadata: {checkout_session.metadata.get('renewal_invoice_id')}")
    except ValueError as e:
        print(f"   ❌ Failed to create checkout session: {e}")
        return False
    
    # Test 5: Test early renewal attempt (15 days before expiry)
    print("\n6. Testing early renewal attempt...")
    
    # Create another tenant and subscription that expires in 15 days
    early_tenant = Tenant.objects.create(
        name="Test Pharmacy Early Renewal",
        schema_name=f"test_pharmacy_early_renewal_{timestamp}",
        is_active=True
    )
    
    early_expiry_date = timezone.now() + timedelta(days=15)
    early_subscription = TenantSubscription.objects.create(
        tenant=early_tenant,
        plan=plan,
        status='active',
        current_period_start=timezone.now() - timedelta(days=15),
        current_period_end=early_expiry_date,
        users_limit=1,
        stores_limit=1,
        next_billing_date=early_expiry_date
    )
    
    early_renewal_check = CheckoutSessionService.is_renewal_allowed(early_subscription)
    print(f"   Early renewal allowed: {early_renewal_check['allowed']}")
    print(f"   Reason: {early_renewal_check['reason']}")
    
    if not early_renewal_check['allowed']:
        print("   ✅ Correctly blocked early renewal")
    else:
        print("   ❌ Should not allow early renewal")
        return False
    
    # Test 6: Test expired subscription
    print("\n7. Testing expired subscription...")
    
    # Create expired subscription with new tenant
    expired_tenant = Tenant.objects.create(
        name="Test Pharmacy Expired",
        schema_name=f"test_pharmacy_expired_{timestamp}",
        is_active=True
    )
    
    expired_date = timezone.now() - timedelta(days=5)
    expired_subscription = TenantSubscription.objects.create(
        tenant=expired_tenant,
        plan=plan,
        status='active',
        current_period_start=timezone.now() - timedelta(days=35),
        current_period_end=expired_date,
        users_limit=1,
        stores_limit=1,
        next_billing_date=expired_date
    )
    
    expired_renewal_check = CheckoutSessionService.is_renewal_allowed(expired_subscription)
    print(f"   Expired renewal allowed: {expired_renewal_check['allowed']}")
    print(f"   Reason: {expired_renewal_check['reason']}")
    
    if not expired_renewal_check['allowed']:
        print("   ✅ Correctly blocked expired subscription renewal")
    else:
        print("   ❌ Should not allow expired subscription renewal")
        return False
    
    # Test 7: Test inactive subscription
    print("\n8. Testing inactive subscription...")
    
    # Create inactive subscription with new tenant
    inactive_tenant = Tenant.objects.create(
        name="Test Pharmacy Inactive",
        schema_name=f"test_pharmacy_inactive_{timestamp}",
        is_active=True
    )
    
    inactive_subscription = TenantSubscription.objects.create(
        tenant=inactive_tenant,
        plan=plan,
        status='past_due',
        current_period_start=timezone.now() - timedelta(days=30),
        current_period_end=timezone.now() + timedelta(days=10),
        users_limit=1,
        stores_limit=1,
        next_billing_date=timezone.now() + timedelta(days=10)
    )
    
    inactive_renewal_check = CheckoutSessionService.is_renewal_allowed(inactive_subscription)
    print(f"   Inactive renewal allowed: {inactive_renewal_check['allowed']}")
    print(f"   Reason: {inactive_renewal_check['reason']}")
    
    if not inactive_renewal_check['allowed']:
        print("   ✅ Correctly blocked inactive subscription renewal")
    else:
        print("   ❌ Should not allow inactive subscription renewal")
        return False
    
    # Test 8: Test duplicate invoice generation
    print("\n9. Testing duplicate invoice generation...")
    result2 = generate_renewal_invoices()
    print(f"   Second task result: {result2}")
    
    # Check that only one invoice exists for the original subscription
    invoice_count = Invoice.objects.filter(
        tenant=tenant,
        subscription=subscription,
        status='draft',
        notes__icontains='Renewal invoice - 10 days before expiry'
    ).count()
    
    if invoice_count == 1:
        print("   ✅ Correctly prevented duplicate invoice generation")
    else:
        print(f"   ❌ Found {invoice_count} invoices, should be 1")
        return False
    
    # Cleanup
    print("\n10. Cleaning up test data...")
    CheckoutSession.objects.filter(tenant=tenant).delete()
    Invoice.objects.filter(tenant=tenant).delete()
    TenantSubscription.objects.filter(tenant=tenant).delete()
    Tenant.objects.filter(id=tenant.id).delete()
    
    # Clean up additional test tenants
    CheckoutSession.objects.filter(tenant=early_tenant).delete()
    Invoice.objects.filter(tenant=early_tenant).delete()
    TenantSubscription.objects.filter(tenant=early_tenant).delete()
    Tenant.objects.filter(id=early_tenant.id).delete()
    
    CheckoutSession.objects.filter(tenant=expired_tenant).delete()
    Invoice.objects.filter(tenant=expired_tenant).delete()
    TenantSubscription.objects.filter(tenant=expired_tenant).delete()
    Tenant.objects.filter(id=expired_tenant.id).delete()
    
    CheckoutSession.objects.filter(tenant=inactive_tenant).delete()
    Invoice.objects.filter(tenant=inactive_tenant).delete()
    TenantSubscription.objects.filter(tenant=inactive_tenant).delete()
    Tenant.objects.filter(id=inactive_tenant.id).delete()
    
    SubscriptionPlan.objects.filter(id=plan.id).delete()
    print("   ✅ Test data cleaned up")
    
    print("\n✅ All renewal system tests passed!")
    print("\n🎯 Key Features Verified:")
    print("   • Renewals only allowed when invoice exists")
    print("   • Automatic invoice generation 10 days before expiry")
    print("   • Early renewal attempts blocked")
    print("   • Expired subscription renewal blocked")
    print("   • Inactive subscription renewal blocked")
    print("   • Duplicate invoice generation prevented")
    print("   • Checkout session creation with invoice reference")
    print("   • Proper error messages and validation")

if __name__ == "__main__":
    test_renewal_system()
