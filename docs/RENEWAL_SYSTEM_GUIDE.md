# Renewal System Guide

## Overview

The renewal system has been modified to ensure that plan renewals are **only payable when billing invoices are created**. This happens automatically via Celery tasks **10 days before subscription expiry**. This prevents manual renewals at any time and ensures a controlled billing cycle.

## 🔄 **New Renewal Flow**

### **1. Automatic Invoice Generation**

```mermaid
graph TD
    A[Daily Celery Task] --> B[Check Subscriptions Expiring in 10 Days]
    B --> C[Generate Renewal Invoice]
    C --> D[Invoice Status: Draft]
    D --> E[Renewal Now Allowed]
```

### **2. Renewal Process**

```mermaid
graph TD
    A[Frontend Request Renewal] --> B[Check Renewal Status API]
    B --> C{Invoice Exists?}
    C -->|Yes| D[Create Checkout Session]
    C -->|No| E[Return Error: Not Available]
    D --> F[Process Payment]
    F --> G[Mark Invoice as Paid]
    G --> H[Update Subscription]
```

## 📅 **Timeline**

### **Subscription Lifecycle**

- **Day 0**: Subscription starts
- **Day 20**: Celery task generates renewal invoice (10 days before expiry)
- **Day 20-30**: Renewal is allowed (invoice exists)
- **Day 30**: Subscription expires if not renewed

### **Invoice Generation Schedule**

- **Task**: `generate_renewal_invoices`
- **Frequency**: Daily at 00:00 UTC
- **Trigger**: Subscriptions expiring in exactly 10 days
- **Invoice Status**: Draft (pending payment)

## 🔧 **Implementation Details**

### **1. New Celery Task**

**File**: `core/tasks.py`

```python
@shared_task
def generate_renewal_invoices():
    """
    Generate renewal invoices for subscriptions expiring in 10 days
    This is the ONLY time renewals are allowed - when this invoice exists
    """
    # Find subscriptions expiring in exactly 10 days
    expiring_subscriptions = TenantSubscription.objects.filter(
        status='active',
        current_period_end__date=expiry_date
    )

    for subscription in expiring_subscriptions:
        # Create renewal invoice with special identifier
        invoice = Invoice.objects.create(
            invoice_number=f"INV-RENEWAL-{tenant_id}-{date}",
            status='draft',
            notes="Renewal invoice - 10 days before expiry. Payment required to continue service."
        )
```

### **2. Renewal Validation Service**

**File**: `core/services.py`

```python
@staticmethod
def is_renewal_allowed(subscription):
    """
    Check if renewal is allowed for a subscription
    Renewals are ONLY allowed when a renewal invoice exists
    """
    # Check if subscription is active
    if subscription.status != 'active':
        return {'allowed': False, 'reason': 'Subscription not active'}

    # Check if expiring within 10 days
    days_to_expiry = (subscription.current_period_end.date() - timezone.now().date()).days
    if days_to_expiry > 10:
        return {'allowed': False, 'reason': 'Renewal not yet available'}

    # Look for renewal invoice
    renewal_invoice = Invoice.objects.filter(
        tenant=subscription.tenant,
        subscription=subscription,
        status='draft',
        notes__icontains='Renewal invoice - 10 days before expiry'
    ).first()

    if not renewal_invoice:
        return {'allowed': False, 'reason': 'No renewal invoice found'}

    return {'allowed': True, 'invoice': renewal_invoice}
```

### **3. Modified Checkout Session Creation**

**File**: `core/services.py`

```python
@staticmethod
def create_checkout_session(tenant, subscription, action_type, ...):
    if action_type == 'renewal':
        # Check if renewal is allowed
        renewal_check = CheckoutSessionService.is_renewal_allowed(subscription)

        if not renewal_check['allowed']:
            raise ValueError(renewal_check['reason'])

        # Use the renewal invoice amount
        renewal_invoice = renewal_check['invoice']
        amount = renewal_invoice.total_amount

        # Create checkout session with invoice reference
        metadata = {
            'renewal_invoice_id': str(renewal_invoice.id),
            'renewal_invoice_number': renewal_invoice.invoice_number
        }
```

## 📋 **API Endpoints**

### **1. Check Renewal Status**

**Endpoint**: `GET /api/v1/checkout/renewal-status/`

**Purpose**: Check if renewal is currently allowed

**Response (Allowed)**:

```javascript
{
  "renewal_allowed": true,
  "reason": "Renewal allowed - renewal invoice exists",
  "days_to_expiry": 8,
  "subscription_status": "active",
  "current_period_end": "2024-02-01T00:00:00Z",
  "renewal_invoice": {
    "invoice_number": "INV-RENEWAL-550e8400-20240115",
    "amount": "29.99",
    "due_date": "2024-02-14"
  }
}
```

**Response (Not Allowed)**:

```javascript
{
  "renewal_allowed": false,
  "reason": "Renewal not yet available. Subscription expires in 15 days. Renewal invoices are generated 10 days before expiry.",
  "days_to_expiry": 15,
  "subscription_status": "active",
  "current_period_end": "2024-02-01T00:00:00Z",
  "renewal_invoice": null
}
```

### **2. Create Checkout Session (Modified)**

**Endpoint**: `POST /api/v1/checkout/create-session/`

**Renewal Request**:

```javascript
{
  "action_type": "renewal",
  "billing_cycle": "monthly"
}
```

**Success Response**:

```javascript
{
  "checkout_session_id": "cs_1234567890abcdef",
  "amount": "29.99",
  "currency": "USD",
  "action_type": "renewal",
  "plan_name": "Basic Plan",
  "pricing_breakdown": {
    "base_plan_cost": "29.99",
    "total_amount": "29.99"
  },
  "invoice_preview": {
    "invoice_number": "INV-RENEWAL-550e8400-20240115",
    "billing_date": "2024-01-15",
    "due_date": "2024-02-14"
  }
}
```

**Error Response**:

```javascript
{
  "error": "Renewal not yet available. Subscription expires in 15 days. Renewal invoices are generated 10 days before expiry."
}
```

## 🔄 **Payment Processing**

### **1. Webhook Integration**

When payment is completed via webhook:

```python
def _process_subscription_payment_completed(payload, checkout_session):
    if checkout_session.action_type == 'renewal':
        # Mark renewal invoice as paid
        renewal_invoice_id = checkout_session.metadata.get('renewal_invoice_id')
        if renewal_invoice_id:
            renewal_invoice = Invoice.objects.get(id=renewal_invoice_id)
            renewal_invoice.status = 'paid'
            renewal_invoice.paid_at = timezone.now()
            renewal_invoice.save()

        # Update subscription dates
        subscription.current_period_start = subscription.next_billing_date
        subscription.current_period_end = subscription.current_period_start + timedelta(days=30)
        subscription.next_billing_date = subscription.current_period_end
        subscription.save()
```

## 🚨 **Error Scenarios**

### **1. Early Renewal Attempt**

- **Scenario**: User tries to renew 15 days before expiry
- **Error**: "Renewal not yet available. Subscription expires in 15 days. Renewal invoices are generated 10 days before expiry."
- **Solution**: Wait until 10 days before expiry

### **2. No Renewal Invoice**

- **Scenario**: User tries to renew but no invoice exists
- **Error**: "No renewal invoice found. Renewal invoices are automatically generated 10 days before expiry."
- **Solution**: Contact support or wait for automatic generation

### **3. Expired Subscription**

- **Scenario**: User tries to renew after expiry
- **Error**: "Subscription has already expired. Please contact support."
- **Solution**: Contact support for manual intervention

### **4. Inactive Subscription**

- **Scenario**: User tries to renew inactive subscription
- **Error**: "Subscription is not active (status: past_due)"
- **Solution**: Reactivate subscription first

## 📊 **Monitoring and Logging**

### **1. Celery Task Logs**

```python
logger.info(f"Generated renewal invoice {invoice.invoice_number} for {subscription.tenant.name} (expires in 10 days)")
```

### **2. Renewal Attempt Logs**

```python
logger.info(f"Created renewal checkout session {checkout_session_id} with invoice {renewal_invoice.invoice_number}")
```

### **3. Payment Completion Logs**

```python
logger.info(f"Marked renewal invoice {renewal_invoice.invoice_number} as paid")
```

## 🔧 **Configuration**

### **1. Celery Beat Schedule**

**File**: `backend/settings.py`

```python
CELERY_BEAT_SCHEDULE = {
    'generate-renewal-invoices-daily': {
        'task': 'core.tasks.generate_renewal_invoices',
        'schedule': 86400.0,  # 24 hours
    },
}
```

### **2. Invoice Settings**

- **Generation**: 10 days before expiry
- **Payment Terms**: 30 days
- **Status**: Draft (pending payment)
- **Special Identifier**: "Renewal invoice - 10 days before expiry"

## 🎯 **Benefits**

### **1. Controlled Billing Cycle**

- Prevents early renewals
- Ensures consistent billing dates
- Maintains predictable revenue

### **2. Automated Process**

- No manual intervention required
- Consistent invoice generation
- Reduced billing errors

### **3. Clear User Experience**

- Users know exactly when renewal is available
- Clear error messages explain the process
- Transparent billing timeline

### **4. Audit Trail**

- Complete record of renewal attempts
- Invoice tracking from generation to payment
- Clear payment history

## 🔄 **Migration Notes**

### **For Existing Subscriptions**

- Current subscriptions will continue to work normally
- Renewal invoices will be generated automatically when they reach 10 days before expiry
- No manual intervention required

### **For Frontend Applications**

- Update renewal UI to check status before allowing renewal
- Display clear messages about renewal availability
- Handle error responses gracefully

### **For API Consumers**

- Use the new `/checkout/renewal-status/` endpoint
- Handle new error responses from checkout session creation
- Update renewal flow to respect the new validation

This system ensures that renewals are only possible when the system has generated the appropriate billing invoice, providing a controlled and predictable renewal process.
