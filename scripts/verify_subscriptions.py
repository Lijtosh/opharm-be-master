#!/usr/bin/env python
"""
Script to verify the test subscription plans and tenant subscriptions.
"""

import os
import sys
import django
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.utils import timezone
from core.models import Tenant, SubscriptionPlan, TenantSubscription, SubscriptionPayment

def display_subscription_plans():
    """Display all available subscription plans."""
    
    print("📋 AVAILABLE SUBSCRIPTION PLANS")
    print("="*60)
    
    plans = SubscriptionPlan.objects.filter(is_active=True).order_by('tier')
    
    if not plans.exists():
        print("❌ No subscription plans found!")
        return
    
    for plan in plans:
        print(f"\n🔹 {plan.name} ({plan.get_tier_display()})")
        print(f"   ID: {plan.id}")
        print(f"   Price: ${plan.price_per_month}/month")
        print(f"   Users: {plan.included_users} included, ${plan.extra_user_price} extra")
        print(f"   Stores: {plan.included_stores} included, ${plan.extra_store_price} extra")
        print(f"   Description: {plan.description}")
        print(f"   Features: {json.dumps(plan.features, indent=2)}")
        print(f"   Active: {plan.is_active}")

def display_tenant_subscriptions():
    """Display all tenant subscriptions."""
    
    print("\n\n🏢 TENANT SUBSCRIPTIONS")
    print("="*60)
    
    subscriptions = TenantSubscription.objects.select_related('tenant', 'plan').all()
    
    if not subscriptions.exists():
        print("❌ No tenant subscriptions found!")
        return
    
    for sub in subscriptions:
        print(f"\n🔹 {sub.tenant.name}")
        print(f"   Tenant ID: {sub.tenant.id}")
        print(f"   Subscription ID: {sub.id}")
        print(f"   Plan: {sub.plan.name} ({sub.plan.get_tier_display()})")
        print(f"   Status: {sub.status}")
        print(f"   Users: {sub.users_limit} + {sub.extra_users} extra = {sub.users_limit + sub.extra_users} total")
        print(f"   Stores: {sub.stores_limit} + {sub.extra_stores} extra = {sub.stores_limit + sub.extra_stores} total")
        print(f"   Period: {sub.current_period_start.strftime('%Y-%m-%d')} to {sub.current_period_end.strftime('%Y-%m-%d')}")
        print(f"   Next Billing: {sub.next_billing_date.strftime('%Y-%m-%d') if sub.next_billing_date else 'N/A'}")
        print(f"   Notes: {sub.notes}")

def display_payments():
    """Display all subscription payments."""
    
    print("\n\n💰 SUBSCRIPTION PAYMENTS")
    print("="*60)
    
    payments = SubscriptionPayment.objects.select_related('tenant', 'subscription').all()
    
    if not payments.exists():
        print("❌ No subscription payments found!")
        return
    
    for payment in payments:
        print(f"\n🔹 Payment ID: {payment.id}")
        print(f"   Tenant: {payment.tenant.name}")
        print(f"   Amount: ${payment.amount} {payment.currency}")
        print(f"   Status: {payment.status}")
        print(f"   Method: {payment.payment_method}")
        print(f"   Paid: {payment.paid_at.strftime('%Y-%m-%d %H:%M') if payment.paid_at else 'N/A'}")
        print(f"   Reference: {payment.external_reference}")
        print(f"   Notes: {payment.notes}")

def test_subscription_api():
    """Test the subscription API endpoints."""
    
    print("\n\n🔌 TESTING SUBSCRIPTION API ENDPOINTS")
    print("="*60)
    
    # Test subscription plans endpoint
    print("\n📋 Testing subscription plans endpoint...")
    try:
        from django.test import Client
        from django.urls import reverse
        
        client = Client()
        
        # Test subscription plans list
        response = client.get('/api/v1/subscription-plans/')
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Subscription plans endpoint: {len(data.get('results', []))} plans found")
        else:
            print(f"❌ Subscription plans endpoint failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error testing API: {e}")

def main():
    """Main function to verify subscriptions."""
    
    print("🔍 Verifying test subscriptions...")
    print()
    
    try:
        # Display subscription plans
        display_subscription_plans()
        
        # Display tenant subscriptions
        display_tenant_subscriptions()
        
        # Display payments
        display_payments()
        
        # Test API endpoints
        test_subscription_api()
        
        print("\n" + "="*60)
        print("✅ Verification completed successfully!")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 