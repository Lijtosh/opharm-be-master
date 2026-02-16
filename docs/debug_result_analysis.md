# Debug Analysis: Why All Categories Show 0

## The Result You're Seeing

```
Check Results Summary:
✅ Completed with upgrade: 0
⚠️  Completed without upgrade: 0
⏳ Still pending: 0
📋 Total checked: 4
```

This means the command found 4 checkout sessions, but none of them matched the expected criteria for categorization.

## Possible Reasons

### 1. **Sessions with Unexpected Statuses**

The sessions might have statuses other than 'pending' or 'completed':

- **`processing`**: Sessions that are being processed
- **`failed`**: Sessions that failed during processing
- **`expired`**: Sessions that expired before completion
- **`canceled`**: Sessions that were manually canceled

### 2. **Missing Required Data**

Sessions might be missing critical data:

- **No `action_type`**: Sessions without 'upgrade' or 'renewal' action
- **No `plan`**: Upgrade sessions without a target plan
- **No `external_reference`**: Missing payment reference
- **No `payment_intent_id`**: Missing payment intent ID

### 3. **Payment Verification Issues**

Payment verification might be failing:

- **Microservice connectivity**: Can't reach payment gateway
- **Missing transaction IDs**: No transaction ID in metadata
- **Payment records not found**: No matching SubscriptionPayment records
- **Wrong payment status**: Payment status not 'completed'

### 4. **Upgrade Verification Issues**

Upgrade verification might be failing:

- **Plan mismatch**: Current plan doesn't match target plan
- **Missing payment records**: No SubscriptionPayment for the session
- **Missing invoices**: No Invoice records for the session
- **Wrong subscription**: Session linked to wrong subscription

### 5. **Data Inconsistencies**

Database inconsistencies:

- **Orphaned sessions**: Sessions without valid tenant/subscription
- **Corrupted data**: Invalid data in session fields
- **Migration issues**: Data not properly migrated

## How to Debug This

### 1. **Check Session Statuses**

```bash
# Check what statuses your sessions have
python manage.py shell -c "
from core.models import CheckoutSession
statuses = CheckoutSession.objects.values_list('status', flat=True).distinct()
print('Session statuses:', list(statuses))
"
```

### 2. **Check Action Types**

```bash
# Check what action types your sessions have
python manage.py shell -c "
from core.models import CheckoutSession
actions = CheckoutSession.objects.values_list('action_type', flat=True).distinct()
print('Action types:', list(actions))
"
```

### 3. **Check Payment Methods**

```bash
# Check what payment methods your sessions have
python manage.py shell -c "
from core.models import CheckoutSession
methods = CheckoutSession.objects.values_list('payment_method', flat=True).distinct()
print('Payment methods:', list(methods))
"
```

### 4. **Check for Missing Data**

```bash
# Check for sessions with missing critical data
python manage.py shell -c "
from core.models import CheckoutSession

# Sessions without action_type
no_action = CheckoutSession.objects.filter(action_type__isnull=True).count()
print(f'Sessions without action_type: {no_action}')

# Upgrade sessions without plan
upgrade_no_plan = CheckoutSession.objects.filter(action_type='upgrade', plan__isnull=True).count()
print(f'Upgrade sessions without plan: {upgrade_no_plan}')

# Sessions without external reference
no_ref = CheckoutSession.objects.filter(external_reference__isnull=True, payment_intent_id__isnull=True).count()
print(f'Sessions without external reference: {no_ref}')
"
```

### 5. **Check Payment Records**

```bash
# Check if payment records exist
python manage.py shell -c "
from core.models import CheckoutSession, SubscriptionPayment

sessions = CheckoutSession.objects.all()
for session in sessions[:5]:
    payments = SubscriptionPayment.objects.filter(
        tenant=session.tenant,
        subscription=session.subscription
    )
    print(f'Session {session.checkout_session_id}: {payments.count()} payment records')
"
```

## Common Scenarios

### Scenario 1: All Sessions Are "Processing"

```
Status: processing
Action Type: upgrade
Payment Method: mpesa
```

**Issue**: Sessions stuck in processing state
**Solution**: Check why they're not moving to completed

### Scenario 2: Sessions Are "Failed"

```
Status: failed
Action Type: upgrade
Payment Method: mpesa
```

**Issue**: Sessions failed during processing
**Solution**: Check error logs and retry or clean up

### Scenario 3: Missing Action Types

```
Status: completed
Action Type: null
Payment Method: manual
```

**Issue**: Sessions created without action type
**Solution**: Update sessions with correct action type

### Scenario 4: Payment Verification Fails

```
Status: completed
Action Type: upgrade
Payment Method: mpesa
Payment Verified: ❌
```

**Issue**: Can't verify payment with microservice
**Solution**: Check microservice connectivity and transaction IDs

## Quick Diagnostic Commands

### 1. **Basic Session Info**

```bash
python manage.py shell -c "
from core.models import CheckoutSession
sessions = CheckoutSession.objects.all()
for session in sessions:
    print(f'{session.checkout_session_id}: {session.status} | {session.action_type} | {session.payment_method}')
"
```

### 2. **Check for Specific Issues**

```bash
python manage.py shell -c "
from core.models import CheckoutSession

# Find sessions that should be categorized
completed_sessions = CheckoutSession.objects.filter(status='completed')
pending_sessions = CheckoutSession.objects.filter(status='pending')

print(f'Completed sessions: {completed_sessions.count()}')
print(f'Pending sessions: {pending_sessions.count()}')

# Check action types
upgrade_sessions = CheckoutSession.objects.filter(action_type='upgrade')
renewal_sessions = CheckoutSession.objects.filter(action_type='renewal')

print(f'Upgrade sessions: {upgrade_sessions.count()}')
print(f'Renewal sessions: {renewal_sessions.count()}')
"
```

### 3. **Check Payment Records**

```bash
python manage.py shell -c "
from core.models import CheckoutSession, SubscriptionPayment

sessions = CheckoutSession.objects.all()
total_payments = SubscriptionPayment.objects.count()

print(f'Total sessions: {sessions.count()}')
print(f'Total payment records: {total_payments}')

# Check for sessions with payment records
sessions_with_payments = 0
for session in sessions:
    payments = SubscriptionPayment.objects.filter(
        tenant=session.tenant,
        subscription=session.subscription
    )
    if payments.exists():
        sessions_with_payments += 1

print(f'Sessions with payment records: {sessions_with_payments}')
"
```

## Next Steps

1. **Run the diagnostic commands** above to understand your data
2. **Check session statuses** to see what states they're in
3. **Verify payment records** exist for your sessions
4. **Check action types** are properly set
5. **Test microservice connectivity** if using async payments

Once you identify the specific issue, we can:

- **Fix the data** if it's corrupted
- **Update the logic** if it's not handling your use case
- **Add new categories** if needed
- **Improve error handling** for edge cases
