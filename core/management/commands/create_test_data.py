import uuid
import os
from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta
import random
from django.db import connection

from core.models import Tenant, Store, Role, PaymentMethod, InventoryTransactionType, AlertType, SubscriptionPlan, TenantSubscription, SubscriptionPayment
from users.models import User
from inventory.models import Medicine, MedicineFormulation, Unit, UnitConversion, InventoryBatch, InventoryTransaction, FormulationUnitPrice, Category
from sales.models import Sale, SaleItem, Discount, SaleDiscount, Return, ReturnItem, Payment, LedgerEntry
from suppliers.models import Supplier, PurchaseOrder, PurchaseOrderItem
from alerts.models import Alert

class Command(BaseCommand):
    help = 'Create comprehensive test data for the pharmacy system with unit pricing and discounts'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before creating new test data',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force creation even if test data already exists',
        )

    def check_test_data_status(self):
        """Check if test data already exists and skip if found"""
        self.stdout.write('🔍 Checking if test data already exists...')
        
        # Check for key test data indicators
        test_tenant_exists = Tenant.objects.filter(schema_name="test_pharmacy").exists()
        test_users_exist = User.objects.filter(email__contains='@testpharmacy.com').exists()
        test_medicines_exist = Medicine.objects.filter(name__in=['Acetaminophen', 'Ibuprofen', 'Amoxicillin']).exists()
        
        if test_tenant_exists or test_users_exist or test_medicines_exist:
            self.stdout.write(self.style.SUCCESS('\n✅ Test data already exists!'))
            
            if test_tenant_exists:
                self.stdout.write('   - Test tenant found')
            if test_users_exist:
                self.stdout.write('   - Test users found')
            if test_medicines_exist:
                self.stdout.write('   - Test medicines found')
            
            self.stdout.write('\nSkipping creation. Use --clear to remove existing data first.')
            raise CommandError('Test data already exists. Use --clear to remove existing data or --force to continue.')
        else:
            self.stdout.write('✅ No existing test data found - proceeding with creation')

    def handle(self, *args, **options):
        # --- SHARED DATA: Always use public schema for shared models ---
        with connection.cursor() as cursor:
            cursor.execute('SET search_path TO public')

            if options['clear']:
                self.stdout.write('Clearing existing data...')
                # Clear all test data (shared and tenant)
                Sale.objects.all().delete()
                SaleItem.objects.all().delete()
                Return.objects.all().delete()
                ReturnItem.objects.all().delete()
                Payment.objects.all().delete()
                LedgerEntry.objects.all().delete()
                Discount.objects.all().delete()
                SaleDiscount.objects.all().delete()
                InventoryBatch.objects.all().delete()
                InventoryTransaction.objects.all().delete()
                FormulationUnitPrice.objects.all().delete()
                MedicineFormulation.objects.all().delete()
                Medicine.objects.all().delete()
                Unit.objects.all().delete()
                UnitConversion.objects.all().delete()
                Category.objects.all().delete()
                PurchaseOrderItem.objects.all().delete()
                PurchaseOrder.objects.all().delete()
                Supplier.objects.all().delete()
                Alert.objects.all().delete()
                User.objects.all().delete()
                Store.objects.all().delete()
                PaymentMethod.objects.all().delete()
                Role.objects.all().delete()
                InventoryTransactionType.objects.all().delete()
                AlertType.objects.all().delete()
                self.stdout.write('Existing data cleared.')
            else:
                # Check if test data already exists (unless --force is used)
                if not options.get('force'):
                    self.check_test_data_status()

            self.stdout.write('Creating comprehensive test data...')

            # Create or get tenant (public schema)
            tenant, created = Tenant.objects.get_or_create(
                schema_name="test_pharmacy",
                defaults={
                    'name': "Test Pharmacy Chain",
                    'is_active': True
                }
            )
            if created:
                self.stdout.write('Created new tenant')
            else:
                self.stdout.write('Using existing tenant')

            # Create or get roles (public schema)
            roles = []
            for code, display_name in [
                ('ADMIN', 'Admin'),
                ('PHARMACIST', 'Pharmacist'),
                ('CASHIER', 'Cashier'),
            ]:
                role, _ = Role.objects.get_or_create(
                    code=code,
                    defaults={'display_name': display_name}
                )
                roles.append(role)

            # Create or get users (public schema, FK to tenant)
            users_data = [
                {
                    'name': 'AdminUser', 
                    'email': 'admin@testpharmacy.com', 
                    'role_code': 'ADMIN',
                    'c_id': os.environ.get('TEST_ADMIN_UUID', '87d8b41f-6cdd-48be-89c7-0d74afcee833')
                },
                {
                    'name': 'Dr.SarahJohnson', 
                    'email': 'sarah@testpharmacy.com', 
                    'role_code': 'PHARMACIST',
                    'c_id': os.environ.get('TEST_PHARMACIST_UUID', '152accd5-9fc3-408d-872f-584c01cd4261')
                },
                {
                    'name': 'MikeChen', 
                    'email': 'mike@testpharmacy.com', 
                    'role_code': 'CASHIER',
                    'c_id': os.environ.get('TEST_CASHIER_UUID', '1ab56fa8-d8b5-465d-b06b-48e1fa0ed9df')
                },
            ]
            users = []
            for user_data in users_data:
                role = Role.objects.get(code=user_data['role_code'])
                
                # Log which UUID is being used (environment or default)
                env_var_name = f"TEST_{user_data['role_code']}_UUID"
                if os.environ.get(env_var_name):
                    self.stdout.write(f"   Using UUID from environment for {user_data['name']}: {user_data['c_id']}")
                else:
                    self.stdout.write(f"   Using default UUID for {user_data['name']}: {user_data['c_id']}")
                
                user = User.objects.create(
                    username=user_data['name'],
                    email=user_data['email'],
                    role=role,
                    tenant=tenant,
                    is_active=True,
                    central_id=user_data['c_id'],
                )
                users.append(user)

            # --- TENANT DATA: Switch to tenant schema for all tenant-specific models ---
            with connection.cursor() as tenant_cursor:
                tenant_cursor.execute(f'SET search_path TO "{tenant.schema_name}"')

                # Create or get subscription plans (tenant schema)
                plans_data = [
                    {
                        'name': "Basic Plan",
                        'tier': "tier1",
                        'price_per_month': Decimal('1.00'),
                        'included_users': 3,
                        'included_stores': 1,
                        'features': {"basic_analytics": True, "single_store": True},
                        'is_active': True
                    },
                    {
                        'name': "Standard Plan",
                        'tier': "tier2",
                        'price_per_month': Decimal('2.00'),
                        'included_users': 5,
                        'included_stores': 3,
                        'features': {"advanced_analytics": True, "multi_store": True, "inventory_alerts": True},
                        'is_active': True
                    },
                    {
                        'name': "Premium Plan",
                        'tier': "tier3",
                        'price_per_month': Decimal('3.00'),
                        'included_users': 10,
                        'included_stores': 5,
                        'features': {"unlimited_users": True, "advanced_analytics": True, "multi_store": True, "priority_support": True},
                        'is_active': True
                    },
                    {
                        'name': "Enterprise Plan",
                        'tier': "tier4",
                        'price_per_month': Decimal('4.00'),
                        'included_users': 25,
                        'included_stores': 10,
                        'features': {"unlimited_users": True, "unlimited_stores": True, "advanced_analytics": True, "priority_support": True, "custom_integrations": True, "white_label": True},
                        'is_active': True
                    }
                ]
                
                plans = []
                for plan_data in plans_data:
                    plan, _ = SubscriptionPlan.objects.get_or_create(
                        name=plan_data['name'],
                        defaults=plan_data
                    )
                    plans.append(plan)
                
                # Use the Premium Plan for the tenant subscription
                plan = plans[2]  # Premium Plan

                # Create or get subscription (tenant schema)
                subscription, _ = TenantSubscription.objects.get_or_create(
                    tenant=tenant,
                    defaults={
                        'plan': plan,
                        'status': 'active',
                        'current_period_start': timezone.now(),
                        'current_period_end': timezone.now() + timedelta(days=365),
                        'users_limit': 10,
                        'stores_limit': 5
                    }
                )

                # Create payment methods (tenant schema)
                payment_methods = []
                for code, display_name in [('cash', 'Cash'), ('mpesa', 'Mpesa'), ('o-till', 'OTill')]:
                    pm, _ = PaymentMethod.objects.get_or_create(
                        code=code,
                        defaults={'display_name': display_name}
                    )
                    payment_methods.append(pm)

                # Create inventory transaction types (tenant schema)
                transaction_types = []
                for code, name, description in [
                    ('PURCHASE', 'Purchase', 'Stock purchase'),
                    ('SALE', 'Sale', 'Stock sold'),
                    ('ADJUSTMENT', 'Adjustment', 'Stock adjustment'),
                ]:
                    tt, _ = InventoryTransactionType.objects.get_or_create(
                        code=code,
                        defaults={'description': description}
                    )
                    transaction_types.append(tt)

                # Create alert types (tenant schema)
                alert_types = []
                for code, name, description in [
                    ('LOW_STOCK', 'Low Stock', 'Low stock alert'),
                    ('EXPIRY', 'Expiry', 'Expiring stock alert'),
                ]:
                    at, _ = AlertType.objects.get_or_create(
                        code=code,
                        defaults={'description': description}
                    )
                    alert_types.append(at)

                # Create stores (tenant schema)
                stores_data = [
                    {
                        'name': 'Main Pharmacy', 
                        'address': '123 Main St, City Center', 
                        'phone': '+1234567890',
                        'store_code': 'MAIN001'
                    },
                    {
                        'name': 'Downtown Branch', 
                        'address': '456 Downtown Ave', 
                        'phone': '+1234567891',
                        'store_code': 'DOWN001'
                    },
                    {
                        'name': 'Community Health Center', 
                        'address': '789 Health Blvd', 
                        'phone': '+1234567892',
                        'store_code': 'COMM001'
                    },
                ]
                stores = []
                for store_data in stores_data:
                    store, _ = Store.objects.get_or_create(
                        store_code=store_data['store_code'],
                        tenant=tenant,
                        defaults={
                            'name': store_data['name'],
                            'address': store_data['address'],
                            'phone': store_data['phone'],
                            'is_active': True
                        }
                    )
                    stores.append(store)

                # Assign users to stores (tenant schema)
                for user in users:
                    for store in stores:
                        user.stores.add(store)

                # Create categories (tenant schema)
                categories_data = [
                    {'name': 'Pain Relief', 'description': 'Medications for pain management', 'color': '#EF4444'},
                    {'name': 'Antibiotics', 'description': 'Medications for bacterial infections', 'color': '#3B82F6'},
                    {'name': 'Cough & Cold', 'description': 'Medications for respiratory symptoms', 'color': '#10B981'},
                    {'name': 'Vitamins & Supplements', 'description': 'Nutritional supplements and vitamins', 'color': '#F59E0B'},
                    {'name': 'Prescription Only', 'description': 'Medications requiring prescription', 'color': '#8B5CF6'},
                    {'name': 'Over the Counter', 'description': 'Non-prescription medications', 'color': '#06B6D4'},
                ]
                categories = []
                for category_data in categories_data:
                    category = Category.objects.create(
                        tenant=tenant,
                        name=category_data['name'],
                        description=category_data['description'],
                        color=category_data['color'],
                        is_active=True
                    )
                    categories.append(category)

                # Create units (tenant schema)
                units_data = [
                    {'name': 'Tablet', 'symbol': 'TAB'},
                    {'name': 'Pack', 'symbol': 'PACK'},
                    {'name': 'Bottle', 'symbol': 'BOTTLE'},
                    {'name': 'Capsule', 'symbol': 'CAP'},
                    {'name': 'Milliliter', 'symbol': 'ML'},
                ]
                units = []
                for unit_data in units_data:
                    unit = Unit.objects.create(
                        tenant=tenant,
                        name=unit_data['name'],
                        symbol=unit_data['symbol']
                    )
                    units.append(unit)

                # Create medicines and formulations with unit pricing and categories (tenant schema)
                medicines_data = [
                    {
                        'name': 'Acetaminophen',
                        'description': 'Pain reliever and fever reducer',
                        'categories': ['Pain Relief', 'Over the Counter'],
                        'formulations': [
                            {
                                'strength': '500mg',
                                'form': 'TABLET',
                                'manufacturer': 'HealthFirst Pharma',
                                'price_per_pack': Decimal('4.50'),
                                'pack_size': 24,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.25')},
                                    {'unit': 'PACK', 'price': Decimal('4.50')}
                                ]
                            },
                            {
                                'strength': '650mg',
                                'form': 'TABLET',
                                'manufacturer': 'ReliefMax Inc',
                                'price_per_pack': Decimal('6.75'),
                                'pack_size': 20,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.40')},
                                    {'unit': 'PACK', 'price': Decimal('6.75')}
                                ]
                            },
                            {
                                'strength': '1000mg',
                                'form': 'TABLET',
                                'manufacturer': 'StrongPain Pharma',
                                'price_per_pack': Decimal('8.99'),
                                'pack_size': 16,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.60')},
                                    {'unit': 'PACK', 'price': Decimal('8.99')}
                                ]
                            }
                        ]
                    },
                    {
                        'name': 'Ibuprofen',
                        'description': 'Anti-inflammatory pain reliever',
                        'categories': ['Pain Relief', 'Over the Counter'],
                        'formulations': [
                            {
                                'strength': '200mg',
                                'form': 'TABLET',
                                'manufacturer': 'PainRelief Corp',
                                'price_per_pack': Decimal('3.99'),
                                'pack_size': 30,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.15')},
                                    {'unit': 'PACK', 'price': Decimal('3.99')}
                                ]
                            },
                            {
                                'strength': '400mg',
                                'form': 'TABLET',
                                'manufacturer': 'StrongPain Pharma',
                                'price_per_pack': Decimal('7.25'),
                                'pack_size': 20,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.40')},
                                    {'unit': 'PACK', 'price': Decimal('7.25')}
                                ]
                            }
                        ]
                    },
                    {
                        'name': 'Amoxicillin',
                        'description': 'Antibiotic for bacterial infections',
                        'categories': ['Antibiotics', 'Prescription Only'],
                        'formulations': [
                            {
                                'strength': '250mg',
                                'form': 'CAPSULE',
                                'manufacturer': 'AntibioTech Ltd',
                                'price_per_pack': Decimal('18.50'),
                                'pack_size': 21,
                                'base_unit': 'CAP',
                                'unit_prices': [
                                    {'unit': 'CAP', 'price': Decimal('1.00')},
                                    {'unit': 'PACK', 'price': Decimal('18.50')}
                                ]
                            }
                        ]
                    },
                    {
                        'name': 'Cough Relief Syrup',
                        'description': 'Cough suppressant syrup',
                        'categories': ['Cough & Cold', 'Over the Counter'],
                        'formulations': [
                            {
                                'strength': '120ml',
                                'form': 'SYRUP',
                                'manufacturer': 'CoughCare Pharma',
                                'price_per_pack': Decimal('8.99'),
                                'pack_size': 1,
                                'base_unit': 'BOTTLE',
                                'unit_prices': [
                                    {'unit': 'BOTTLE', 'price': Decimal('8.99')},
                                    {'unit': 'ML', 'price': Decimal('0.075')}
                                ]
                            }
                        ]
                    },
                    {
                        'name': 'Vitamin C',
                        'description': 'Immune system support supplement',
                        'categories': ['Vitamins & Supplements', 'Over the Counter'],
                        'formulations': [
                            {
                                'strength': '500mg',
                                'form': 'TABLET',
                                'manufacturer': 'NutriHealth Inc',
                                'price_per_pack': Decimal('12.99'),
                                'pack_size': 60,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.25')},
                                    {'unit': 'PACK', 'price': Decimal('12.99')}
                                ]
                            }
                        ]
                    },
                    {
                        'name': 'Paracetamol',
                        'description': 'Pain reliever and fever reducer',
                        'categories': ['Pain Relief', 'Over the Counter'],
                        'formulations': [
                            {
                                'strength': '500mg',
                                'form': 'TABLET',
                                'manufacturer': 'MediCare Ltd',
                                'price_per_pack': Decimal('5.50'),
                                'pack_size': 20,
                                'base_unit': 'TAB',
                                'unit_prices': [
                                    {'unit': 'TAB', 'price': Decimal('0.30')},
                                    {'unit': 'PACK', 'price': Decimal('5.50')}
                                ]
                            }
                        ]
                    }
                ]
                formulations = []
                for medicine_data in medicines_data:
                    medicine = Medicine.objects.create(
                        tenant=tenant,
                        name=medicine_data['name'],
                        description=medicine_data['description']
                    )
                    
                    # Assign categories to medicine
                    for category_name in medicine_data['categories']:
                        category = Category.objects.get(name=category_name)
                        medicine.categories.add(category)
                    
                    for formulation_data in medicine_data['formulations']:
                        base_unit = Unit.objects.get(symbol=formulation_data['base_unit'])
                        formulation = MedicineFormulation.objects.create(
                            medicine=medicine,
                            strength=formulation_data['strength'],
                            form=formulation_data['form'],
                            manufacturer=formulation_data['manufacturer'],
                            price_per_pack=formulation_data['price_per_pack'],
                            pack_size=formulation_data['pack_size'],
                            base_unit=base_unit,  # Explicitly set base unit for system-wide stock tracking
                            is_active=True,
                            is_tax_inclusive=True,
                            tax_rate=Decimal('0.08'),
                            is_prescription_required=random.choice([True, False])
                        )
                        for unit_price_data in formulation_data['unit_prices']:
                            unit = Unit.objects.get(symbol=unit_price_data['unit'])
                            FormulationUnitPrice.objects.create(
                                formulation=formulation,
                                unit=unit,
                                sell_price=unit_price_data['price'],
                                is_active=True
                            )
                        formulations.append(formulation)

                # Create unit conversions (tenant schema)
                for formulation in formulations:
                    # Create conversions based on formulation type and pack size
                    if formulation.base_unit.symbol == 'TAB' and formulation.pack_size > 1:
                        # Tablet formulations: TAB → PACK
                        pack_unit = Unit.objects.get(symbol='PACK')
                        UnitConversion.objects.create(
                            formulation=formulation,
                            from_unit=formulation.base_unit,
                            to_unit=pack_unit,
                            factor=formulation.pack_size
                        )
                    elif formulation.base_unit.symbol == 'CAP' and formulation.pack_size > 1:
                        # Capsule formulations: CAP → PACK
                        pack_unit = Unit.objects.get(symbol='PACK')
                        UnitConversion.objects.create(
                            formulation=formulation,
                            from_unit=formulation.base_unit,
                            to_unit=pack_unit,
                            factor=formulation.pack_size
                        )
                    elif formulation.base_unit.symbol == 'BOTTLE' and formulation.pack_size == 1:
                        # Bottle formulations: BOTTLE → ML (for liquid medications)
                        ml_unit = Unit.objects.get(symbol='ML')
                        # Assuming 1 bottle = 120ml (based on Cough Relief Syrup)
                        ml_per_bottle = 120
                        UnitConversion.objects.create(
                            formulation=formulation,
                            from_unit=formulation.base_unit,
                            to_unit=ml_unit,
                            factor=ml_per_bottle
                        )

                # Create suppliers (tenant schema)
                suppliers_data = [
                    {'name': 'MediSupply Corp', 'contact_person': 'John Smith', 'phone': '+1234567890', 'email': 'john@medisupply.com'},
                    {'name': 'PharmaSource Inc', 'contact_person': 'Mary Johnson', 'phone': '+1234567891', 'email': 'mary@pharmasource.com'},
                ]
                suppliers = []
                for supplier_data in suppliers_data:
                    supplier = Supplier.objects.create(
                        tenant=tenant,
                        name=supplier_data['name'],
                        contact=supplier_data['contact_person'],
                        phone=supplier_data['phone'],
                        email=supplier_data['email']
                    )
                    suppliers.append(supplier)

                # Create purchase orders and batches (tenant schema)
                po_counter = 1
                for i, store in enumerate(stores):
                    for j, formulation in enumerate(formulations):
                        supplier = suppliers[i % len(suppliers)]
                        # Create with explicit order number to avoid conflicts
                        po = PurchaseOrder.objects.create(
                            store=store,
                            supplier=supplier,
                            status='Received',
                            order_number=f"TEST-PO-{po_counter:04d}"
                        )
                        po_counter += 1
                        quantity = random.randint(50, 200)
                        po_item = PurchaseOrderItem.objects.create(
                            purchase_order=po,
                            formulation=formulation,
                            quantity=quantity,
                            unit_cost=formulation.price_per_pack * Decimal('0.6'),
                            total_cost=formulation.price_per_pack * Decimal('0.6') * quantity,
                            expected_delivery=timezone.now().date() + timedelta(days=random.randint(7, 30)),
                            is_received=True
                        )
                        batch = InventoryBatch.objects.create(
                            store=store,
                            formulation=formulation,
                            purchase_order_item=po_item,
                            batch_number=f"BATCH{i+1:03d}{j+1:03d}",
                            expiry_date=timezone.now().date() + timedelta(days=random.randint(180, 730)),
                            quantity=quantity
                        )
                        InventoryTransaction.objects.create(
                            batch=batch,
                            store=store,
                            type=transaction_types[0],  # PURCHASE
                            quantity_delta=quantity,
                            reference_id=f"PO{po.id}",
                            reason="Initial stock purchase"
                        )

                # Create discounts (tenant schema)
                discounts_data = [
                    {
                        'name': 'Bulk Purchase Discount',
                        'description': '10% off for purchases over $50',
                        'discount_type': 'percentage',
                        'value': Decimal('10.00'),
                        'minimum_quantity': 1,
                        'maximum_discount': Decimal('25.00'),
                        'is_active': True
                    },
                    {
                        'name': 'Senior Citizen Discount',
                        'description': '15% off for senior citizens',
                        'discount_type': 'percentage',
                        'value': Decimal('15.00'),
                        'minimum_quantity': 1,
                        'maximum_discount': Decimal('50.00'),
                        'is_active': True
                    },
                    {
                        'name': 'Fixed Amount Discount',
                        'description': '$5 off for purchases over $30',
                        'discount_type': 'fixed',
                        'value': Decimal('5.00'),
                        'minimum_quantity': 1,
                        'maximum_discount': Decimal('5.00'),
                        'is_active': True
                    }
                ]
                discounts = []
                for discount_data in discounts_data:
                    discount = Discount.objects.create(
                        name=discount_data['name'],
                        description=discount_data['description'],
                        discount_type=discount_data['discount_type'],
                        value=discount_data['value'],
                        minimum_quantity=discount_data['minimum_quantity'],
                        maximum_discount=discount_data['maximum_discount'],
                        is_active=discount_data['is_active'],
                        valid_from=timezone.now() - timedelta(days=30),
                        valid_until=timezone.now() + timedelta(days=365)
                    )
                    discounts.append(discount)

                # Create sales with unit pricing and discounts (tenant schema)
                for i in range(20):  # Create 20 sample sales
                    store = random.choice(stores)
                    user = random.choice(users)
                    payment_method = random.choice(payment_methods)
                    sale = Sale.objects.create(
                        store=store,
                        user=user,
                        payment_method=payment_method,
                        amount_tendered=Decimal('0.00'),
                        change=Decimal('0.00'),
                        subtotal_amount=Decimal('0.00'),
                        discount_amount=Decimal('0.00'),
                        total_amount=Decimal('0.00')
                    )
                    num_items = random.randint(1, 3)
                    subtotal = Decimal('0.00')
                    for j in range(num_items):
                        formulation = random.choice(formulations)
                        unit_prices = FormulationUnitPrice.objects.filter(formulation=formulation, is_active=True)
                        if unit_prices.exists():
                            unit_price = random.choice(unit_prices)
                            quantity = random.randint(1, 10)
                            base_quantity = quantity
                            if unit_price.unit.symbol != formulation.base_unit.symbol:
                                if unit_price.unit.symbol == 'PACK' and formulation.base_unit.symbol == 'TAB':
                                    base_quantity = quantity * formulation.pack_size
                                elif unit_price.unit.symbol == 'TAB' and formulation.base_unit.symbol == 'PACK':
                                    base_quantity = quantity // formulation.pack_size
                            sale_item = SaleItem.objects.create(
                                sale=sale,
                                formulation=formulation,
                                unit=unit_price.unit,
                                quantity=quantity,
                                unit_price=unit_price.sell_price,
                                total_price=unit_price.sell_price * quantity,
                                sold_unit=unit_price.unit.symbol,
                                base_quantity=base_quantity
                            )
                            subtotal += sale_item.total_price
                            batches = InventoryBatch.objects.filter(
                                store=store,
                                formulation=formulation,
                                quantity__gt=0
                            ).order_by('expiry_date')
                            if batches.exists():
                                batch = batches.first()
                                batch.quantity = max(0, batch.quantity - base_quantity)
                                batch.save()
                                InventoryTransaction.objects.create(
                                    batch=batch,
                                    store=store,
                                    type=transaction_types[1],  # SALE
                                    quantity_delta=-base_quantity,
                                    reference_id=f"SALE{sale.id}",
                                    reason="Sale transaction"
                                )
                    if random.choice([True, False]) and discounts:
                        discount = random.choice(discounts)
                        discount_amount = Decimal('0.00')
                        if discount.discount_type == 'percentage':
                            discount_amount = min(subtotal * discount.value / 100, discount.maximum_discount)
                        elif discount.discount_type == 'fixed':
                            discount_amount = min(discount.value, subtotal)
                        SaleDiscount.objects.create(
                            sale=sale,
                            discount=discount,
                            amount=discount_amount
                        )
                        sale.discount_amount = discount_amount
                        sale.subtotal_amount = subtotal
                        sale.total_amount = subtotal - discount_amount
                    else:
                        sale.subtotal_amount = subtotal
                        sale.total_amount = subtotal
                    sale.amount_tendered = sale.total_amount + Decimal(str(random.randint(0, 10)))
                    sale.change = sale.amount_tendered - sale.total_amount
                    sale.save()
                    Payment.objects.create(
                        store=store,
                        payment_type='sale',
                        sale=sale,
                        amount=sale.total_amount,
                        payment_method=payment_method,
                        received_by=user,
                        reference=f"PAY{sale.id}",
                        notes="Sale payment"
                    )

                # Create some returns (tenant schema)
                for i in range(5):
                    sale = random.choice(Sale.objects.all())
                    user = random.choice(users)
                    return_obj = Return.objects.create(
                        original_sale=sale,
                        user=user,
                        total_refund=Decimal('0.00')
                    )
                    for sale_item in sale.items.all()[:random.randint(1, len(sale.items.all()))]:
                        return_quantity = random.randint(1, sale_item.quantity)
                        ReturnItem.objects.create(
                            return_record=return_obj,
                            original_sale_item=sale_item,
                            quantity=return_quantity
                        )
                        return_obj.total_refund += sale_item.unit_price * return_quantity
                    return_obj.save()
                    Payment.objects.create(
                        store=sale.store,
                        payment_type='return',
                        return_record=return_obj,
                        amount=return_obj.total_refund,
                        payment_method=sale.payment_method,
                        received_by=user,
                        reference=f"RET{return_obj.id}",
                        notes="Return refund"
                    )

                # Create alerts (tenant schema)
                batches = list(InventoryBatch.objects.all())
                for i in range(10):
                    store = random.choice(stores)
                    alert_type = random.choice(alert_types)
                    if batches:
                        batch = random.choice(batches)
                        Alert.objects.create(
                            store=store,
                            type=alert_type,
                            batch=batch,
                            resolved=random.choice([True, False])
                        )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Test data created successfully!\n'
                        f'- {len(medicines_data)} medicines with {len(formulations)} formulations\n'
                        f'- {len(categories)} categories assigned to medicines\n'
                        f'- {len(units)} units with unit-specific pricing\n'
                        f'- {len(discounts)} discount types\n'
                        f'- {len(stores)} stores\n'
                        f'- {len(users)} users\n'
                        f'- {len(suppliers)} suppliers\n'
                        f'- {len(plans)} subscription plans (Basic, Standard, Premium, Enterprise)\n'
                        f'- {Sale.objects.count()} sales with unit pricing and discounts\n'
                        f'- {Return.objects.count()} returns\n'
                        f'- {Alert.objects.count()} alerts\n'
                        f'- {InventoryBatch.objects.count()} inventory batches\n'
                        f'- {FormulationUnitPrice.objects.count()} unit prices\n'
                        f'- {UnitConversion.objects.count()} unit conversions\n'
                        f'- All formulations have base units set for system-wide stock tracking'
                    )
                ) 