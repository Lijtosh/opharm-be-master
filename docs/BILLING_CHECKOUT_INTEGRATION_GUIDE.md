# Billing Integration with Checkout System

## Overview

The billing system is deeply integrated with the checkout session system to provide a seamless payment experience. This guide explains how billing calculations, invoice generation, and payment processing work together during checkout flows.

## 🔄 **Complete Integration Flow**

### **1. Checkout Session Creation**

```mermaid
graph TD
    A[Frontend Request] --> B[Create Checkout Session]
    B --> C[BillingService.calculate_plan_pricing]
    C --> D[CheckoutSessionService.create_checkout_session]
    D --> E[Persist Session in Database]
    E --> F[Return Session with Pricing]
```

### **2. Payment Processing**

```mermaid
graph TD
    A[Payment Gateway] --> B[Webhook Notification]
    B --> C[WebhookService.process_payment_webhook]
    C --> D[Find CheckoutSession by payment_intent_id]
    D --> E[Update Session Status]
    E --> F[Process Subscription Update]
    F --> G[BillingService.generate_invoice]
    G --> H[Create Invoice Record]
    H --> I[Create Payment Record]
```

## 📊 **Billing Components**

### **1. BillingService**

**Location**: `core/services.py`

**Key Methods**:

- `calculate_plan_pricing()` - Calculate upgrade/renewal pricing
- `generate_invoice()` - Generate complete invoice with line items
- `create_payment_record()` - Create payment records
- `get_billing_history()` - Retrieve payment history

### **2. Invoice Model**

**Location**: `core/models.py`

**Key Fields**:

- `invoice_number` - Unique invoice identifier
- `tenant` - Associated tenant
- `subscription` - Associated subscription
- `billing_date` - Date of billing
- `due_date` - Payment due date
- `line_items_data` - JSON field with line items
- `status` - Invoice status (draft, paid, overdue)

### **3. SubscriptionPayment Model**

**Location**: `core/models.py`

**Key Fields**:

- `tenant` - Associated tenant
- `subscription` - Associated subscription
- `amount` - Payment amount
- `currency` - Payment currency
- `status` - Payment status
- `payment_method` - Method used
- `external_reference` - External payment reference

## 💰 **Pricing Calculation Integration**

### **1. Upgrade Pricing**

```python
# During checkout session creation
pricing = BillingService.calculate_plan_pricing(
    current_subscription=current_subscription,
    new_plan=new_plan,
    billing_cycle='monthly',
    coupon_code='WELCOME10'
)

# Pricing breakdown includes:
{
    'base_plan_cost': '29.99',
    'extra_users_cost': '5.00',
    'extra_stores_cost': '0.00',
    'subtotal': '34.99',
    'discount_amount': '8.00',
    'total_amount': '26.99',
    'currency': 'USD',
    'usage_breakdown': {
        'current_users': 2,
        'included_users': 5,
        'extra_users': 0
    }
}
```

### **2. Renewal Pricing**

```python
# Calculate renewal amount
base_price = current_subscription.plan.price_per_month
if billing_cycle == 'annual':
    base_price = base_price * 12 * Decimal('0.8')  # 20% discount

# Pricing includes:
{
    'base_plan_cost': str(base_price),
    'extra_users_cost': '0.00',
    'extra_stores_cost': '0.00',
    'subtotal': str(base_price),
    'total_amount': str(base_price)
}
```

## 🧾 **Invoice Generation Process**

### **1. During Checkout Session Creation**

```python
# Generate invoice preview for frontend
invoice_preview = {
    'invoice_number': f"INV-UPGRADE-{tenant_id}-{date}",
    'billing_date': timezone.now().date().isoformat(),
    'due_date': (timezone.now().date() + timedelta(days=30)).isoformat(),
    'line_items': [
        {
            'description': f"{plan.name} - Base Plan",
            'quantity': 1,
            'unit_price': pricing['base_plan_cost'],
            'total': pricing['base_plan_cost'],
            'type': 'base_plan'
        }
    ],
    'summary': {
        'subtotal': pricing['subtotal'],
        'discount': pricing['discount_amount'],
        'tax': '0.00',
        'total': pricing['total_amount']
    }
}
```

### **2. During Payment Confirmation**

```python
# Generate actual invoice
invoice_data = BillingService.generate_invoice(
    tenant_subscription=current_subscription,
    billing_date=timezone.now().date()
)

# Create invoice record
invoice = Invoice.objects.create(
    invoice_number=f"INV-{action_type.upper()}-{tenant_id}-{timestamp}",
    tenant=request.user.tenant,
    subscription=current_subscription,
    billing_date=invoice_data['billing_date'],
    due_date=invoice_data['due_date'],
    subtotal=invoice_data['summary']['subtotal'],
    discount_amount=invoice_data['summary']['discount'],
    tax_amount=invoice_data['summary']['tax'],
    total_amount=invoice_data['summary']['total'],
    status='paid',
    paid_at=timezone.now(),
    line_items_data={'line_items': invoice_data['line_items']}
)
```

## 🔗 **Webhook Integration**

### **1. Payment Completion Webhook**

```python
@staticmethod
def _process_subscription_payment_completed(payload, checkout_session):
    """Process completed payment webhook"""

    # Update checkout session
    checkout_session.mark_as_completed(external_reference)

    # Update subscription based on action type
    if checkout_session.action_type == 'upgrade':
        # Handle upgrade logic
        subscription.plan = checkout_session.plan
        subscription.status = 'active'
        # ... update other fields

    elif checkout_session.action_type == 'renewal':
        # Handle renewal logic
        subscription.status = 'active'
        # ... update billing dates

    # Create payment record
    payment = SubscriptionPayment.objects.create(
        tenant=checkout_session.tenant,
        subscription=subscription,
        amount=checkout_session.amount,
        currency=checkout_session.currency,
        status='completed',
        payment_method='stripe',
        external_reference=external_reference,
        paid_at=timezone.now()
    )

    # Generate and create invoice
    invoice_data = BillingService.generate_invoice(subscription, timezone.now().date())
    invoice = Invoice.objects.create(
        invoice_number=f"INV-{checkout_session.action_type.upper()}-{tenant_id}-{timestamp}",
        tenant=checkout_session.tenant,
        subscription=subscription,
        # ... invoice fields
        status='paid',
        paid_at=timezone.now()
    )
```

## 📋 **API Endpoints with Billing Integration**

### **1. Create Checkout Session**

**Endpoint**: `POST /api/v1/checkout/create-session/`

**Billing Integration**:

- Calls `BillingService.calculate_plan_pricing()`
- Generates invoice preview
- Returns pricing breakdown

**Response with Billing Data**:

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "amount": "26.99",
  "currency": "USD",
  "pricing_breakdown": {
    "base_plan_cost": "29.99",
    "extra_users_cost": "5.00",
    "subtotal": "34.99",
    "discount_amount": "8.00",
    "total_amount": "26.99"
  },
  "invoice_preview": {
    "invoice_number": "INV-UPGRADE-20240115",
    "billing_date": "2024-01-15",
    "due_date": "2024-02-14",
    "line_items": [...],
    "summary": {...}
  }
}
```

### **2. Confirm Payment**

**Endpoint**: `POST /api/v1/checkout/confirm-payment/`

**Billing Integration**:

- Calls `BillingService.generate_invoice()`
- Creates `Invoice` record
- Creates `SubscriptionPayment` record
- Updates subscription billing dates

**Response with Billing Data**:

```javascript
{
  "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
  "action_type": "upgrade",
  "plan_name": "Professional Plan",
  "next_billing_date": "2024-02-15T00:00:00Z",
  "amount_paid": "26.99",
  "currency": "USD",
  "invoice_number": "INV-UPGRADE-550e8400-20240115103000",
  "message": "Subscription upgraded successfully"
}
```

### **3. Get Payment History**

**Endpoint**: `GET /api/v1/subscription-payments/history/`

**Billing Integration**:

- Retrieves `SubscriptionPayment` records
- Includes invoice references
- Provides payment summaries

## 🔄 **Data Flow Examples**

### **1. Upgrade Flow with Billing**

```python
# 1. Create checkout session
checkout_session = CheckoutSessionService.create_checkout_session(
    tenant=tenant,
    subscription=current_subscription,
    action_type='upgrade',
    plan=new_plan,
    billing_cycle='monthly',
    coupon_code='WELCOME10'
)

# 2. Calculate pricing
pricing = BillingService.calculate_plan_pricing(
    current_subscription, new_plan, 'monthly', 'WELCOME10'
)

# 3. Payment confirmation (via webhook or direct)
# - Update subscription
# - Create payment record
# - Generate invoice
invoice_data = BillingService.generate_invoice(subscription, timezone.now().date())
invoice = Invoice.objects.create(...)
payment = SubscriptionPayment.objects.create(...)
```

### **2. Renewal Flow with Billing**

```python
# 1. Create renewal session
checkout_session = CheckoutSessionService.create_checkout_session(
    tenant=tenant,
    subscription=current_subscription,
    action_type='renewal',
    billing_cycle='annual'
)

# 2. Calculate renewal pricing
base_price = current_subscription.plan.price_per_month * 12 * 0.8

# 3. Payment confirmation
# - Update subscription dates
# - Create payment record
# - Generate renewal invoice
```

## 📊 **Billing Analytics Integration**

### **1. Revenue Tracking**

```python
# Track revenue by payment status
revenue_stats = {
    'total_revenue': sum(payments.filter(status='completed').values_list('amount', flat=True)),
    'pending_revenue': sum(payments.filter(status='pending').values_list('amount', flat=True)),
    'monthly_revenue': monthly_payments_sum,
    'annual_revenue': annual_payments_sum
}
```

### **2. Invoice Statistics**

```python
# Track invoice statuses
invoice_stats = {
    'total_invoices': invoices.count(),
    'paid_invoices': invoices.filter(status='paid').count(),
    'overdue_invoices': invoices.filter(status='overdue').count(),
    'total_amount': sum(invoices.values_list('total_amount', flat=True))
}
```

## 🔧 **Configuration and Settings**

### **1. Billing Configuration**

```python
# Settings for billing calculations
BILLING_SETTINGS = {
    'default_currency': 'USD',
    'payment_terms_days': 30,
    'annual_discount_percentage': 20,
    'tax_rate': 0.00,  # 0% tax for now
    'invoice_prefix': 'INV',
    'auto_renewal_enabled': True
}
```

### **2. Payment Method Fees**

```python
# Fee calculation for different payment methods
PAYMENT_FEES = {
    'wallet': {'percentage': 0.0, 'fixed': 0.00},
    'mpesa': {'percentage': 0.5, 'fixed': 25.00},
    'card': {'percentage': 2.9, 'fixed': 0.30}
}
```

## 🚨 **Error Handling**

### **1. Billing Calculation Errors**

```python
try:
    pricing = BillingService.calculate_plan_pricing(...)
except ValueError as e:
    return Response({'error': f'Pricing calculation failed: {str(e)}'})
```

### **2. Invoice Generation Errors**

```python
try:
    invoice_data = BillingService.generate_invoice(...)
    invoice = Invoice.objects.create(...)
except Exception as e:
    logger.error(f"Invoice generation failed: {e}")
    # Handle gracefully
```

## 📈 **Monitoring and Reporting**

### **1. Billing Metrics**

- Total revenue by period
- Payment success rates
- Invoice aging reports
- Subscription renewal rates

### **2. Automated Tasks**

```python
# Celery tasks for billing automation
@shared_task
def generate_monthly_invoices():
    """Generate monthly invoices for all active subscriptions"""
    pass

@shared_task
def process_overdue_payments():
    """Process overdue payments and send reminders"""
    pass

@shared_task
def generate_billing_reports():
    """Generate billing reports for analytics"""
    pass
```

## 🎯 **Key Benefits of Integration**

### **1. Seamless User Experience**

- Real-time pricing calculations
- Instant invoice previews
- Automatic invoice generation
- Payment status tracking

### **2. Data Consistency**

- Single source of truth for billing data
- Consistent invoice numbering
- Unified payment tracking
- Audit trail maintenance

### **3. Scalability**

- Modular billing service
- Configurable pricing rules
- Extensible payment methods
- Automated billing processes

### **4. Compliance**

- Complete audit trail
- Invoice record keeping
- Payment verification
- Tax calculation support

This integration ensures that every checkout session is properly billed, invoiced, and tracked, providing a complete financial record for subscription management.
