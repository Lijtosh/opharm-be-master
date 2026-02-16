from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from core.models import Tenant


class Command(BaseCommand):
    help = 'Verify data in tenant schemas'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tenant-id',
            type=int,
            help='Verify data for specific tenant ID'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Verify data for all tenants'
        )
        parser.add_argument(
            '--schema',
            type=str,
            help='Verify data in specific schema name'
        )

    def handle(self, *args, **options):
        if options['tenant_id']:
            self.verify_specific_tenant(options['tenant_id'])
        elif options['all']:
            self.verify_all_tenants()
        elif options['schema']:
            self.verify_schema(options['schema'])
        else:
            raise CommandError('Please specify --tenant-id, --all, or --schema')

    def verify_specific_tenant(self, tenant_id):
        """Verify data for a specific tenant"""
        try:
            tenant = Tenant.objects.get(id=tenant_id)
            self.verify_tenant_data(tenant.schema_name, tenant, f"Tenant {tenant_id}")
        except Tenant.DoesNotExist:
            raise CommandError(f'Tenant with ID {tenant_id} does not exist')

    def verify_all_tenants(self):
        """Verify data for all tenants"""
        tenants = Tenant.objects.all()
        self.stdout.write(f"🔍 Verifying data for {tenants.count()} tenants...")
        
        for tenant in tenants:
            self.stdout.write(f"\n🏢 {tenant.name} (Schema: {tenant.schema_name})")
            self.verify_tenant_data(tenant.schema_name, tenant, tenant.name)

    def verify_schema(self, schema_name):
        """Verify data in a specific schema"""
        try:
            tenant = Tenant.objects.get(schema_name=schema_name)
            self.verify_tenant_data(schema_name, tenant, f"Schema {schema_name}")
        except Tenant.DoesNotExist:
            raise CommandError(f'Schema {schema_name} does not exist')

    def verify_tenant_data(self, schema_name, tenant, display_name):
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
                self.verify_data_patterns(schema_name, tenant, display_name)
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"   ❌ Error verifying tenant data: {e}"))

    def verify_data_patterns(self, schema_name, tenant, display_name):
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
