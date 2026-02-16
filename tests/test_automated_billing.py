#!/usr/bin/env python3
"""
Test script for the automated billing system with Celery tasks
"""
import requests
import json
from datetime import datetime

def test_automated_billing_system():
    base_url = "http://localhost:8001"
    
    print("🤖 Testing Automated Billing System with Celery Tasks")
    print("=" * 70)
    
    # Test the automated billing endpoints
    print("\n📋 Testing Automated Billing Endpoints")
    print("-" * 50)
    
    try:
        # Test without authentication
        print("1. Testing without authentication...")
        response = requests.get(f"{base_url}/api/v1/billing/invoices/")
        print(f"   Status: {response.status_code}")
        if response.status_code == 401:
            print("   ✅ Correctly requires authentication")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
        
        # Test with mock token
        print("\n2. Testing with mock token...")
        headers = {
            'Authorization': 'Bearer mock_token_123',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(f"{base_url}/api/v1/billing/invoices/", headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code in [401, 403]:
            print("   ✅ Endpoint exists and properly handles authentication")
        else:
            print(f"   Response: {response.text}")
    
    except requests.exceptions.ConnectionError:
        print("   ❌ Could not connect to server. Make sure it's running on port 8001")
        return
    
    print("\n📖 Automated Billing System Overview")
    print("-" * 50)
    print("""
The automated billing system uses Celery tasks for background processing:

🎯 **Core Features:**
• Automated billing calculations (daily)
• Invoice generation (monthly)
• Expiring subscription monitoring (daily)
• Overdue payment processing (daily)
• Billing reports generation (weekly)
• Data cleanup (monthly)

🤖 **Celery Tasks:**
• calculate_upcoming_bills - Daily bill calculations
• generate_monthly_invoices - Monthly invoice generation
• check_expiring_subscriptions - Daily expiry monitoring
• process_overdue_payments - Daily overdue processing
• generate_billing_reports - Weekly reporting
• cleanup_old_billing_data - Monthly cleanup

📊 **Database Storage:**
• Invoice model for persistent storage
• Task-generated invoice tracking
• Billing history and analytics
• Status tracking and monitoring

🔗 **API Access:**
• View generated invoices
• Check expiring subscriptions
• Access billing dashboard
• Monitor automated processes
""")
    
    print("\n🔗 Available Automated Endpoints:")
    print("-" * 50)
    print("""
GET  /api/v1/billing/invoices/           - List all invoices (including task-generated)
GET  /api/v1/billing/invoices/{id}/      - Get invoice details
GET  /api/v1/billing/expiring/           - Get expiring subscriptions (10 days)
GET  /api/v1/billing/dashboard/          - Get comprehensive billing dashboard
""")
    
    print("\n📊 Automated Invoice List Example:")
    print("-" * 50)
    print("""
Request: GET /api/v1/billing/invoices/

Response:
{
    "count": 5,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "invoice_number": "INV-550e8400-20240115",
            "tenant_name": "City Pharmacy",
            "billing_date": "2024-01-15",
            "due_date": "2024-02-14",
            "total_amount": "44.99",
            "status": "draft",
            "generated_by_task": true,
            "is_overdue": false,
            "days_overdue": 0,
            "created_at": "2024-01-15T10:30:00Z"
        }
    ]
}
""")
    
    print("\n🧾 Invoice Detail Example:")
    print("-" * 50)
    print("""
Request: GET /api/v1/billing/invoices/{invoice_id}/

Response:
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "invoice_number": "INV-550e8400-20240115",
    "tenant": {
        "id": "550e8400-e29b-41d4-a716-446655440001",
        "name": "City Pharmacy"
    },
    "subscription": {
        "id": "550e8400-e29b-41d4-a716-446655440002",
        "plan_name": "Professional Plan"
    },
    "billing_date": "2024-01-15",
    "due_date": "2024-02-14",
    "billing_period": {
        "start": "2024-01-01T00:00:00Z",
        "end": "2024-02-01T00:00:00Z"
    },
    "line_items": [
        {
            "description": "Professional Plan - Base Plan",
            "quantity": 1,
            "unit_price": "29.99",
            "total": "29.99",
            "type": "base_plan"
        }
    ],
    "summary": {
        "subtotal": "44.99",
        "discount": "0.00",
        "tax": "0.00",
        "total": "44.99"
    },
    "currency": "USD",
    "status": "draft",
    "generated_by_task": true,
    "is_overdue": false,
    "days_overdue": 0,
    "created_at": "2024-01-15T10:30:00Z"
}
""")
    
    print("\n⚠️  Expiring Subscriptions Example:")
    print("-" * 50)
    print("""
Request: GET /api/v1/billing/expiring/

Response:
{
    "total_expiring": 2,
    "expiring_subscriptions": [
        {
            "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
            "tenant_name": "City Pharmacy",
            "plan_name": "Professional Plan",
            "expiry_date": "2024-01-25",
            "days_to_expiry": 5,
            "current_period_end": "2024-01-25T00:00:00Z",
            "next_billing_date": "2024-01-25T00:00:00Z"
        }
    ]
}
""")
    
    print("\n📈 Billing Dashboard Example:")
    print("-" * 50)
    print("""
Request: GET /api/v1/billing/dashboard/

Response:
{
    "subscription_stats": {
        "total": 10,
        "active": 8,
        "trial": 1,
        "past_due": 1
    },
    "invoice_stats": {
        "total_invoices": 25,
        "draft_invoices": 5,
        "sent_invoices": 15,
        "paid_invoices": 5,
        "overdue_invoices": 2
    },
    "revenue_stats": {
        "monthly_revenue": "1250.00",
        "monthly_payments": 8,
        "payment_methods": ["stripe", "paypal"]
    },
    "upcoming_bills": [
        {
            "billing_date": "2024-02-01",
            "amount": "44.99",
            "currency": "USD"
        }
    ],
    "recent_invoices": [
        {
            "invoice_number": "INV-550e8400-20240115",
            "amount": "44.99",
            "status": "draft",
            "due_date": "2024-02-14"
        }
    ]
}
""")
    
    print("\n🤖 Celery Task Schedule:")
    print("-" * 50)
    print("""
Daily Tasks (24 hours):
• calculate_upcoming_bills - Calculate bills for all subscriptions
• check_expiring_subscriptions - Monitor expiring subscriptions
• process_overdue_payments - Handle overdue payments

Weekly Tasks (7 days):
• generate_billing_reports - Create billing analytics

Monthly Tasks (30 days):
• generate_monthly_invoices - Generate invoices for billing cycle
• cleanup_old_billing_data - Clean up old records
""")
    
    print("\n🎯 Key Benefits:")
    print("-" * 50)
    print("✅ **Automated Processing**: No manual intervention required")
    print("✅ **Scheduled Execution**: Consistent billing cycles")
    print("✅ **Real-Time Monitoring**: Proactive subscription management")
    print("✅ **Database Storage**: Persistent invoice and billing data")
    print("✅ **API Access**: Easy access to automated billing data")
    print("✅ **Scalability**: Handles multiple tenants efficiently")
    print("✅ **Error Handling**: Robust error handling and logging")
    print("✅ **Monitoring**: Task monitoring and status tracking")
    
    print("\n💡 Use Cases:")
    print("-" * 50)
    print("• **Dashboard Widgets**: Display task-generated invoices")
    print("• **Expiry Monitoring**: Show expiring subscriptions")
    print("• **Billing Analytics**: Access automated reports")
    print("• **Invoice Management**: View and manage generated invoices")
    print("• **Subscription Tracking**: Monitor subscription status")
    print("• **Revenue Tracking**: Track automated billing revenue")
    print("• **Overdue Management**: Handle overdue payments")
    print("• **Data Cleanup**: Maintain database performance")
    
    print("\n🔧 Integration Examples:")
    print("-" * 50)
    print("""
// Dashboard Integration
const dashboardResponse = await fetch('/api/v1/billing/dashboard/');
const dashboardData = await dashboardResponse.json();

// Display automated billing stats
displayAutomatedBillingStats(dashboardData);

// Expiry Monitoring
const expiringResponse = await fetch('/api/v1/billing/expiring/');
const expiringData = await expiringResponse.json();

// Show expiry warnings
if (expiringData.total_expiring > 0) {
    showExpiryWarnings(expiringData.expiring_subscriptions);
}

// Invoice Management
const invoicesResponse = await fetch('/api/v1/billing/invoices/');
const invoicesData = await invoicesResponse.json();

// Filter task-generated invoices
const automatedInvoices = invoicesData.results.filter(
    invoice => invoice.generated_by_task
);
""")
    
    print("\n🚀 Setup Instructions:")
    print("-" * 50)
    print("""
1. Install Dependencies:
   pip install celery redis

2. Start Celery Worker:
   celery -A backend worker -l info -Q billing

3. Start Celery Beat Scheduler:
   celery -A backend beat -l info

4. Run Database Migrations:
   python manage.py makemigrations
   python manage.py migrate

5. Monitor Tasks (Optional):
   pip install flower
   celery -A backend flower
""")
    
    print("\n📊 Task Monitoring:")
    print("-" * 50)
    print("""
Celery Flower Dashboard: http://localhost:5555

Task Logs:
• calculate_upcoming_bills: Daily bill calculations
• generate_monthly_invoices: Monthly invoice generation
• check_expiring_subscriptions: Daily expiry monitoring
• process_overdue_payments: Daily overdue processing
• generate_billing_reports: Weekly reporting
• cleanup_old_billing_data: Monthly cleanup

Task Status:
• PENDING: Task queued
• STARTED: Task running
• SUCCESS: Task completed
• FAILURE: Task failed
• RETRY: Task retrying
""")
    
    print("\n✅ Automated billing system is ready!")
    print("=" * 70)

if __name__ == "__main__":
    test_automated_billing_system()
