# Payment Completion Checking System

## Overview

The Payment Completion Checking System addresses the critical issue where payments can be completed but subscription upgrades are not processed. This system provides comprehensive tools to detect, diagnose, and fix these issues.

## Problem Statement

### The Issue

- **Payment completed** but **subscription not upgraded**
- **Session marked completed** but **signal not triggered**
- **Payment verified** but **upgrade logic failed**
- **Manual payments** that bypass the normal flow

### Root Causes

1. **Signal failures**: Django signals not triggered properly
2. **Database transaction issues**: Partial commits or rollbacks
3. **Payment gateway inconsistencies**: Status mismatches
4. **Manual intervention**: Admin actions that bypass normal flow
5. **System downtime**: Processing during maintenance windows

## Solution Architecture

### 1. **Enhanced Payment Verification**

The system verifies payment completion through multiple methods:

```python
def _verify_payment_status(session):
    """Verify if payment is actually completed"""

    # Method 1: Check payment records
    payment = SubscriptionPayment.objects.filter(
        tenant=session.tenant,
        subscription=session.subscription,
        external_reference=session.external_reference
    ).first()

    # Method 2: Check microservice status
    if session.payment_method in ['mpesa', 'wallet']:
        status_result = payment_service.client.get_transaction_status(transaction_id)
        payment_status = status_result.get('data', {}).get('status', 'unknown')

    # Method 3: Check session metadata
    metadata_status = session.metadata.get('payment_status')

    return payment_verified
```

### 2. **Upgrade Status Verification**

The system checks if upgrades were actually processed:

```python
def _check_upgrade_status(session):
    """Check if upgrade was actually processed"""

    # For upgrades: Check plan change
    if session.action_type == 'upgrade' and session.plan:
        plan_changed = subscription.plan == session.plan

    # Check payment record exists
    payment_exists = SubscriptionPayment.objects.filter(...).exists()

    # Check invoice exists
    invoice_exists = Invoice.objects.filter(...).exists()

    return plan_changed and payment_exists and invoice_exists
```

### 3. **Comprehensive Status Checking**

The system categorizes sessions into different states:

- **✅ Completed with upgrade**: Payment verified + upgrade processed
- **⚠️ Completed without upgrade**: Payment verified + upgrade missing
- **⏳ Still pending**: Payment not verified yet
- **❌ Failed**: Payment failed or error occurred

## Management Commands

### 1. `check_completed_payments`

**Purpose**: Check for completed payments that haven't been upgraded and fix them

**Key Features**:

- Detects completed payments without upgrades
- Verifies payment status with microservice
- Checks upgrade processing status
- Automatically fixes issues when requested
- Provides detailed reporting

**Usage Examples**:

```bash
# Check all sessions for issues (dry run)
python manage.py check_completed_payments --dry-run --verbose

# Fix all completed payments without upgrades
python manage.py check_completed_payments --fix

# Check specific session
python manage.py check_completed_payments --session-id cs_9c1f70ce-9a14-48

# Check only M-Pesa payments
python manage.py check_completed_payments --payment-method mpesa --fix
```

### 2. `check_payment_completion` (Enhanced)

**Purpose**: Process pending payments and check for missing upgrades

**Key Features**:

- Processes pending sessions
- Checks completed sessions for missing upgrades
- Integrates with signal system
- Provides comprehensive logging

**Usage Examples**:

```bash
# Process all pending sessions
python manage.py check_payment_completion

# Process specific session
python manage.py check_payment_completion --session-id cs_9c1f70ce-9a14-48

# Force complete with verification
python manage.py check_payment_completion --force --verbose
```

### 3. `list_pending_sessions`

**Purpose**: List and monitor pending checkout sessions

**Key Features**:

- Shows all pending sessions
- Provides statistics and summaries
- Multiple output formats (table, JSON, CSV)
- Filters by various criteria

## Detection Logic

### Payment Verification Methods

1. **Payment Records**: Check if `SubscriptionPayment` record exists and is completed
2. **Microservice Status**: Query payment gateway for transaction status
3. **Session Metadata**: Check payment status stored in session metadata
4. **External References**: Match transaction IDs and references

### Upgrade Verification Methods

1. **Plan Changes**: Verify subscription plan was updated
2. **Payment Records**: Ensure payment record was created
3. **Invoice Generation**: Check if invoice was generated
4. **Billing Updates**: Verify billing periods were updated

## Fixing Process

### Automatic Fixing

When `--fix` flag is used, the system:

1. **Verifies payment status** with microservice
2. **Triggers signal processing** by marking session as completed
3. **Creates missing records** (payments, invoices)
4. **Updates subscription** with correct plan and billing
5. **Logs all actions** for audit trail

### Manual Verification

For critical cases, the system provides:

- **Dry-run mode**: Show what would be fixed without making changes
- **Verbose logging**: Detailed information about each step
- **Session-specific processing**: Target specific problematic sessions
- **Rollback capability**: Transaction-based changes for safety

## Monitoring and Alerting

### Regular Checks

```bash
# Daily audit check
0 2 * * * cd /path/to/project && python manage.py check_completed_payments --dry-run > /var/log/payment_audit.log

# Weekly fix run
0 3 * * 0 cd /path/to/project && python manage.py check_completed_payments --fix > /var/log/payment_fixes.log
```

### Alerting Criteria

- **Completed payments without upgrades**: Immediate attention required
- **Pending sessions older than 24 hours**: Investigation needed
- **Failed payment verifications**: Microservice connectivity issues
- **Signal processing failures**: System configuration problems

## Integration with Signal System

The checking system works seamlessly with the signal-based upgrade system:

1. **Detection**: Identifies sessions where signals didn't trigger
2. **Re-triggering**: Calls `session.mark_as_completed()` to trigger signals
3. **Verification**: Confirms signals processed correctly
4. **Recovery**: Handles cases where signals fail

## Error Handling

### Common Issues and Solutions

1. **Signal Not Triggered**

   - **Cause**: Django signal registration issues
   - **Solution**: Re-trigger by marking session as completed

2. **Payment Record Missing**

   - **Cause**: Database transaction rollback
   - **Solution**: Re-create payment record via signal

3. **Invoice Not Generated**

   - **Cause**: Billing service failure
   - **Solution**: Re-generate invoice via signal

4. **Plan Not Updated**
   - **Cause**: Signal processing error
   - **Solution**: Re-process upgrade via signal

### Recovery Strategies

1. **Automatic Recovery**: Use `--fix` flag for automatic fixing
2. **Manual Recovery**: Use `--dry-run` to identify issues, then fix manually
3. **Selective Recovery**: Target specific sessions or payment methods
4. **Rollback Recovery**: Use database transactions for safe recovery

## Best Practices

### Regular Monitoring

1. **Daily Checks**: Run `check_completed_payments --dry-run` daily
2. **Weekly Fixes**: Run `check_completed_payments --fix` weekly
3. **Alert Monitoring**: Monitor logs for issues
4. **Performance Tracking**: Track processing times and success rates

### Configuration

1. **Signal Registration**: Ensure signals are properly registered in `core/apps.py`
2. **Microservice Connectivity**: Monitor payment gateway connectivity
3. **Database Health**: Regular database maintenance and monitoring
4. **Logging Configuration**: Proper logging setup for debugging

### Security

1. **Access Control**: Limit command access to authorized users
2. **Audit Logging**: Log all fixing actions for audit trail
3. **Transaction Safety**: Use database transactions for all changes
4. **Dry-run First**: Always test with `--dry-run` before fixing

## Troubleshooting

### Common Problems

1. **No sessions found**: Check if sessions exist and filters are correct
2. **Payment verification fails**: Check microservice connectivity and transaction IDs
3. **Signal not triggered**: Verify signal registration and Django app configuration
4. **Database errors**: Check database connectivity and permissions

### Debug Commands

```bash
# Check signal registration
python manage.py shell -c "from core.signals import *; print('Signals loaded')"

# Test microservice connectivity
python manage.py shell -c "from core.microservice_client import create_payment_service; print('Microservice connected')"

# Check database connectivity
python manage.py dbshell -c "SELECT 1;"
```

## Conclusion

The Payment Completion Checking System provides a robust solution for detecting and fixing payment completion issues. It ensures that all completed payments result in proper subscription upgrades, maintaining data integrity and customer satisfaction.

The system is designed to be:

- **Comprehensive**: Detects all types of completion issues
- **Safe**: Uses transactions and dry-run modes
- **Automated**: Can fix issues automatically
- **Monitored**: Provides detailed logging and reporting
- **Integrated**: Works seamlessly with existing signal system
