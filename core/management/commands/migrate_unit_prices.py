from django.core.management.base import BaseCommand
from inventory.models import MedicineFormulation, FormulationUnitPrice, Unit
from core.models import Tenant
from decimal import Decimal


class Command(BaseCommand):
    help = 'Migrate existing formulation prices to unit-specific pricing'

    def handle(self, *args, **options):
        self.stdout.write('Starting unit price migration...')
        
        # Get the first tenant (assuming single tenant for now)
        try:
            tenant = Tenant.objects.first()
            if not tenant:
                self.stdout.write(self.style.ERROR('No tenant found. Please create a tenant first.'))
                return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error getting tenant: {e}'))
            return
        
        # Get or create default units
        tablet_unit, created = Unit.objects.get_or_create(
            symbol='TAB',
            tenant=tenant,
            defaults={'name': 'Tablet'}
        )
        if created:
            self.stdout.write(f'Created tablet unit: {tablet_unit.name}')
        
        pack_unit, created = Unit.objects.get_or_create(
            symbol='PACK',
            tenant=tenant,
            defaults={'name': 'Pack'}
        )
        if created:
            self.stdout.write(f'Created pack unit: {pack_unit.name}')
        
        # Migrate existing formulations
        formulations = MedicineFormulation.objects.all()
        migrated_count = 0
        
        for formulation in formulations:
            # Set base unit to pack if not set
            if not formulation.base_unit:
                formulation.base_unit = pack_unit
                formulation.save()
                self.stdout.write(f'Set base unit for {formulation.medicine.name} {formulation.strength}')
            
            # Create pack price from existing price_per_pack
            pack_price, created = FormulationUnitPrice.objects.get_or_create(
                formulation=formulation,
                unit=pack_unit,
                defaults={
                    'sell_price': formulation.price_per_pack,
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'Created pack price for {formulation.medicine.name} {formulation.strength}: ${pack_price.sell_price}')
                migrated_count += 1
            
            # Create tablet price (calculate from pack price)
            if formulation.pack_size > 0:
                tablet_price_value = formulation.price_per_pack / formulation.pack_size
                tablet_price, created = FormulationUnitPrice.objects.get_or_create(
                    formulation=formulation,
                    unit=tablet_unit,
                    defaults={
                        'sell_price': tablet_price_value,
                        'is_active': True
                    }
                )
                if created:
                    self.stdout.write(f'Created tablet price for {formulation.medicine.name} {formulation.strength}: ${tablet_price.sell_price}')
                    migrated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Migration completed! {migrated_count} unit prices created.'
            )
        ) 