# 🚀 Agent-to-Tenant Migration Guide

This guide explains how to migrate all agents from the old system to the new multi-tenant Django system.

## 📋 Overview

The migration process involves:

1. **Data Preparation**: Split existing fixture data by user/agent
2. **OAuth Integration**: Fetch UUIDs from OAuth server for each agent
3. **Tenant Creation**: Create tenants, schemas, and users for each agent
4. **Data Migration**: Load agent-specific business data into tenant schemas

## 🎯 Active Agents

The migration handles these 6 active agents with business data:

| User ID | Name               | Email                 | Business Name      | Medicines | Sales |
| ------- | ------------------ | --------------------- | ------------------ | --------- | ----- |
| 25      | User 25            | user25@example.com    | Pharmacy 25        | 45        | 234   |
| 34      | Sam Zilla          | zillasam201@gmail.com | Sam Zilla Pharmacy | 89        | 567   |
| 38      | Ohospital Pharmacy | info@ohospital.co.ke  | Ohospital Pharmacy | 156       | 892   |
| 41      | User 41            | user41@example.com    | Pharmacy 41        | 67        | 445   |
| 49      | User 49            | user49@example.com    | Pharmacy 49        | 78        | 523   |
| 51      | Vitals Chemist     | fidel.nzuki@gmail.com | Vitals Chemist     | 210       | 1,905 |

## 🔧 Prerequisites

1. **Existing Fixture Files**: Ensure these files exist in `fixtures/`:

   - `medicines_split.json`
   - `formulations_split.json`
   - `inventory_batches.json`
   - `sales_converted.json`
   - `sale_items_converted.json`
   - `suppliers_converted.json`
   - `purchase_orders_converted.json`
   - `purchase_order_items_converted.json`
   - `payments_converted.json`
   - `formulation_unit_prices.json`
   - `unit_conversions.json`
   - `categories.json` (from original data extraction)
   - `units.json` (from original data extraction)

2. **OAuth Server**: Ensure OAuth server is running and accessible

3. **Database**: Ensure Django database is properly configured

## 📦 Step 1: Prepare Agent-Specific Fixtures

First, run the data preparation script to split existing fixtures by agent:

```bash
# Activate virtual environment
source venv/bin/activate

# Run the preparation script
python prepare_agent_fixtures.py
```

This will create individual fixture files for each agent:

- `fixtures/medicines_user_25.json`
- `fixtures/formulations_user_25.json`
- `fixtures/inventory_batches_user_25.json`
- etc.

## 🏗️ Step 2: Run Migration Command

### Dry Run (Recommended First)

Test the migration without making database changes:

```bash
python manage.py migrate_agents_to_tenants \
    --oauth-url="http://localhost:8000/api/v1/user/profile/" \
    --oauth-token="your-oauth-token-here" \
    --dry-run
```

### Migrate All Agents

```bash
python manage.py migrate_agents_to_tenants \
    --oauth-url="http://localhost:8000/api/v1/user/profile/" \
    --oauth-token="your-oauth-token-here"
```

### Migrate Specific Agent

```bash
python manage.py migrate_agents_to_tenants \
    --oauth-url="http://localhost:8000/api/v1/user/profile/" \
    --oauth-token="your-oauth-token-here" \
    --agent-id=51
```

## 🔍 Command Options

| Option          | Description                         | Required | Default                                      |
| --------------- | ----------------------------------- | -------- | -------------------------------------------- |
| `--oauth-url`   | OAuth server URL                    | No       | `http://localhost:8000/api/v1/user/profile/` |
| `--oauth-token` | OAuth authentication token          | Yes      | -                                            |
| `--dry-run`     | Run without making database changes | No       | False                                        |
| `--agent-id`    | Migrate specific agent by ID        | No       | All agents                                   |

## 📊 What Gets Created

For each agent, the migration creates:

### Public Schema

- **Tenant Record**: Links to OAuth UUID
- **Admin User**: With `central_id` linked to OAuth UUID
- **Trial Subscription**: 24-hour free trial

### Tenant Schema (e.g., `vitals_chemist_abc12345`)

- **Store**: Default store for the agent
- **Master Data**:
  - Roles, payment methods, transaction types (from `initial_data.json`)
  - Categories (tenant-specific)
  - Units (tenant-specific)
- **Business Data**:
  - Medicines and formulations (linked to categories)
  - Inventory batches
  - Sales and sale items
  - Suppliers and purchase orders
  - Payments
  - Unit prices and conversions

## 🔄 Migration Process

1. **OAuth UUID Fetching**: Gets UUID from OAuth server using email/username
2. **Tenant Creation**: Creates tenant record in public schema
3. **Schema Creation**: Creates PostgreSQL schema for tenant
4. **Migrations**: Runs Django migrations in tenant schema
5. **Master Data**: Loads `initial_data.json` (roles, payment methods, etc.)
6. **User Creation**: Creates admin user in public schema
7. **Store Creation**: Creates default store in tenant schema
8. **Master Data**: Loads categories and units (tenant-specific)
9. **Business Data**: Loads agent-specific fixtures with tenant field set
10. **Subscription**: Creates trial subscription

## 🛡️ Error Handling

The migration includes comprehensive error handling:

- **OAuth Failures**: Graceful handling of OAuth server issues
- **Schema Cleanup**: Automatic cleanup of failed migrations
- **Data Validation**: Checks for required fixture files
- **Transaction Safety**: Uses database transactions for consistency

## 📈 Expected Results

After successful migration:

### Database Structure

```
public schema:
├── core_tenant (6 records)
├── users_user (6 admin users)
└── core_tenantsubscription (6 trial subscriptions)

tenant schemas (6 schemas):
├── inventory_medicine (~645 total medicines)
├── inventory_medicineformulation (~1,732 total formulations)
├── inventory_inventorybatch (~1,657 total batches)
├── sales_sale (~4,166 total sales)
├── sales_saleitem (~4,166 total sale items)
├── suppliers_supplier (~11 total suppliers)
├── suppliers_purchaseorder (~16 total purchase orders)
└── sales_payment (~1,767 total payments)
```

### Access Information

Each agent gets:

- **Admin User**: Email and username for login
- **Tenant Schema**: Isolated data environment
- **Store**: Default store for operations
- **Trial Access**: 24-hour free trial period

## 🔧 Troubleshooting

### Common Issues

1. **OAuth Server Unavailable**

   ```
   ❌ Failed to fetch OAuth UUID: Connection refused
   ```

   **Solution**: Ensure OAuth server is running and accessible

2. **Missing Fixture Files**

   ```
   ⚠️ File not found: fixtures/medicines_user_25.json
   ```

   **Solution**: Run `prepare_agent_fixtures.py` first

3. **Database Permission Issues**

   ```
   ❌ Permission denied to create schema
   ```

   **Solution**: Ensure database user has schema creation permissions

4. **Migration Conflicts**
   ```
   ❌ Migration conflicts in tenant schema
   ```
   **Solution**: Clean up failed schemas and retry

### Cleanup Commands

If migration fails and you need to clean up:

```bash
# Drop all tenant schemas (DANGEROUS - only in development)
python manage.py dbshell
```

```sql
-- In PostgreSQL shell
DROP SCHEMA IF EXISTS vitals_chemist_* CASCADE;
DROP SCHEMA IF EXISTS sam_zilla_* CASCADE;
-- etc.
```

## 🎉 Success Verification

After migration, verify success by:

1. **Check Tenant Records**:

   ```bash
   python manage.py shell
   ```

   ```python
   from core.models import Tenant
   Tenant.objects.all().count()  # Should be 6
   ```

2. **Check User Records**:

   ```python
   from users.models import User
   User.objects.filter(tenant__isnull=False).count()  # Should be 6
   ```

3. **Check Schema Data**:
   ```python
   # Connect to a tenant schema and check data
   from django.db import connection
   with connection.cursor() as cursor:
       cursor.execute("SET search_path TO vitals_chemist_abc12345")
       cursor.execute("SELECT COUNT(*) FROM inventory_medicine")
       print(cursor.fetchone()[0])  # Should show medicine count
   ```

## 📞 Support

If you encounter issues:

1. Check the migration logs for detailed error messages
2. Verify all prerequisite files exist
3. Ensure OAuth server is accessible
4. Check database permissions and connectivity

The migration command provides detailed logging to help diagnose any issues.
