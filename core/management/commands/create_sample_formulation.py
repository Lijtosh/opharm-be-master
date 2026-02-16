from django.core.management.base import BaseCommand
from django.db import transaction
from inventory.models import Medicine, MedicineFormulation, Unit, FormulationUnitPrice, UnitConversion
from core.models import Tenant
from decimal import Decimal
import uuid


class Command(BaseCommand):
    help = 'Create sample formulations and unit prices for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant code to create formulations for',
            default='main'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing sample data before creating new ones'
        )

    def handle(self, *args, **options):
        tenant_code = options['tenant']
        clear_existing = options['clear']

        try:
            tenant = Tenant.objects.get(schema_name=tenant_code)
        except Tenant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Tenant with schema_name "{tenant_code}" does not exist')
            )
            return

        self.stdout.write(
            self.style.SUCCESS(f'Creating sample formulations for tenant: {tenant.name}')
        )

        if clear_existing:
            self.stdout.write('Clearing existing sample data...')
            Medicine.objects.filter(tenant=tenant, name__in=[
                'Paracetamol', 'Ibuprofen', 'Amoxicillin'
            ]).delete()
            Unit.objects.filter(tenant=tenant, name__in=[
                'Tablet', 'Pack', 'Bottle', 'Capsule', 'Syrup'
            ]).delete()

        with transaction.atomic():
            # Create Units
            units = self.create_units(tenant)
            
            # Create Medicines and Formulations
            self.create_sample_medicines(tenant, units)

        self.stdout.write(
            self.style.SUCCESS('✅ Sample formulations created successfully!')
        )

    def create_units(self, tenant):
        """Create sample units"""
        units_data = [
            {'name': 'Tablet', 'symbol': 'tab'},
            {'name': 'Pack', 'symbol': 'pack'},
            {'name': 'Bottle', 'symbol': 'bottle'},
            {'name': 'Capsule', 'symbol': 'cap'},
            {'name': 'Syrup', 'symbol': 'syrup'},
            {'name': 'Ampoule', 'symbol': 'amp'},
            {'name': 'Vial', 'symbol': 'vial'},
        ]

        units = {}
        for unit_data in units_data:
            unit, created = Unit.objects.get_or_create(
                tenant=tenant,
                name=unit_data['name'],
                defaults={'symbol': unit_data['symbol']}
            )
            units[unit_data['name']] = unit
            if created:
                self.stdout.write(f'✅ Created unit: {unit.name} ({unit.symbol})')
            else:
                self.stdout.write(f'ℹ️  Unit already exists: {unit.name} ({unit.symbol})')

        return units

    def create_sample_medicines(self, tenant, units):
        """Create sample medicines with formulations and unit prices"""
        
        # Sample medicines data
        medicines_data = [
            {
                'name': 'Paracetamol',
                'description': 'Pain reliever and fever reducer',
                'formulations': [
                    {
                        'strength': '500mg',
                        'form': 'Tablet',
                        'manufacturer': 'ABC Pharmaceuticals',
                        'price_per_pack': '5.99',
                        'pack_size': 20,
                        'base_unit': units['Tablet'],
                        'unit_prices': [
                            {'unit': units['Tablet'], 'sell_price': '0.25'},
                            {'unit': units['Pack'], 'sell_price': '4.50'},
                        ]
                    },
                    {
                        'strength': '1000mg',
                        'form': 'Tablet',
                        'manufacturer': 'ABC Pharmaceuticals',
                        'price_per_pack': '8.99',
                        'pack_size': 12,
                        'base_unit': units['Tablet'],
                        'unit_prices': [
                            {'unit': units['Tablet'], 'sell_price': '0.50'},
                            {'unit': units['Pack'], 'sell_price': '7.50'},
                        ]
                    }
                ]
            },
            {
                'name': 'Ibuprofen',
                'description': 'Anti-inflammatory medication',
                'formulations': [
                    {
                        'strength': '400mg',
                        'form': 'Tablet',
                        'manufacturer': 'HealthFirst Pharma',
                        'price_per_pack': '6.50',
                        'pack_size': 16,
                        'base_unit': units['Tablet'],
                        'unit_prices': [
                            {'unit': units['Tablet'], 'sell_price': '0.30'},
                            {'unit': units['Pack'], 'sell_price': '5.80'},
                        ]
                    }
                ]
            },
            {
                'name': 'Amoxicillin',
                'description': 'Antibiotic medication',
                'formulations': [
                    {
                        'strength': '500mg',
                        'form': 'Capsule',
                        'manufacturer': 'MediCare Labs',
                        'price_per_pack': '12.99',
                        'pack_size': 14,
                        'base_unit': units['Capsule'],
                        'is_prescription_required': True,
                        'unit_prices': [
                            {'unit': units['Capsule'], 'sell_price': '0.75'},
                            {'unit': units['Pack'], 'sell_price': '11.50'},
                        ]
                    },
                    {
                        'strength': '250mg/5ml',
                        'form': 'Syrup',
                        'manufacturer': 'MediCare Labs',
                        'price_per_pack': '8.50',
                        'pack_size': 100,
                        'base_unit': units['Bottle'],
                        'is_prescription_required': True,
                        'unit_prices': [
                            {'unit': units['Bottle'], 'sell_price': '8.50'},
                            {'unit': units['Syrup'], 'sell_price': '0.085'},
                        ]
                    }
                ]
            }
        ]

        for medicine_data in medicines_data:
            # Create Medicine
            medicine, created = Medicine.objects.get_or_create(
                tenant=tenant,
                name=medicine_data['name'],
                defaults={'description': medicine_data['description']}
            )
            
            if created:
                self.stdout.write(f'✅ Created medicine: {medicine.name}')
            else:
                self.stdout.write(f'ℹ️  Medicine already exists: {medicine.name}')

            # Create Formulations
            for formulation_data in medicine_data['formulations']:
                formulation, created = MedicineFormulation.objects.get_or_create(
                    medicine=medicine,
                    strength=formulation_data['strength'],
                    form=formulation_data['form'],
                    manufacturer=formulation_data['manufacturer'],
                    defaults={
                        'price_per_pack': Decimal(formulation_data['price_per_pack']),
                        'pack_size': formulation_data['pack_size'],
                        'base_unit': formulation_data['base_unit'],
                        'is_tax_inclusive': True,
                        'tax_rate': Decimal('0.08'),
                        'is_prescription_required': formulation_data.get('is_prescription_required', False)
                    }
                )

                if created:
                    self.stdout.write(f'  ✅ Created formulation: {formulation.strength} {formulation.form}')
                else:
                    self.stdout.write(f'  ℹ️  Formulation already exists: {formulation.strength} {formulation.form}')

                # Create Unit Prices
                for unit_price_data in formulation_data['unit_prices']:
                    unit_price, created = FormulationUnitPrice.objects.get_or_create(
                        formulation=formulation,
                        unit=unit_price_data['unit'],
                        defaults={
                            'sell_price': Decimal(str(unit_price_data['sell_price'])),
                            'is_active': True
                        }
                    )

                    if created:
                        self.stdout.write(f'    ✅ Created unit price: {unit_price.unit.name} - ${unit_price.sell_price}')
                    else:
                        self.stdout.write(f'    ℹ️  Unit price already exists: {unit_price.unit.name} - ${unit_price.sell_price}')
                
                # Create unit conversions for common units
                if formulation_data.get('create_conversions', True):
                    self.create_unit_conversions(formulation, units)

        self.stdout.write(f'\n📊 Summary:')
        self.stdout.write(f'  - Medicines: {Medicine.objects.filter(tenant=tenant).count()}')
        self.stdout.write(f'  - Formulations: {MedicineFormulation.objects.filter(medicine__tenant=tenant).count()}')
        self.stdout.write(f'  - Unit Prices: {FormulationUnitPrice.objects.filter(formulation__medicine__tenant=tenant).count()}')
        self.stdout.write(f'  - Unit Conversions: {UnitConversion.objects.filter(formulation__medicine__tenant=tenant).count()}')
        self.stdout.write(f'  - Units: {Unit.objects.filter(tenant=tenant).count()}')
    
    def create_unit_conversions(self, formulation, units):
        """Create unit conversions for a formulation"""
        from inventory.models import UnitConversion
        
        # Common conversion patterns
        conversions_to_create = []
        
        # If we have tablet and pack units, create conversions
        if 'Tablet' in units and 'Pack' in units:
            tablet_unit = units['Tablet']
            pack_unit = units['Pack']
            
            # Get pack size from formulation
            pack_size = formulation.pack_size
            
            if pack_size > 0:
                # 1 tablet = 1/pack_size packs
                tablet_to_pack_factor = Decimal('1.0') / Decimal(str(pack_size))
                # 1 pack = pack_size tablets
                pack_to_tablet_factor = Decimal(str(pack_size))
                
                conversions_to_create.extend([
                    (tablet_unit, pack_unit, tablet_to_pack_factor),
                    (pack_unit, tablet_unit, pack_to_tablet_factor)
                ])
        
        # If we have bottle and syrup units, create conversions
        if 'Bottle' in units and 'Syrup' in units:
            bottle_unit = units['Bottle']
            syrup_unit = units['Syrup']
            
            # Assume 100ml per bottle (common for syrups)
            bottle_to_syrup_factor = Decimal('100.0')
            syrup_to_bottle_factor = Decimal('0.01')
            
            conversions_to_create.extend([
                (bottle_unit, syrup_unit, bottle_to_syrup_factor),
                (syrup_unit, bottle_unit, syrup_to_bottle_factor)
            ])
        
        # Create the conversions
        for from_unit, to_unit, factor in conversions_to_create:
            conversion, created = UnitConversion.objects.get_or_create(
                formulation=formulation,
                from_unit=from_unit,
                to_unit=to_unit,
                defaults={'factor': factor}
            )
            
            if created:
                self.stdout.write(f'      ✅ Created conversion: {from_unit.name} → {to_unit.name} (factor: {factor})')
            else:
                self.stdout.write(f'      ℹ️  Conversion already exists: {from_unit.name} → {to_unit.name}') 