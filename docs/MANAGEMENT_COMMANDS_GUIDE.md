# Management Commands Guide

## Overview

This guide describes the Django management commands available for managing checkout sessions and payment processing.

## Available Commands

### 1. `check_payment_completion`

Check payment completion and upgrade users for pending checkout sessions.

#### Usage

```bash
python manage.py check_payment_completion [options]
```

#### Options

- `--session-id SESSION_ID`: Process a specific checkout session
- `--tenant-id TENANT_ID`: Process all pending sessions for a specific tenant
- `--payment-method {mpesa,wallet,stripe,manual}`: Process sessions for a specific payment method
- `--action-type {upgrade,renewal}`: Process sessions for a specific action type
- `--dry-run`: Show what would be processed without making changes
- `--force`: Force completion even if payment status is not verified
- `--verbose`: Show detailed output

#### Examples

**List all pending sessions (dry run):**

```bash
python manage.py check_payment_completion --dry-run --verbose
```

**Process a specific session:**

```bash
python manage.py check_payment_completion --session-id cs_9c1f70ce-9a14-48
```

**Process all M-Pesa payments for a tenant:**

```bash
python manage.py check_payment_completion --tenant-id 5792e4b4-4352-4be7-b629-3dfdc6ad373b --payment-method mpesa
```

**Force complete all expired sessions:**

```bash
python manage.py check_payment_completion --force --expired-only
```

**Process only upgrade actions:**

```bash
python manage.py check_payment_completion --action-type upgrade
```

#### Output Example

```
🔍 Starting payment completion check...
📋 Found 3 pending checkout session(s)

🔍 Processing session: cs_9c1f70ce-9a14-48
   Tenant: City Pharmacy
   Action: upgrade
   Payment Method: mpesa
   Amount: 29.99 USD
   🔍 Checking payment status for transaction: 2
   ✅ Payment verified - Status: completed
✅ Session completed successfully!
   New Plan: Professional Plan
   Status: active
   Next Billing: 2025-08-27 04:18:57+00:00
   Payment Record: 123e4567-e89b-12d3-a456-426614174000 ($29.99)
   Invoice: INV-UPGRADE-5792e4b4-20250826041857

==================================================
✅ Processing completed!
📊 Processed: 1
❌ Failed: 0
📋 Total: 1
```

### 2. `check_completed_payments`

Check for completed payments that haven't been upgraded and fix them.

#### Usage

```bash
python manage.py check_completed_payments [options]
```

#### Options

- `--session-id SESSION_ID`: Check a specific checkout session
- `--tenant-id TENANT_ID`: Check all sessions for a specific tenant
- `--payment-method {mpesa,wallet,stripe,manual}`: Check sessions for a specific payment method
- `--action-type {upgrade,renewal}`: Check sessions for a specific action type
- `--dry-run`: Show what would be fixed without making changes
- `--fix`: Automatically fix completed payments that haven't been upgraded
- `--verbose`: Show detailed output

#### Examples

**Check all sessions for issues (dry run):**

```bash
python manage.py check_completed_payments --dry-run --verbose
```

**Check a specific session:**

```bash
python manage.py check_completed_payments --session-id cs_9c1f70ce-9a14-48
```

**Fix all completed payments without upgrades:**

```bash
python manage.py check_completed_payments --fix
```

**Check only M-Pesa payments:**

```bash
python manage.py check_completed_payments --payment-method mpesa --verbose
```

#### Output Example

```
🔍 Checking for completed payments without upgrades...
📋 Found 5 checkout session(s) to check

============================================================
📊 Check Results Summary:
✅ Completed with upgrade: 3
⚠️  Completed without upgrade: 1
⏳ Still pending: 1
📋 Total checked: 5

============================================================
⚠️  COMPLETED PAYMENTS WITHOUT UPGRADE (1):

🔍 Session: cs_9c1f70ce-9a14-48
   Tenant: City Pharmacy
   Action: upgrade
   Payment Method: mpesa
   Amount: 29.99 USD
   Status: completed
   Created: 2025-08-26 04:18:40
   Payment Verified: ✅
   Upgrade Done: ❌
   Current Plan: Basic Plan
   Target Plan: Professional Plan
   Payment Records: 1
   Invoices: 0

🔧 Fixing session: cs_9c1f70ce-9a14-48
✅ Session fixed successfully!
   New Plan: Professional Plan
   Status: active
   Payment Record: 123e4567-e89b-12d3-a456-426614174000 ($29.99)
   Invoice: INV-UPGRADE-5792e4b4-20250826041857
```

### 3. `list_pending_sessions`

List pending checkout sessions with detailed information.

#### Usage

```bash
python manage.py list_pending_sessions [options]
```

#### Options

- `--tenant-id TENANT_ID`: Filter by specific tenant ID
- `--payment-method {mpesa,wallet,stripe,manual}`: Filter by payment method
- `--action-type {upgrade,renewal}`: Filter by action type
- `--expired-only`: Show only expired sessions
- `--active-only`: Show only active (non-expired) sessions
- `--format {table,json,csv}`: Output format (default: table)

#### Examples

**List all pending sessions:**

```bash
python manage.py list_pending_sessions
```

**List only M-Pesa payments:**

```bash
python manage.py list_pending_sessions --payment-method mpesa
```

**List expired sessions only:**

```bash
python manage.py list_pending_sessions --expired-only
```

**Export as JSON:**

```bash
python manage.py list_pending_sessions --format json
```

**Export as CSV:**

```bash
python manage.py list_pending_sessions --format csv > pending_sessions.csv
```

#### Output Example

```
📋 Listing pending checkout sessions...
📋 Found 3 pending checkout session(s)

+----------------------+------------------+--------+------------------+-------------+------------------+---------------------+---------------------+---------+------------+
| Session ID           | Tenant           | Action | Plan             | Amount      | Payment Method   | Created             | Expires             | Expired | Age (hours) |
+======================+==================+========+==================+=============+==================+=====================+=====================+=========+============+
| cs_9c1f70ce-9a14-48  | City Pharmacy    | upgrade| Professional Plan| 29.99 USD   | mpesa            | 2025-08-26 04:18:40 | 2025-08-26 05:18:40 | No      | 0.5         |
+----------------------+------------------+--------+------------------+-------------+------------------+---------------------+---------------------+---------+------------+
| cs_8d2e81df-9b25-59  | Village Clinic   | renewal| Basic Plan       | 19.99 USD   | wallet           | 2025-08-26 03:15:20 | 2025-08-26 04:15:20 | Yes     | 1.2         |
+----------------------+------------------+--------+------------------+-------------+------------------+---------------------+---------------------+---------+------------+

📊 Summary Statistics:
==============================
🔄 Upgrades: 1
🔄 Renewals: 1
💳 Mpesa: 1
💳 Wallet: 1
⏰ Expired: 1
⏰ Active: 1
💰 Total Amount: 49.98 USD
📅 Oldest: 2025-08-26 03:15:20
📅 Newest: 2025-08-26 04:18:40
```

## Use Cases

### 1. **Manual Payment Processing**

When webhooks fail or payments need manual verification:

```bash
# Check all pending M-Pesa payments
python manage.py check_payment_completion --payment-method mpesa --verbose

# Process a specific session that was confirmed manually
python manage.py check_payment_completion --session-id cs_9c1f70ce-9a14-48
```

### 2. **Batch Processing**

Process multiple sessions at once:

```bash
# Process all pending sessions for a tenant
python manage.py check_payment_completion --tenant-id 5792e4b4-4352-4be7-b629-3dfdc6ad373b

# Process all upgrade actions
python manage.py check_payment_completion --action-type upgrade
```

### 3. **Monitoring and Reporting**

Generate reports on pending sessions:

```bash
# List all pending sessions with statistics
python manage.py list_pending_sessions

# Export pending sessions for analysis
python manage.py list_pending_sessions --format csv > pending_report.csv

# Check expired sessions that need attention
python manage.py list_pending_sessions --expired-only
```

### 4. **Testing and Development**

Use dry-run mode to test without making changes:

```bash
# Test what would happen without making changes
python manage.py check_payment_completion --dry-run --verbose

# Force complete for testing
python manage.py check_payment_completion --force --session-id test_session
```

### 5. **Audit and Recovery**

Check for and fix completed payments that haven't been upgraded:

```bash
# Check for issues without fixing
python manage.py check_completed_payments --dry-run --verbose

# Fix all completed payments without upgrades
python manage.py check_completed_payments --fix

# Check specific payment method
python manage.py check_completed_payments --payment-method mpesa --fix
```

## Integration with Signal System

These commands work seamlessly with the signal-based subscription upgrade system:

1. **`check_payment_completion`** calls `session.mark_as_completed()`
2. This triggers the signal handler in `core/signals.py`
3. The signal automatically:
   - Updates subscription plans
   - Creates payment records
   - Generates invoices
   - Logs all activities

## Error Handling

The commands include comprehensive error handling:

- **Payment verification failures** are logged and skipped
- **Expired sessions** are marked with warnings
- **Database errors** are caught and reported
- **Microservice connection issues** are handled gracefully

## Logging

All commands provide detailed logging:

- ✅ Success messages
- ⚠️ Warning messages
- ❌ Error messages
- 📊 Statistics and summaries

## Scheduling

You can schedule these commands using cron jobs:

```bash
# Check payments every 5 minutes
*/5 * * * * cd /path/to/project && python manage.py check_payment_completion

# Generate daily report
0 9 * * * cd /path/to/project && python manage.py list_pending_sessions --format csv > /var/log/pending_sessions_$(date +\%Y\%m\%d).csv
```

## Security Considerations

- Commands should be run with appropriate permissions
- Sensitive data is logged only in verbose mode
- Force mode should be used carefully
- Consider using environment-specific settings

## Troubleshooting

### Common Issues

1. **No sessions found**: Check if sessions are actually in 'pending' status
2. **Payment verification fails**: Check microservice connectivity and transaction IDs
3. **Permission errors**: Ensure proper database access
4. **Signal not triggered**: Verify signals are properly registered in `core/apps.py`

### Debug Mode

Use verbose mode for detailed debugging:

```bash
python manage.py check_payment_completion --verbose --dry-run
```

This will show:

- Detailed session information
- Microservice responses
- Signal processing details
- Database operations
