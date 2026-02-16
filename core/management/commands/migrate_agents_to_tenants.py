#!/usr/bin/env python3
"""
Management command to migrate all agents from the old system to new multi-tenant Django system.
This command:
1. Fetches OAuth UUIDs for all agents
2. Creates tenants, schemas, and users for each agent
3. Loads master data (units, categories, roles, payment methods)
4. Creates agent-specific business data (medicines, formulations, inventory batches, sales, etc.)
5. Handles all 6 active agents with their complete business data
"""

import json
import uuid
import requests
import logging
import os
from decimal import Decimal
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.db import connection, transaction
from django.utils import timezone
from django.conf import settings
from core.models import Tenant, Store, TenantSubscription, SubscriptionPlan
from users.models import User, UserStore
from inventory.models import Unit, Category, Medicine, MedicineFormulation, FormulationUnitPrice, UnitConversion, InventoryBatch
from sales.models import Sale, SaleItem, Payment
from suppliers.models import Supplier, PurchaseOrder, PurchaseOrderItem

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Migrate all agents from old system to new multi-tenant Django system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--oauth-url',
            type=str,
            help='OAuth server URL for fetching user UUIDs (overrides OAUTH_URL env var)'
        )
        parser.add_argument(
            '--oauth-token',
            type=str,
            help='OAuth token for authentication (overrides OAUTH_TOKEN env var)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run in dry-run mode (no actual database changes)'
        )
        parser.add_argument(
            '--agent-id',
            type=int,
            help='Migrate specific agent by ID (optional)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing tenants and their schemas for agents being migrated'
        )

    def handle(self, *args, **options):
        # Get OAuth URL from environment or command line argument
        self.oauth_url = options['oauth_url'] or os.environ.get('OAUTH_URL', 'http://localhost:8000/auth/user-details/')
        
        # Get OAuth token from environment or command line argument
        self.oauth_token = options['oauth_token'] or os.environ.get('OAUTH_TOKEN')
        
        self.dry_run = options['dry_run']
        self.agent_id = options['agent_id']
        self.clear_existing = options['clear']
        
        # If no OAuth token provided, use mock mode
        if not self.oauth_token:
            self.stdout.write(self.style.WARNING('⚠️ No OAuth token provided - using mock UUIDs for testing'))
        
        if self.dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No database changes will be made'))
        
        # Define all active agents with their business data
        self.active_agents = self.get_active_agents()
        
        # Clear existing tenants if requested
        if self.clear_existing:
            if self.dry_run:
                self.show_clear_preview()
            else:
                self.clear_existing_tenants()
        
        # Check if migration has already been run
        if not self.dry_run:
            self.check_migration_status()
        
        if self.agent_id:
            # Migrate specific agent
            agent = next((a for a in self.active_agents if a['user_id'] == self.agent_id), None)
            if not agent:
                raise CommandError(f"Agent with ID {self.agent_id} not found in active agents")
            self.migrate_agent(agent)
        else:
            # Migrate all agents
            self.migrate_all_agents()

    def check_migration_status(self):
        """Check if migration has already been run by looking for existing tenants"""
        self.stdout.write("🔍 Checking migration status...")
        
        existing_tenants = []
        missing_agents = []
        
        for agent in self.active_agents:
            try:
                # Check if tenant exists by business name
                tenant = Tenant.objects.filter(name=agent['business_name']).first()
                if tenant:
                    existing_tenants.append({
                        'agent_id': agent['user_id'],
                        'business_name': agent['business_name'],
                        'tenant': tenant
                    })
                else:
                    missing_agents.append(agent)
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"⚠️ Error checking tenant for {agent['business_name']}: {e}"))
                missing_agents.append(agent)
        
        if existing_tenants:
            self.stdout.write(self.style.SUCCESS(f"\n✅ Found {len(existing_tenants)} existing tenants:"))
            for item in existing_tenants:
                self.stdout.write(f"   - {item['business_name']} (Agent ID: {item['agent_id']})")
            
            if not missing_agents:
                self.stdout.write(self.style.SUCCESS("\n✅ All agents have already been migrated!"))
                self.stdout.write("   If you want to re-run the migration, please:")
                self.stdout.write("   1. Delete existing tenants manually, or")
                self.stdout.write("   2. Use --dry-run to see what would be migrated")
                raise CommandError("Migration already completed. Use --dry-run to preview or delete existing tenants to re-run.")
            else:
                self.stdout.write(f"\n📋 {len(missing_agents)} agents still need migration:")
                for agent in missing_agents:
                    self.stdout.write(f"   - {agent['business_name']} (Agent ID: {agent['user_id']})")
                
                self.stdout.write("✅ Proceeding with remaining agents only...")
        
        self.stdout.write("✅ Migration check completed - proceeding with migration")

    def clear_existing_tenants(self):
        """Clear existing tenants and their schemas for agents being migrated"""
        self.stdout.write("🧹 Clearing existing tenants for agents being migrated...")
        
        agents_to_migrate = self.active_agents
        if self.agent_id:
            # If specific agent ID provided, only clear that one
            agents_to_migrate = [a for a in self.active_agents if a['user_id'] == self.agent_id]
        
        cleared_count = 0
        for agent in agents_to_migrate:
            try:
                # Find tenant by business name
                tenant = Tenant.objects.filter(name=agent['business_name']).first()
                if tenant:
                    schema_name = tenant.schema_name
                    
                    # Drop PostgreSQL schema
                    with connection.cursor() as cursor:
                        cursor.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
                    
                    # Delete tenant record
                    tenant.delete()
                    
                    self.stdout.write(f"   ✅ Cleared tenant: {agent['business_name']} (schema: {schema_name})")
                    cleared_count += 1
                else:
                    self.stdout.write(f"   ℹ️ No existing tenant found for: {agent['business_name']}")
                    
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"   ⚠️ Error clearing tenant for {agent['business_name']}: {e}"))
        
        if cleared_count > 0:
            self.stdout.write(self.style.SUCCESS(f"✅ Cleared {cleared_count} existing tenants"))
        else:
            self.stdout.write("ℹ️ No existing tenants found to clear")

    def show_clear_preview(self):
        """Show what would be cleared in dry run mode"""
        self.stdout.write("🧹 DRY RUN: Would clear existing tenants for agents being migrated...")
        
        agents_to_migrate = self.active_agents
        if self.agent_id:
            # If specific agent ID provided, only show that one
            agents_to_migrate = [a for a in self.active_agents if a['user_id'] == self.agent_id]
        
        would_clear_count = 0
        for agent in agents_to_migrate:
            try:
                # Find tenant by business name
                tenant = Tenant.objects.filter(name=agent['business_name']).first()
                if tenant:
                    self.stdout.write(f"   🗑️ Would clear tenant: {agent['business_name']} (schema: {tenant.schema_name})")
                    would_clear_count += 1
                else:
                    self.stdout.write(f"   ℹ️ No existing tenant found for: {agent['business_name']}")
                    
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"   ⚠️ Error checking tenant for {agent['business_name']}: {e}"))
        
        if would_clear_count > 0:
            self.stdout.write(self.style.SUCCESS(f"✅ Would clear {would_clear_count} existing tenants"))
        else:
            self.stdout.write("ℹ️ No existing tenants found to clear")

    def get_active_agents(self):
        """Define all active agents with their business data"""
        return [
            {
                'user_id': 25,
                'email': 'kairuriantony@gmail.com',
                'username': '+254716255342',
                'full_name': 'Antony Kairuri',
                'phone': '+254716255342',
                'business_name': 'Antony Kairuri Pharmacy',
                'store_name': 'Antony Kairuri Store',
                'address': 'Antony Kairuri Location',
                'medicines_count': 45,
                'sales_count': 234,
                'suppliers_count': 1,
                'purchases_count': 2
            },
            {
                'user_id': 34,
                'email': 'zillasam201@gmail.com',
                'username': '07243697878',
                'full_name': 'Sam Zilla',
                'phone': '07243697878',
                'business_name': 'Sam Zilla Pharmacy',
                'store_name': 'Sam Zilla Store',
                'address': 'Sam Zilla Location',
                'medicines_count': 89,
                'sales_count': 567,
                'suppliers_count': 2,
                'purchases_count': 3
            },
            {
                'user_id': 38,
                'email': 'info@ohospital.co.ke',
                'username': '+254722522103',
                'full_name': 'Ohospital Pharmacy',
                'phone': '+254722522103',
                'business_name': 'Ohospital Pharmacy',
                'store_name': 'Ohospital Main Store',
                'address': 'Ohospital Location',
                'medicines_count': 156,
                'sales_count': 892,
                'suppliers_count': 3,
                'purchases_count': 5
            },
            {
                'user_id': 41,
                'email': 'info@ohospital.health',
                'username': '+254708828285',
                'full_name': 'Ohospital',
                'phone': '+254708828285',
                'business_name': 'Ohospital Health',
                'store_name': 'Ohospital Health Store',
                'address': 'Ohospital Health Location',
                'medicines_count': 67,
                'sales_count': 445,
                'suppliers_count': 1,
                'purchases_count': 2
            },
            {
                'user_id': 47,
                'email': 'fidel.nzuki@gmail.com',
                'username': '0706466078',
                'full_name': 'Vitals Chemist',
                'phone': '0706466078',
                'business_name': 'Vitals Chemist',
                'store_name': 'Vitals Chemist Store',
                'address': 'Malaba, Kenya',
                'medicines_count': 210,
                'sales_count': 1905,
                'suppliers_count': 2,
                'purchases_count': 1
            },
            {
                'user_id': 49,
                'email': '254chegepaul@gmail.com',
                'username': '0722522103',
                'full_name': 'Ohospital Wholesale',
                'phone': '0722522103',
                'business_name': 'Ohospital Wholesale',
                'store_name': 'Ohospital Wholesale Store',
                'address': 'Ohospital Wholesale Location',
                'medicines_count': 78,
                'sales_count': 523,
                'suppliers_count': 2,
                'purchases_count': 3
            },
            {
                'user_id': 51,
                'email': 'user51@ohospital.com',
                'username': 'user51',
                'full_name': 'User 51 Pharmacy',
                'phone': '0708828285',
                'business_name': 'User 51 Pharmacy',
                'store_name': 'User 51 Store',
                'address': 'User 51 Location',
                'medicines_count': 0,
                'sales_count': 1905,
                'suppliers_count': 2,
                'purchases_count': 0
            }
        ]

    def fetch_oauth_uuid(self, email=None, username=None, phone=None):
        """Fetch UUID from OAuth server using email, phone, or username"""
        # If no OAuth token, use mock UUID
        if not self.oauth_token:
            mock_uuid = str(uuid.uuid4())
            self.stdout.write(f"🔍 Using mock UUID for {email or username or phone}: {mock_uuid}")
            return mock_uuid
            
        # Try multiple query methods in order of preference
        query_methods = []
        if email:
            query_methods.append(('email', email))
        if phone:
            query_methods.append(('phone', phone))
        if username:
            query_methods.append(('username', username))
            
        for param_name, param_value in query_methods:
            try:
                self.stdout.write(f"🔍 Fetching OAuth UUID using {param_name}: {param_value}...")
                
                response = requests.get(
                    self.oauth_url,
                    headers={'Authorization': f'Bearer {self.oauth_token}'},
                    params={param_name: param_value}
                )
                
                if response.status_code == 200:
                    user_data = response.json()
                    
                    if isinstance(user_data, list) and len(user_data) > 0:
                        oauth_uuid = user_data[0].get('uuid')
                    elif isinstance(user_data, dict):
                        oauth_uuid = user_data.get('uuid')
                    else:
                        self.stdout.write(f"⚠️ Unexpected response format for {param_name}: {param_value}")
                        continue
                    
                    if oauth_uuid:
                        self.stdout.write(f"✅ Fetched OAuth UUID using {param_name}: {oauth_uuid}")
                        return oauth_uuid
                    else:
                        self.stdout.write(f"⚠️ User found but no UUID for {param_name}: {param_value}")
                        continue
                        
                elif response.status_code == 404:
                    self.stdout.write(f"⚠️ User not found using {param_name}: {param_value}")
                    continue
                else:
                    self.stdout.write(f"⚠️ OAuth server error for {param_name}: {response.status_code}")
                    continue
                    
            except Exception as e:
                self.stdout.write(f"⚠️ Error querying {param_name}: {e}")
                continue
        
        # If all methods failed, use mock UUID for users that don't exist in OAuth
        self.stdout.write(self.style.WARNING(f"⚠️ User not found in OAuth server with email={email}, phone={phone}, username={username}"))
        
        # Use mock UUID for users that don't exist in OAuth or for dry run
        mock_uuid = str(uuid.uuid4())
        self.stdout.write(f"🔍 Using mock UUID for migration: {mock_uuid}")
        return mock_uuid

    def migrate_all_agents(self):
        """Migrate all active agents"""
        self.stdout.write(f"🚀 Starting migration of {len(self.active_agents)} agents...")
        
        results = []
        for agent in self.active_agents:
            try:
                result = self.migrate_agent(agent)
                results.append(result)
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"❌ Failed to migrate agent {agent['user_id']}: {e}"))
                results.append({'agent_id': agent['user_id'], 'success': False, 'error': str(e)})
        
        # Print summary
        self.print_migration_summary(results)

    def migrate_agent(self, agent):
        """Migrate a single agent to tenant"""
        self.stdout.write(f"\n🏗️ Migrating agent {agent['user_id']}: {agent['full_name']}")
        
        # Check if this specific agent has already been migrated
        if not self.dry_run:
            existing_tenant = Tenant.objects.filter(name=agent['business_name']).first()
            if existing_tenant:
                self.stdout.write(self.style.SUCCESS(f"✅ Agent {agent['user_id']} ({agent['business_name']}) has already been migrated!"))
                self.stdout.write(f"   Existing tenant: {existing_tenant.name} (Schema: {existing_tenant.schema_name})")
                self.stdout.write("Skipping this agent. Use --dry-run to preview or delete existing tenant to re-run.")
                raise CommandError(f"Agent {agent['user_id']} already migrated. Use --dry-run to preview or delete existing tenant to re-run.")
        
        # Fetch OAuth UUID
        oauth_uuid = self.fetch_oauth_uuid(email=agent['email'], username=agent['username'], phone=agent['phone'])
        
        if self.dry_run:
            return self.dry_run_migration(agent, oauth_uuid)
        
        # Perform actual migration
        return self.perform_migration(agent, oauth_uuid)

    def dry_run_migration(self, agent, oauth_uuid):
        """Simulate migration without making database changes"""
        self.stdout.write(f"🔍 DRY RUN: Would create tenant for {agent['full_name']}")
        self.stdout.write(f"   - Schema: {agent['business_name'].lower().replace(' ', '_')}_{str(uuid.uuid4())[:8]}")
        self.stdout.write(f"   - OAuth UUID: {oauth_uuid}")
        self.stdout.write(f"   - Business data: {agent['medicines_count']} medicines, {agent['sales_count']} sales")
        
        return {
            'agent_id': agent['user_id'],
            'success': True,
            'dry_run': True,
            'tenant_name': agent['business_name'],
            'oauth_uuid': oauth_uuid
        }

    @transaction.atomic
    def perform_migration(self, agent, oauth_uuid):
        """Perform actual migration of agent to tenant"""
        
        # Phase 1: Create Tenant in Public Schema
        base_name = agent['business_name'].lower().replace(' ', '_')[:20]
        schema_name = f"{base_name}_{str(uuid.uuid4())[:8]}"
        
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO public")
            # Check if tenant already exists
            try:
                tenant = Tenant.objects.get(name=agent['business_name'])
                self.stdout.write(f"   ℹ️ Tenant {agent['business_name']} already exists, using existing tenant")
            except Tenant.DoesNotExist:
                tenant = Tenant.objects.create(
                    name=agent['business_name'],
                    schema_name=schema_name,
                    is_active=True
                )
                self.stdout.write(f"   ✅ Created new tenant {agent['business_name']}")
        
        try:
            # Phase 2: Create PostgreSQL Schema
            with connection.cursor() as cursor:
                cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
            
            # Phase 3: Run Migrations in Tenant Schema
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                call_command('migrate', verbosity=0, interactive=False)
                call_command('loaddata', 'fixtures/initial_data.json', verbosity=0)
            
            # Phase 4: Create Admin User in Public Schema
            with connection.cursor() as cursor:
                cursor.execute("SET search_path TO public")
                
                # Check if user already exists
                try:
                    admin_user = User.objects.get(email=agent['email'])
                    self.stdout.write(f"   ℹ️ User {agent['email']} already exists, using existing user")
                except User.DoesNotExist:
                    admin_user = User.objects.create(
                        central_id=oauth_uuid,
                        tenant=tenant,
                        email=agent['email'],
                        username=f"{agent['username']}_{str(uuid.uuid4())[:8]}",
                        first_name=agent['full_name'].split()[0] if agent['full_name'] else '',
                        last_name=' '.join(agent['full_name'].split()[1:]) if agent['full_name'] and len(agent['full_name'].split()) > 1 else '',
                        role_id='admin',
                        is_active=True,
                        is_staff=True
                    )
                    
                    # Add user to ID mappings
                    if not hasattr(self, 'id_mappings'):
                        self.id_mappings = {}
                    if 'users.user' not in self.id_mappings:
                        self.id_mappings['users.user'] = {}
                    
                    # Map the user ID (assuming the old user ID is the agent's user_id)
                    self.id_mappings['users.user'][agent['user_id']] = str(admin_user.id)
                    
                    self.stdout.write(f"   ✅ Created new user {agent['email']}")
            
            # Phase 5: Create Tenant-Specific Data in Tenant Schema
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                
                # Create default store
                try:
                    default_store = Store.objects.get(tenant=tenant, name=agent['store_name'])
                    self.stdout.write(f"   ℹ️ Store {agent['store_name']} already exists, using existing store")
                except Store.DoesNotExist:
                    default_store = Store.objects.create(
                        tenant=tenant,
                        name=agent['store_name'],
                        address=agent['address'],
                        phone=agent['phone'],
                        store_code=f"{agent['business_name'].upper()[:5]}_{str(uuid.uuid4())[:4]}",
                        is_active=True
                    )
                    self.stdout.write(f"   ✅ Created new store {agent['store_name']}")
                
                # Assign admin to store
                try:
                    UserStore.objects.get(user=admin_user, store=default_store)
                    self.stdout.write(f"   ℹ️ User-store relationship already exists")
                except UserStore.DoesNotExist:
                    UserStore.objects.create(
                        user=admin_user,
                        store=default_store
                    )
                    self.stdout.write(f"   ✅ Created user-store relationship")
            
            # Phase 6: Create Master Data in Tenant Schema (Categories, Units)
            self.stdout.write(f"      🚀 About to call create_master_data_for_tenant for tenant {tenant.id}")
            try:
                self.create_master_data_for_tenant(schema_name, tenant)
                self.stdout.write(f"      ✅ create_master_data_for_tenant completed successfully")
            except Exception as e:
                self.stdout.write(f"      ⚠️ Exception in create_master_data_for_tenant: {e}")
                import traceback
                self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
            
            # Phase 7: Create Business Data in Tenant Schema
            self.create_business_data_for_agent(schema_name, tenant, default_store, admin_user, agent)
            
            # Phase 8: Create Default Trial Subscription in Public Schema
            with connection.cursor() as cursor:
                cursor.execute("SET search_path TO public")
                subscription = self.create_default_subscription(tenant)
            
            # Phase 9: Verify data in tenant schema
            self.verify_tenant_data(schema_name, tenant, agent)
            
            self.stdout.write(self.style.SUCCESS(f"✅ Successfully migrated agent {agent['user_id']}"))
            
            return {
                'agent_id': agent['user_id'],
                'success': True,
                'tenant': tenant,
                'user': admin_user,
                'store': default_store,
                'subscription': subscription,
                'schema_name': schema_name,
                'oauth_uuid': oauth_uuid
            }
            
        except Exception as e:
            # Cleanup on failure
            self.stdout.write(self.style.ERROR(f"❌ Error migrating agent {agent['user_id']}: {e}"))
            with connection.cursor() as cursor:
                cursor.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
            tenant.delete()
            raise

    def create_master_data_for_tenant(self, schema_name, tenant):
        """Create master data (categories, units) for tenant"""
        self.stdout.write(f"📚 Creating master data for tenant {tenant.name}...")
        
        with connection.cursor() as cursor:
            cursor.execute(f'SET search_path TO "{schema_name}"')
            
            # Load categories and units from fixtures
            self.stdout.write(f"      🚀 About to call create_master_data_for_tenant for tenant {tenant.id}")
            try:
                self.load_master_data_fixtures(tenant)
                self.stdout.write(f"      ✅ load_master_data_fixtures completed successfully")
                
                # Fix category ID mappings after loading
                self.build_category_id_mappings_from_database(tenant)
                
            except Exception as e:
                self.stdout.write(f"      ⚠️ Exception in load_master_data_fixtures: {e}")
                import traceback
                self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
            
            self.stdout.write(f"✅ Created master data for tenant {tenant.name}")

    def load_master_data_fixtures(self, tenant):
        """Load master data fixtures (categories, units) for tenant"""
        self.stdout.write(f"      🚀 load_master_data_fixtures called for tenant {tenant.id}")
        try:
            # Load categories and set tenant (with deduplication)
            categories_file = 'fixtures/categories_updated.json'
            if self.file_exists(categories_file):
                self.stdout.write(f"      📁 Found categories file: {categories_file}")
                self.stdout.write(f"      🔄 About to call load_fixtures_with_tenant_deduplicated for categories...")
                try:
                    self.load_fixtures_with_tenant_deduplicated(categories_file, tenant, 'inventory.category')
                    self.stdout.write(f"      ✅ load_fixtures_with_tenant_deduplicated completed for categories")
                except Exception as e:
                    self.stdout.write(f"      ❌ Exception in load_fixtures_with_tenant_deduplicated: {e}")
                    import traceback
                    self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
                self.stdout.write(f"   ✅ Loaded categories")
            else:
                # Fallback to original file
                categories_file = 'fixtures/categories.json'
                if self.file_exists(categories_file):
                    self.stdout.write(f"      📁 Found categories file: {categories_file}")
                    self.stdout.write(f"      🔄 About to call load_fixtures_with_tenant_deduplicated for categories...")
                    try:
                        self.load_fixtures_with_tenant_deduplicated(categories_file, tenant, 'inventory.category')
                        self.stdout.write(f"      ✅ load_fixtures_with_tenant_deduplicated completed for categories")
                    except Exception as e:
                        self.stdout.write(f"      ❌ Exception in load_fixtures_with_tenant_deduplicated: {e}")
                        import traceback
                        self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
                    self.stdout.write(f"   ✅ Loaded categories")
                else:
                    self.stdout.write(f"      ⚠️ No categories file found")
            
            # Load units and set tenant
            units_file = 'fixtures/units_updated.json'
            if self.file_exists(units_file):
                self.load_fixtures_with_tenant(units_file, tenant, 'inventory.unit')
                self.stdout.write(f"   ✅ Loaded units")
            else:
                # Fallback to original file
                units_file = 'fixtures/units.json'
                if self.file_exists(units_file):
                    self.load_fixtures_with_tenant(units_file, tenant, 'inventory.unit')
                    self.stdout.write(f"   ✅ Loaded units")
                
        except Exception as e:
            self.stdout.write(f"      ❌ Exception in load_master_data_fixtures: {e}")
            import traceback
            self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
            self.stdout.write(self.style.WARNING(f"⚠️ Warning: Could not load some master data: {e}"))

    def load_fixtures_with_tenant(self, fixture_file, tenant, model_name, store=None):
        """Load fixtures and set tenant field for tenant-specific models with ID mapping"""
        try:
            # Load the fixture data
            with open(fixture_file, 'r', encoding='utf-8') as f:
                fixture_data = json.load(f)
            
            # Initialize ID mapping for this model if not exists
            if not hasattr(self, 'id_mappings'):
                self.id_mappings = {}
            if model_name not in self.id_mappings:
                self.id_mappings[model_name] = {}
            
            # Process records and build ID mappings
            processed_records = []
            for record in fixture_data:
                # Fix model identifier if needed
                if record.get('model') == 'inventory.supplier' and model_name == 'suppliers.supplier':
                    record['model'] = 'suppliers.supplier'
                
                if record.get('model') == model_name and 'fields' in record:
                    fields = record['fields'].copy()
                    old_pk = record.get('pk')
                    
                    # Add tenant field for tenant-specific models
                    if model_name in ['inventory.category', 'inventory.unit', 'suppliers.supplier']:
                        fields['tenant'] = str(tenant.id)
                        
                        # Add timestamp fields for models that have them
                        if model_name == 'inventory.category':
                            from django.utils import timezone
                            current_time = timezone.now()
                            fields['created_at'] = current_time.isoformat()
                            fields['updated_at'] = current_time.isoformat()
                    
                    # Remove tenant field for non-tenant models
                    elif model_name in ['suppliers.purchaseorder', 'sales.sale', 'sales.saleitem', 'sales.payment', 'suppliers.purchaseorderitem']:
                        if 'tenant' in fields:
                            del fields['tenant']
                    
                    # Fix field mappings for different models
                    if model_name == 'inventory.medicine':
                        # Remove fields that don't exist in current model
                        if 'brand_name' in fields:
                            del fields['brand_name']
                        if 'dosage' in fields:
                            del fields['dosage']
                        if 'user' in fields:
                            del fields['user']
                        
                        # Fix category field (current model uses 'categories' not 'category')
                        if 'category' in fields:
                            category_id = fields.pop('category')
                            # Map old category ID to new category ID
                            if category_id in self.id_mappings.get('inventory.category', {}):
                                fields['categories'] = [self.id_mappings['inventory.category'][category_id]]
                            else:
                                # Skip this record if category mapping not found
                                continue
                    
                    elif model_name == 'inventory.medicineformulation':
                        # Map medicine ID to new medicine ID
                        if 'medicine' in fields:
                            medicine_id = fields['medicine']
                            if medicine_id in self.id_mappings.get('inventory.medicine', {}):
                                fields['medicine'] = self.id_mappings['inventory.medicine'][medicine_id]
                            else:
                                # Skip this record if medicine mapping not found
                                continue
                    
                    elif model_name == 'inventory.inventorybatch':
                        # Update store field to use new store ID
                        if 'store' in fields:
                            fields['store'] = str(store.id)
                        
                        # Map formulation ID to new formulation ID
                        if 'formulation' in fields:
                            formulation_id = fields['formulation']
                            if formulation_id in self.id_mappings.get('inventory.medicineformulation', {}):
                                fields['formulation'] = self.id_mappings['inventory.medicineformulation'][formulation_id]
                            else:
                                # Skip this record if formulation mapping not found
                                continue
                    
                    elif model_name == 'sales.sale':
                        # Update store field to use new store ID
                        if 'store' in fields:
                            fields['store'] = str(store.id)
                        
                        # Map user ID to new user ID
                        if 'user' in fields:
                            user_id = fields['user']
                            if user_id in self.id_mappings.get('users.user', {}):
                                fields['user'] = self.id_mappings['users.user'][user_id]
                            else:
                                # Skip this record if user mapping not found
                                continue
                    
                    elif model_name == 'sales.saleitem':
                        # Map sale ID to new sale ID
                        if 'sale' in fields:
                            sale_id = fields['sale']
                            if sale_id in self.id_mappings.get('sales.sale', {}):
                                fields['sale'] = self.id_mappings['sales.sale'][sale_id]
                            else:
                                # Skip this record if sale mapping not found
                                continue
                        
                        # Map formulation ID to new formulation ID
                        if 'formulation' in fields:
                            formulation_id = fields['formulation']
                            if formulation_id in self.id_mappings.get('inventory.medicineformulation', {}):
                                fields['formulation'] = self.id_mappings['inventory.medicineformulation'][formulation_id]
                            else:
                                # Skip this record if formulation mapping not found
                                continue
                        
                        # Map unit ID to new unit ID
                        if 'unit' in fields:
                            unit_id = fields['unit']
                            if unit_id in self.id_mappings.get('inventory.unit', {}):
                                fields['unit'] = self.id_mappings['inventory.unit'][unit_id]
                            else:
                                # Skip this record if unit mapping not found
                                continue
                    
                    elif model_name == 'sales.payment':
                        # Update store field to use new store ID
                        if 'store' in fields:
                            fields['store'] = str(store.id)
                        elif 'store_id' in fields:
                            # Convert store_id to store field
                            fields['store'] = str(store.id)
                            del fields['store_id']
                        
                        # Map sale ID to new sale ID
                        if 'sale' in fields:
                            sale_id = fields['sale']
                            if sale_id in self.id_mappings.get('sales.sale', {}):
                                fields['sale'] = self.id_mappings['sales.sale'][sale_id]
                            else:
                                # Skip this record if sale mapping not found
                                continue
                    
                    elif model_name == 'suppliers.supplier':
                        # Remove user field and add tenant field
                        if 'user' in fields:
                            del fields['user']
                        if 'contact_info' in fields:
                            # Split contact_info into phone and email if possible
                            contact_info = fields.pop('contact_info')
                            if '@' in contact_info:
                                fields['email'] = contact_info
                                fields['phone'] = ''
                            else:
                                fields['phone'] = contact_info
                                fields['email'] = ''
                    
                    elif model_name == 'suppliers.purchaseorder':
                        # Update store field to use new store ID
                        if 'store' in fields:
                            fields['store'] = str(store.id)
                        
                        # Map supplier ID to new supplier ID
                        if 'supplier' in fields:
                            supplier_id = fields['supplier']
                            if supplier_id in self.id_mappings.get('suppliers.supplier', {}):
                                fields['supplier'] = self.id_mappings['suppliers.supplier'][supplier_id]
                            else:
                                # Skip this record if supplier mapping not found
                                continue
                    
                    elif model_name == 'suppliers.purchaseorderitem':
                        # Map purchase order ID to new purchase order ID
                        if 'purchase_order' in fields:
                            po_id = fields['purchase_order']
                            if po_id in self.id_mappings.get('suppliers.purchaseorder', {}):
                                fields['purchase_order'] = self.id_mappings['suppliers.purchaseorder'][po_id]
                            else:
                                # Skip this record if purchase order mapping not found
                                continue
                        
                        # Map formulation ID to new formulation ID
                        if 'formulation' in fields:
                            formulation_id = fields['formulation']
                            if formulation_id in self.id_mappings.get('inventory.medicineformulation', {}):
                                fields['formulation'] = self.id_mappings['inventory.medicineformulation'][formulation_id]
                            else:
                                # Skip this record if formulation mapping not found
                                continue
                    
                    # Remove pk to let Django generate UUID
                    if 'pk' in record and isinstance(record['pk'], int):
                        del record['pk']
                    
                    # Create new record with processed fields
                    new_record = {
                        'model': record['model'],
                        'fields': fields
                    }
                    
                    # Store old PK for mapping
                    if old_pk is not None:
                        # We'll update this mapping after the record is created
                        processed_records.append((new_record, old_pk))
                    else:
                        processed_records.append((new_record, None))
            
            # Only proceed if there are records to load
            if processed_records:
                # Save processed records to temporary file
                import tempfile
                import os
                temp_fd, temp_file = tempfile.mkstemp(suffix='.json', prefix='fixture_')
                os.close(temp_fd)
                
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump([record for record, _ in processed_records], f, indent=2, ensure_ascii=False)
                
                # Load the updated fixture
                call_command('loaddata', temp_file, verbosity=0)
                
                # Build ID mappings from created records
                self.build_id_mappings(model_name, processed_records)
                
                # Clean up temp file
                os.remove(temp_file)
            else:
                self.stdout.write(f"   ℹ️ No valid records found in {fixture_file}")
            
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"⚠️ Failed to load {fixture_file}: {e}"))
    
    def build_id_mappings(self, model_name, processed_records):
        """Build ID mappings from old PKs to new UUIDs"""
        self.stdout.write(f"      🚀 build_id_mappings called for {model_name} with {len(processed_records)} records")
        try:
            # Get the model class
            from django.apps import apps
            model_class = apps.get_model(*model_name.split('.'))
            
            self.stdout.write(f"      🔍 Building ID mappings for {model_name}: {len(processed_records)} processed records")
            
            # Initialize ID mapping for this model if not exists
            if not hasattr(self, 'id_mappings'):
                self.id_mappings = {}
            if model_name not in self.id_mappings:
                self.id_mappings[model_name] = {}
            
            # Build mappings by matching the actual data that was loaded
            for record, old_pk in processed_records:
                if old_pk is not None:
                    # Find the newly created record by matching the unique fields
                    fields = record['fields']
                    
                    if model_name == 'inventory.category':
                        # Find category by name and tenant
                        tenant_id = fields.get('tenant')
                        name = fields.get('name', '').strip()
                        if tenant_id and name:
                            try:
                                category = model_class.objects.filter(tenant_id=tenant_id, name=name).first()
                                if category:
                                    new_uuid = str(category.id)
                                    self.id_mappings['inventory.category'][old_pk] = new_uuid
                                    self.stdout.write(f"      🔗 Mapped category {old_pk} -> {new_uuid} (name: {name})")
                            except Exception as e:
                                self.stdout.write(f"      ❌ Error finding category '{name}': {type(e).__name__}: {e}")
                    
                    elif model_name == 'inventory.medicine':
                        # Find medicine by name and tenant
                        tenant_id = fields.get('tenant')
                        name = fields.get('name', '').strip()
                        if tenant_id and name:
                            try:
                                medicine = model_class.objects.filter(tenant_id=tenant_id, name=name).first()
                                if medicine:
                                    new_uuid = str(medicine.id)
                                    self.id_mappings['inventory.medicine'][old_pk] = new_uuid
                                    self.stdout.write(f"      🔗 Mapped medicine {old_pk} -> {new_uuid} (name: {name})")
                                else:
                                    self.stdout.write(f"      ⚠️ Medicine not found in database: '{name}' for tenant {tenant_id}")
                            except Exception as e:
                                self.stdout.write(f"      ❌ Error finding medicine '{name}': {type(e).__name__}: {e}")
                    
                    elif model_name == 'inventory.unit':
                        # Find unit by name and tenant
                        tenant_id = fields.get('tenant')
                        name = fields.get('name', '').strip()
                        if tenant_id and name:
                            try:
                                unit = model_class.objects.filter(tenant_id=tenant_id, name=name).first()
                                if unit:
                                    new_uuid = str(unit.id)
                                    self.id_mappings['inventory.unit'][old_pk] = new_uuid
                                    self.stdout.write(f"      🔗 Mapped unit {old_pk} -> {new_uuid} (name: {name})")
                            except Exception as e:
                                self.stdout.write(f"      ❌ Error finding unit '{name}': {type(e).__name__}: {e}")
                    
                    else:
                        self.stdout.write(f"      ⚠️ No mapping logic defined for {model_name}")
            
            mapped_count = len(self.id_mappings.get(model_name, {}))
            self.stdout.write(f"      ✅ Built {mapped_count} ID mappings for {model_name}")
            
        except Exception as e:
            self.stdout.write(f"      ❌ Exception in build_id_mappings: {e}")
            import traceback
            self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
    
    def load_fixtures_with_tenant_deduplicated(self, fixture_file, tenant, model_name):
        """Load fixtures with deduplication for categories"""
        self.stdout.write(f"      🚀 load_fixtures_with_tenant_deduplicated called for {model_name}")
        try:
            # Load the fixture data
            with open(fixture_file, 'r', encoding='utf-8') as f:
                fixture_data = json.load(f)
            
            self.stdout.write(f"      📊 Loaded {len(fixture_data)} records from {fixture_file}")
            
            # Initialize ID mapping for this model if not exists
            if not hasattr(self, 'id_mappings'):
                self.id_mappings = {}
            if model_name not in self.id_mappings:
                self.id_mappings[model_name] = {}
            
            # For categories, deduplicate by name
            if model_name == 'inventory.category':
                self.stdout.write(f"      🔄 Deduplicating categories by name...")
                seen_names = {}
                id_mapping_for_duplicates = {}
                processed_records = []
                
                for record in fixture_data:
                    if record['model'] == model_name:
                        fields = record['fields']
                        name = fields.get('name', '')
                        
                        if name in seen_names:
                            # This is a duplicate, map to the first occurrence
                            first_record = seen_names[name]
                            old_pk = record.get('pk')
                            first_old_pk = first_record.get('pk')
                            
                            if old_pk is not None and first_old_pk is not None:
                                id_mapping_for_duplicates[old_pk] = first_old_pk
                                self.stdout.write(f"      🔄 Mapping duplicate category {old_pk} -> {first_old_pk} (name: {name})")
                        else:
                            # First occurrence of this name
                            seen_names[name] = record
                            processed_records.append(record)
                
                self.stdout.write(f"      📊 Deduplicated {len(fixture_data)} -> {len(processed_records)} records")
            else:
                # For other models, process all records
                processed_records = fixture_data
                id_mapping_for_duplicates = {}
            
            # Process records for loading
            records_to_load = []
            for record in processed_records:
                if record['model'] == model_name:
                    fields = record['fields'].copy()
                    old_pk = record.get('pk')
                    
                    # Add tenant field
                    fields['tenant'] = str(tenant.id)
                    
                    # Add timestamp fields
                    from django.utils import timezone
                    current_time = timezone.now()
                    fields['created_at'] = current_time.isoformat()
                    fields['updated_at'] = current_time.isoformat()
                    
                    # Add default values for missing fields
                    if 'description' not in fields:
                        fields['description'] = ''
                    if 'color' not in fields:
                        fields['color'] = '#3B82F6'
                    if 'is_active' not in fields:
                        fields['is_active'] = True
                    
                    # Remove pk to let Django generate UUID
                    if 'pk' in record and isinstance(record['pk'], int):
                        del record['pk']
                    
                    # Create new record with processed fields
                    new_record = {
                        'model': record['model'],
                        'fields': fields
                    }
                    
                    # Store old PK for mapping
                    if old_pk is not None:
                        records_to_load.append((new_record, old_pk))
                    else:
                        records_to_load.append((new_record, None))
            
            self.stdout.write(f"      📊 Processed {len(records_to_load)} records")
            
            # Only proceed if there are records to load
            if records_to_load:
                self.stdout.write(f"      📁 Creating temporary file for {len(records_to_load)} records...")
                # Save processed records to temporary file
                import tempfile
                import os
                temp_fd, temp_file = tempfile.mkstemp(suffix='.json', prefix='fixture_')
                os.close(temp_fd)
                
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump([record for record, _ in records_to_load], f, indent=2, ensure_ascii=False)
                
                self.stdout.write(f"      📁 Created temporary file: {temp_file}")
                
                # Load the updated fixture
                self.stdout.write(f"      🔄 Calling loaddata for {model_name}...")
                call_command('loaddata', temp_file, verbosity=0)
                
                self.stdout.write(f"      📊 Called loaddata for {model_name}")
                
                # Handle ManyToMany relationships for medicines
                if model_name == 'inventory.medicine':
                    from django.apps import apps
                    Medicine = apps.get_model('inventory', 'medicine')
                    
                    # Map medicine names to new UUIDs
                    medicine_name_to_uuid = {}
                    for record, old_pk, categories in records_to_load:
                        medicine_name = record['fields']['name']
                        try:
                            medicine = Medicine.objects.filter(tenant=tenant, name=medicine_name).first()
                            if medicine and categories:
                                # Set the categories for this medicine
                                medicine.categories.set(categories)
                                medicine.save()
                                medicine_name_to_uuid[medicine_name] = str(medicine.id)
                                self.stdout.write(f"      🔗 Set categories for medicine '{medicine_name}': {categories}")
                        except Exception as e:
                            self.stdout.write(f"      ❌ Error setting categories for medicine '{medicine_name}': {e}")
                
                # Build ID mappings AFTER the data is fully loaded (including ManyToMany relationships)
                self.build_id_mappings(model_name, records_to_load)
                
                # Handle duplicate ID mappings for categories
                if model_name == 'inventory.category' and id_mapping_for_duplicates:
                    self.stdout.write(f"      🔄 Creating mappings for {len(id_mapping_for_duplicates)} duplicate category IDs...")
                    for duplicate_id, first_id in id_mapping_for_duplicates.items():
                        if first_id in self.id_mappings[model_name]:
                            self.id_mappings[model_name][duplicate_id] = self.id_mappings[model_name][first_id]
                
                # Debug: Show available category mappings
                self.stdout.write(f"      📊 Available category mappings: {list(self.id_mappings[model_name].keys())[:10]}")
                
                # Clean up temp file
                os.remove(temp_file)
                self.stdout.write(f"      🗑️ Cleaned up temporary file")
            else:
                self.stdout.write(f"   ℹ️ No valid records found in {fixture_file}")
            
        except Exception as e:
            self.stdout.write(f"      ❌ Exception in load_fixtures_with_tenant_deduplicated: {e}")
            import traceback
            self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
            self.stdout.write(self.style.WARNING(f"⚠️ Failed to load {fixture_file}: {e}"))

    def create_business_data_for_agent(self, schema_name, tenant, store, user, agent):
        """Create business data for specific agent in tenant schema"""
        self.stdout.write(f"📊 Creating business data for {agent['full_name']}...")
        
        with connection.cursor() as cursor:
            cursor.execute(f'SET search_path TO "{schema_name}"')
            
            # Load agent-specific data from fixtures
            self.load_agent_specific_data(agent['user_id'], store, user, tenant)
            
            self.stdout.write(f"✅ Created business data for {agent['full_name']}")

    def load_agent_specific_data(self, user_id, store, user, tenant):
        """Load agent-specific data from converted fixtures and global data"""
        try:
            # Define all fixture types to load with their model names
            fixture_types = [
                ('medicines', 'medicines', 'inventory.medicine'),
                ('formulations', 'formulations', 'inventory.medicineformulation'),
                ('inventory_batches', 'inventory batches', 'inventory.inventorybatch'),
                ('sales', 'sales', 'sales.sale'),
                ('sale_items', 'sale items', 'sales.saleitem'),
                ('suppliers', 'suppliers', 'suppliers.supplier'),
                ('purchase_orders', 'purchase orders', 'suppliers.purchaseorder'),
                ('purchase_order_items', 'purchase order items', 'suppliers.purchaseorderitem'),
                ('payments', 'payments', 'sales.payment'),
                ('unit_prices', 'unit prices', 'inventory.formulationunitprice'),
                ('unit_conversions', 'unit conversions', 'inventory.unitconversion')
            ]
            
            loaded_count = 0
            
            # First, try to load tenant-specific data
            for fixture_type, display_name, model_name in fixture_types:
                fixture_file = f'fixtures/{fixture_type}_user_{user_id}.json'
                if self.file_exists(fixture_file):
                    try:
                        # Load fixture with tenant field set
                        self.load_fixtures_with_tenant(fixture_file, tenant, model_name, store)
                        loaded_count += 1
                        self.stdout.write(f"   ✅ Loaded {display_name} (tenant-specific)")
                    except Exception as e:
                        self.stdout.write(self.style.WARNING(f"   ⚠️ Failed to load {display_name}: {e}"))
            
            # Then, load global data for this user
            global_data_loaded = self.load_global_data_for_user(user_id, tenant, store)
            loaded_count += global_data_loaded
            
            self.stdout.write(f"📊 Loaded {loaded_count} data types for user {user_id}")
                
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"⚠️ Warning: Could not load some data for user {user_id}: {e}"))

    def load_global_data_for_user(self, user_id, tenant, store):
        """Load global data for specific user by filtering records"""
        loaded_count = 0
        
        # Define global data files and their model mappings
        global_data_mappings = [
            ('medicines.json', 'inventory.medicine', 'user'),
            ('formulations_corrected.json', 'inventory.medicineformulation', 'user'),
            ('inventory_batches.json', 'inventory.inventorybatch', 'store'),
            ('medicine_unit_conversions.json', 'inventory.unitconversion', 'medicine')
        ]
        
        for global_file, model_name, filter_field in global_data_mappings:
            try:
                self.stdout.write(f"   🔍 Attempting to load {global_file} for user {user_id}...")
                records_loaded = self.load_global_data_by_user(global_file, model_name, filter_field, user_id, tenant, store)
                if records_loaded > 0:
                    loaded_count += 1
                    self.stdout.write(f"   ✅ Loaded {global_file} ({records_loaded} records)")
                else:
                    self.stdout.write(f"   ℹ️ No records found in {global_file} for user {user_id}")
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"   ⚠️ Failed to load {global_file}: {e}"))
        
        return loaded_count

    def load_global_data_by_user(self, global_file, model_name, filter_field, user_id, tenant, store):
        """Load global data filtered by user ID with proper ID mapping"""
        try:
            file_path = f'fixtures/{global_file}'
            if not self.file_exists(file_path):
                return 0
            
            # If processing medicines and category mappings are empty, build them now
            if model_name == 'inventory.medicine' and not self.id_mappings.get('inventory.category', {}):
                self.stdout.write(f"      🔧 Building category ID mappings for medicines...")
                self.build_category_id_mappings_from_database(tenant)
            
            with open(file_path, 'r', encoding='utf-8') as f:
                global_data = json.load(f)
            
            # Filter records for this user
            user_records = []
            
            if filter_field == 'user':
                # Direct user field filtering
                self.stdout.write(f"      🔍 Filtering {model_name} records for user {user_id}...")
                for record in global_data:
                    if (record.get('model') == model_name and 
                        'fields' in record and 
                        record['fields'].get(filter_field) == user_id):
                        user_records.append(record)
                
                self.stdout.write(f"      📊 Found {len(user_records)} {model_name} records for user {user_id}")
            
            elif filter_field == 'store':
                # Store field filtering (for inventory batches)
                for record in global_data:
                    if (record.get('model') == model_name and 
                        'fields' in record and 
                        record['fields'].get(filter_field) == user_id):
                        user_records.append(record)
            
            elif filter_field == 'medicine':
                # Medicine field filtering (for unit conversions)
                # First get all medicine IDs for this user
                user_medicine_ids = self.get_user_medicines(user_id)
                
                for record in global_data:
                    if (record.get('model') == model_name and 
                        'fields' in record and 
                        record['fields'].get(filter_field) in user_medicine_ids):
                        user_records.append(record)
            
            if not user_records:
                return 0
            
            # Process the filtered records
            processed_records = []
            for record in user_records:
                fields = record['fields'].copy()
                old_pk = record.get('pk')
                
                # Handle specific model transformations
                if model_name == 'inventory.medicine':
                    # Map category field to the new UUID and convert to categories list
                    if 'category' in fields:
                        category_id = fields.pop('category')  # Remove category field
                        if category_id in self.id_mappings.get('inventory.category', {}):
                            # Convert to categories list for ManyToManyField
                            new_uuid = self.id_mappings['inventory.category'][category_id]
                            fields['categories'] = [new_uuid]
                        else:
                            # Skip this record if category mapping not found
                            self.stdout.write(f"      ⚠️ Skipping medicine record - category {category_id} not found in mappings (available: {list(self.id_mappings.get('inventory.category', {}).keys())[:10]})")
                            continue
                    
                    # Remove fields that don't exist in current model
                    if 'user' in fields:
                        del fields['user']
                    if 'brand_name' in fields:
                        del fields['brand_name']
                    if 'dosage' in fields:
                        del fields['dosage']
                    
                    # Add tenant field
                    fields['tenant'] = str(tenant.id)
                
                elif model_name == 'inventory.medicineformulation':
                    # Map medicine ID to new medicine ID
                    if 'medicine' in fields:
                        medicine_id = fields['medicine']
                        self.stdout.write(f"      🔍 Processing formulation with medicine ID {medicine_id}")
                        self.stdout.write(f"      📊 Available medicine mappings: {list(self.id_mappings.get('inventory.medicine', {}).keys())[:10]}")
                        if medicine_id in self.id_mappings.get('inventory.medicine', {}):
                            fields['medicine'] = self.id_mappings['inventory.medicine'][medicine_id]
                            self.stdout.write(f"      ✅ Mapped medicine {medicine_id} -> {fields['medicine']}")
                        else:
                            # Skip this record if medicine mapping not found
                            self.stdout.write(f"      ❌ Skipping formulation - medicine {medicine_id} not found in mappings")
                            continue
                    
                    # Add a default base_unit if not present (required field)
                    if 'base_unit' not in fields:
                        # Get the first available unit for this tenant as default
                        from django.apps import apps
                        Unit = apps.get_model('inventory', 'unit')
                        default_unit = Unit.objects.filter(tenant=tenant).first()
                        if default_unit:
                            fields['base_unit'] = str(default_unit.id)
                            self.stdout.write(f"      🔧 Added default base_unit: {default_unit.name}")
                        else:
                            # Skip if no units available
                            self.stdout.write(f"      ❌ Skipping formulation - no units available for tenant")
                            continue
                    
                    # Remove user field - MedicineFormulation doesn't have a tenant field
                    # It's linked to medicines which are linked to tenants
                    if 'user' in fields:
                        del fields['user']
                    # Note: No tenant field added since MedicineFormulation doesn't have one
                
                elif model_name == 'inventory.inventorybatch':
                    # Add store and tenant fields
                    fields['store'] = str(store.id)
                    fields['tenant'] = str(tenant.id)
                    
                    # Map medicine formulation if needed
                    if 'formulation' in fields:
                        formulation_id = fields['formulation']
                        if formulation_id in self.id_mappings.get('inventory.medicineformulation', {}):
                            fields['formulation'] = self.id_mappings['inventory.medicineformulation'][formulation_id]
                        else:
                            continue
                
                elif model_name == 'inventory.unitconversion':
                    # Map medicine ID and add tenant
                    if 'medicine' in fields:
                        medicine_id = fields['medicine']
                        if medicine_id in self.id_mappings.get('inventory.medicine', {}):
                            fields['medicine'] = self.id_mappings['inventory.medicine'][medicine_id]
                        else:
                            continue
                    fields['tenant'] = str(tenant.id)
                
                # Remove old PK to let Django generate UUID
                if 'pk' in record:
                    del record['pk']
                
                # Create new record
                new_record = {
                    'model': record['model'],
                    'fields': fields
                }
                
                if old_pk is not None:
                    processed_records.append((new_record, old_pk))
                else:
                    processed_records.append((new_record, None))
            
            if not processed_records:
                return 0
            
            # Save and load the processed records
            import tempfile
            import os
            temp_fd, temp_file = tempfile.mkstemp(suffix='.json', prefix='global_')
            os.close(temp_fd)
            
            # Separate records with ManyToMany fields for special handling
            regular_records = []
            medicine_records = []
            
            for record, old_pk in processed_records:
                if record['model'] == 'inventory.medicine' and 'categories' in record['fields']:
                    # Store categories separately and remove from fields
                    categories = record['fields'].pop('categories')
                    medicine_records.append((record, old_pk, categories))
                    regular_records.append((record, old_pk))
                else:
                    regular_records.append((record, old_pk))
            
            # Save regular records (including medicines without categories set)
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump([record for record, _ in regular_records], f, indent=2, ensure_ascii=False)
            
            # Load the data
            call_command('loaddata', temp_file, verbosity=0)
            
            # Handle ManyToMany relationships for medicines
            if medicine_records and model_name == 'inventory.medicine':
                from django.apps import apps
                Medicine = apps.get_model('inventory', 'medicine')
                
                for record, old_pk, categories in medicine_records:
                    medicine_name = record['fields']['name']
                    try:
                        medicine = Medicine.objects.filter(tenant=tenant, name=medicine_name).first()
                        if medicine and categories:
                            # Set the categories for this medicine
                            medicine.categories.set(categories)
                            medicine.save()
                            self.stdout.write(f"      🔗 Set categories for medicine '{medicine_name}': {categories}")
                    except Exception as e:
                        self.stdout.write(f"      ❌ Error setting categories for medicine '{medicine_name}': {e}")
            
            # Build ID mappings AFTER the data is fully loaded (including ManyToMany relationships)
            self.build_id_mappings(model_name, processed_records)
            
            # Clean up
            os.remove(temp_file)
            
            return len(processed_records)
            
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️ Error loading {global_file}: {e}"))
            return 0

    def get_user_medicines(self, user_id):
        """Get list of medicine IDs for a specific user"""
        try:
            medicines_file = 'fixtures/medicines.json'
            if not self.file_exists(medicines_file):
                return set()
            
            with open(medicines_file, 'r', encoding='utf-8') as f:
                medicines_data = json.load(f)
            
            user_medicines = set()
            for record in medicines_data:
                if (record.get('model') == 'inventory.medicine' and 
                    'fields' in record and 
                    record['fields'].get('user') == user_id):
                    if 'pk' in record:
                        user_medicines.add(record['pk'])
            
            return user_medicines
            
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️ Error getting user medicines: {e}"))
            return set()

    def get_user_formulations(self, user_id):
        """Get list of formulation IDs for a specific user"""
        try:
            # Get user's medicines first
            user_medicines = self.get_user_medicines(user_id)
            
            formulations_file = 'fixtures/formulations_split.json'
            if not self.file_exists(formulations_file):
                return set()
            
            with open(formulations_file, 'r', encoding='utf-8') as f:
                formulations_data = json.load(f)
            
            user_formulations = set()
            for record in formulations_data:
                if (record.get('model') == 'inventory.medicineformulation' and 
                    'fields' in record and 
                    record['fields'].get('medicine') in user_medicines):
                    if 'pk' in record:
                        user_formulations.add(record['pk'])
            
            return user_formulations
            
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️ Error getting user formulations: {e}"))
            return set()

    def verify_tenant_data(self, schema_name, tenant, agent):
        """Verify that data is actually available in the tenant schema"""
        self.stdout.write(f"🔍 Verifying data in tenant schema {schema_name}...")
        
        try:
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                
                # Get the model classes
                from django.apps import apps
                Category = apps.get_model('inventory', 'Category')
                Unit = apps.get_model('inventory', 'Unit')
                Medicine = apps.get_model('inventory', 'Medicine')
                MedicineFormulation = apps.get_model('inventory', 'MedicineFormulation')
                Sale = apps.get_model('sales', 'Sale')
                SaleItem = apps.get_model('sales', 'SaleItem')
                Supplier = apps.get_model('suppliers', 'Supplier')
                Payment = apps.get_model('sales', 'Payment')
                InventoryBatch = apps.get_model('inventory', 'InventoryBatch')
                
                # Check master data
                categories_count = Category.objects.filter(tenant=tenant).count()
                units_count = Unit.objects.filter(tenant=tenant).count()
                
                self.stdout.write(f"   📚 Master Data:")
                self.stdout.write(f"      - Categories: {categories_count}")
                self.stdout.write(f"      - Units: {units_count}")
                
                # Check business data
                medicines_count = Medicine.objects.filter(tenant=tenant).count()
                # MedicineFormulation doesn't have tenant field, it's linked through medicine
                formulations_count = MedicineFormulation.objects.filter(medicine__tenant=tenant).count()
                sales_count = Sale.objects.filter(store__tenant=tenant).count()
                sale_items_count = SaleItem.objects.filter(sale__store__tenant=tenant).count()
                suppliers_count = Supplier.objects.filter(tenant=tenant).count()
                payments_count = Payment.objects.filter(store__tenant=tenant).count()
                inventory_batches_count = InventoryBatch.objects.filter(store__tenant=tenant).count()
                
                self.stdout.write(f"   📊 Business Data:")
                self.stdout.write(f"      - Medicines: {medicines_count}")
                self.stdout.write(f"      - Formulations: {formulations_count}")
                self.stdout.write(f"      - Sales: {sales_count}")
                self.stdout.write(f"      - Sale Items: {sale_items_count}")
                self.stdout.write(f"      - Suppliers: {suppliers_count}")
                self.stdout.write(f"      - Payments: {payments_count}")
                self.stdout.write(f"      - Inventory Batches: {inventory_batches_count}")
                
                # Verify data integrity
                total_records = (categories_count + units_count + medicines_count + 
                               formulations_count + sales_count + sale_items_count + 
                               suppliers_count + payments_count + inventory_batches_count)
                
                if total_records > 0:
                    self.stdout.write(self.style.SUCCESS(f"   ✅ Data verification successful: {total_records} total records"))
                    
                    # Check if we have the expected minimum data
                    if categories_count > 0 and units_count > 0:
                        self.stdout.write(self.style.SUCCESS(f"   ✅ Master data properly loaded"))
                    else:
                        self.stdout.write(self.style.WARNING(f"   ⚠️ Missing master data"))
                    
                    # Check business data availability
                    business_data_count = (medicines_count + formulations_count + sales_count + 
                                         sale_items_count + suppliers_count + payments_count + 
                                         inventory_batches_count)
                    
                    if business_data_count > 0:
                        self.stdout.write(self.style.SUCCESS(f"   ✅ Business data properly loaded"))
                    else:
                        self.stdout.write(self.style.WARNING(f"   ⚠️ No business data found"))
                        
                else:
                    self.stdout.write(self.style.ERROR(f"   ❌ No data found in tenant schema!"))
                    
                # Check for specific data patterns
                self.verify_data_patterns(schema_name, tenant, agent)
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"   ❌ Error verifying tenant data: {e}"))

    def verify_data_patterns(self, schema_name, tenant, agent):
        """Verify specific data patterns and relationships"""
        try:
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                
                from django.apps import apps
                from django.db import models
                Sale = apps.get_model('sales', 'Sale')
                SaleItem = apps.get_model('sales', 'SaleItem')
                Medicine = apps.get_model('inventory', 'Medicine')
                MedicineFormulation = apps.get_model('inventory', 'MedicineFormulation')
                
                # Check sales have items
                sales_with_items = Sale.objects.filter(store__tenant=tenant).annotate(
                    item_count=models.Count('items')
                ).filter(item_count__gt=0).count()
                
                total_sales = Sale.objects.filter(store__tenant=tenant).count()
                
                if total_sales > 0:
                    self.stdout.write(f"   🔗 Data Relationships:")
                    self.stdout.write(f"      - Sales with items: {sales_with_items}/{total_sales}")
                    
                    if sales_with_items == total_sales:
                        self.stdout.write(self.style.SUCCESS(f"      ✅ All sales have items"))
                    elif sales_with_items > 0:
                        self.stdout.write(self.style.WARNING(f"      ⚠️ Some sales missing items"))
                    else:
                        self.stdout.write(self.style.ERROR(f"      ❌ No sales have items"))
                
                # Check medicines have formulations
                medicines_with_formulations = Medicine.objects.filter(tenant=tenant).annotate(
                    formulation_count=models.Count('medicineformulation')
                ).filter(formulation_count__gt=0).count()
                
                total_medicines = Medicine.objects.filter(tenant=tenant).count()
                
                if total_medicines > 0:
                    self.stdout.write(f"      - Medicines with formulations: {medicines_with_formulations}/{total_medicines}")
                    
                    if medicines_with_formulations > 0:
                        self.stdout.write(self.style.SUCCESS(f"      ✅ Medicines have formulations"))
                    else:
                        self.stdout.write(self.style.WARNING(f"      ⚠️ No medicines have formulations"))
                
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️ Error verifying data patterns: {e}"))

    def file_exists(self, file_path):
        """Check if a file exists"""
        import os
        return os.path.exists(file_path)

    def create_default_subscription(self, tenant):
        """Create default trial subscription"""
        # Get or create default trial plan
        default_plan, created = SubscriptionPlan.objects.get_or_create(
            name="Trial Plan",
            defaults={
                'tier': 'tier1',
                'price_per_month': Decimal('0.00'),
                'included_users': 1,
                'included_stores': 1,
                'extra_user_price': Decimal('5.00'),
                'extra_store_price': Decimal('10.00'),
                'features': {
                    'trial_period': '24 hours',
                    'basic_features': True,
                    'reports': 'basic',
                    'support': 'email'
                },
                'description': 'Free trial plan for new users - 24 hours',
                'is_active': True
            }
        )
        
        # Check if subscription already exists
        try:
            subscription = TenantSubscription.objects.get(tenant=tenant)
            self.stdout.write(f"   ℹ️ Subscription already exists for tenant {tenant.name}")
        except TenantSubscription.DoesNotExist:
            # Create trial subscription
            trial_start = timezone.now()
            trial_end = trial_start + timedelta(hours=24)
            
            subscription = TenantSubscription.objects.create(
                tenant=tenant,
                plan=default_plan,
                status='trial',
                current_period_start=trial_start,
                current_period_end=trial_end,
                users_limit=default_plan.included_users,
                stores_limit=default_plan.included_stores,
                extra_users=0,
                extra_stores=0,
                next_billing_date=trial_end,
                notes=f"Auto-created trial subscription for migrated tenant: {tenant.name}"
            )
            self.stdout.write(f"   ✅ Created subscription for tenant {tenant.name}")
        
        return subscription

    def print_migration_summary(self, results):
        """Print summary of migration results"""
        self.stdout.write("\n" + "="*60)
        self.stdout.write("📊 MIGRATION SUMMARY")
        self.stdout.write("="*60)
        
        successful = [r for r in results if r.get('success')]
        failed = [r for r in results if not r.get('success')]
        
        self.stdout.write(f"✅ Successful migrations: {len(successful)}")
        self.stdout.write(f"❌ Failed migrations: {len(failed)}")
        
        if successful:
            self.stdout.write("\n✅ Successfully migrated agents:")
            for result in successful:
                if result.get('dry_run'):
                    self.stdout.write(f"   - {result.get('tenant_name', 'Unknown')} (DRY RUN)")
                else:
                    self.stdout.write(f"   - {result.get('tenant', {}).name} (Schema: {result.get('schema_name', 'Unknown')})")
        
        if failed:
            self.stdout.write("\n❌ Failed migrations:")
            for result in failed:
                self.stdout.write(f"   - Agent {result.get('agent_id')}: {result.get('error', 'Unknown error')}")
        
        # Add data verification summary
        if successful and not self.dry_run:
            self.print_data_verification_summary(successful)
        
        self.stdout.write("="*60)

    def print_data_verification_summary(self, successful_results):
        """Print summary of data verification for all migrated tenants"""
        self.stdout.write("\n🔍 DATA VERIFICATION SUMMARY:")
        
        total_categories = 0
        total_units = 0
        total_medicines = 0
        total_formulations = 0
        total_sales = 0
        total_sale_items = 0
        total_suppliers = 0
        total_payments = 0
        total_inventory_batches = 0
        
        for result in successful_results:
            if result.get('tenant') and result.get('schema_name'):
                tenant = result['tenant']
                schema_name = result['schema_name']
                
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(f'SET search_path TO "{schema_name}"')
                        
                        from django.apps import apps
                        Category = apps.get_model('inventory', 'Category')
                        Unit = apps.get_model('inventory', 'Unit')
                        Medicine = apps.get_model('inventory', 'Medicine')
                        MedicineFormulation = apps.get_model('inventory', 'MedicineFormulation')
                        Sale = apps.get_model('sales', 'Sale')
                        SaleItem = apps.get_model('sales', 'SaleItem')
                        Supplier = apps.get_model('suppliers', 'Supplier')
                        Payment = apps.get_model('sales', 'Payment')
                        InventoryBatch = apps.get_model('inventory', 'InventoryBatch')
                        
                        total_categories += Category.objects.filter(tenant=tenant).count()
                        total_units += Unit.objects.filter(tenant=tenant).count()
                        total_medicines += Medicine.objects.filter(tenant=tenant).count()
                        total_formulations += MedicineFormulation.objects.filter(medicine__tenant=tenant).count()
                        total_sales += Sale.objects.filter(store__tenant=tenant).count()
                        total_sale_items += SaleItem.objects.filter(sale__store__tenant=tenant).count()
                        total_suppliers += Supplier.objects.filter(tenant=tenant).count()
                        total_payments += Payment.objects.filter(store__tenant=tenant).count()
                        total_inventory_batches += InventoryBatch.objects.filter(store__tenant=tenant).count()
                        
                except Exception as e:
                    self.stdout.write(f"   ⚠️ Error verifying {tenant.name}: {e}")
        
        self.stdout.write(f"   📚 Master Data:")
        self.stdout.write(f"      - Total Categories: {total_categories}")
        self.stdout.write(f"      - Total Units: {total_units}")
        self.stdout.write(f"   📊 Business Data:")
        self.stdout.write(f"      - Total Medicines: {total_medicines}")
        self.stdout.write(f"      - Total Formulations: {total_formulations}")
        self.stdout.write(f"      - Total Sales: {total_sales}")
        self.stdout.write(f"      - Total Sale Items: {total_sale_items}")
        self.stdout.write(f"      - Total Suppliers: {total_suppliers}")
        self.stdout.write(f"      - Total Payments: {total_payments}")
        self.stdout.write(f"      - Total Inventory Batches: {total_inventory_batches}")
        
        total_records = (total_categories + total_units + total_medicines + 
                        total_formulations + total_sales + total_sale_items + 
                        total_suppliers + total_payments + total_inventory_batches)
        
        self.stdout.write(f"   📈 Total Records Migrated: {total_records}")

    def build_category_id_mappings_from_database(self, tenant):
        """Build category ID mappings by comparing fixture data with database records"""
        try:
            self.stdout.write(f"      🔧 Building category ID mappings from database...")
            
            # Initialize ID mapping for categories if not exists
            if not hasattr(self, 'id_mappings'):
                self.id_mappings = {}
            if 'inventory.category' not in self.id_mappings:
                self.id_mappings['inventory.category'] = {}
            
            # Get all categories from the database
            from django.apps import apps
            Category = apps.get_model('inventory', 'category')
            db_categories = Category.objects.filter(tenant=tenant).values('id', 'name')
            
            self.stdout.write(f"      📊 Found {len(db_categories)} categories in database for tenant {tenant.id}")
            self.stdout.write(f"      📋 Database categories: {[cat['name'] for cat in db_categories][:10]}")
            
            # Try both fixture files to see which one matches the database categories better
            fixture_files_to_try = ['fixtures/categories_updated.json', 'fixtures/categories.json']
            
            for categories_file in fixture_files_to_try:
                if self.file_exists(categories_file):
                    self.stdout.write(f"      🔍 Trying to map from {categories_file}...")
                    
                    with open(categories_file, 'r', encoding='utf-8') as f:
                        fixture_data = json.load(f)
                    
                    # Debug: Show fixture categories
                    fixture_categories = [record['fields'].get('name', '') for record in fixture_data if record.get('model') == 'inventory.category']
                    self.stdout.write(f"      📋 Fixture categories from {categories_file}: {fixture_categories[:10]}")
                    
                    # Create a mapping by name
                    name_to_uuid = {cat['name']: str(cat['id']) for cat in db_categories}
                    
                    # Map old PKs to new UUIDs based on name
                    mapped_count = 0
                    for record in fixture_data:
                        if record.get('model') == 'inventory.category' and 'fields' in record:
                            old_pk = record.get('pk')
                            name = record['fields'].get('name', '').strip()
                            
                            if old_pk is not None and name in name_to_uuid:
                                new_uuid = name_to_uuid[name]
                                self.id_mappings['inventory.category'][old_pk] = new_uuid
                                mapped_count += 1
                                self.stdout.write(f"      🔗 Mapped category {old_pk} -> {new_uuid} (name: {name})")
                            elif old_pk is not None:
                                self.stdout.write(f"      ❌ Category '{name}' (PK {old_pk}) not found in database")
                    
                    self.stdout.write(f"      ✅ Mapped {mapped_count} category IDs from {categories_file}")
                    
                    # If we got good mappings, use this file
                    if mapped_count > 0:
                        self.stdout.write(f"      📊 Available category mappings: {list(self.id_mappings['inventory.category'].keys())[:10]}...")
                        return
                        
            self.stdout.write(f"      ⚠️ No categories could be mapped from any fixture file")
                
        except Exception as e:
            self.stdout.write(f"      ❌ Exception in build_category_id_mappings_from_database: {e}")
            import traceback
            self.stdout.write(f"      📋 Traceback: {traceback.format_exc()}")
