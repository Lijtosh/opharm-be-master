from django.core.management.base import BaseCommand
from django.db import connection
from core.models import Tenant

class Command(BaseCommand):
    help = 'Run migrations for a specific tenant'

    def add_arguments(self, parser):
        parser.add_argument('tenant_id', type=str, help='Tenant UUID')

    def handle(self, *args, **options):
        tenant_id = options['tenant_id']
        
        try:
            tenant = Tenant.objects.get(id=tenant_id)
            
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{tenant.schema_name}"')
                
                from django.core.management import call_command
                call_command('migrate', verbosity=1, interactive=False)
                
            self.stdout.write(
                self.style.SUCCESS(f'Successfully migrated tenant "{tenant.name}"')
            )
        except Tenant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Tenant with ID "{tenant_id}" not found')
            )