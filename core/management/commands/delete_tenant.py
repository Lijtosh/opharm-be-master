from django.core.management.base import BaseCommand
from django.db import connection
from core.models import Tenant

class Command(BaseCommand):
    help = 'Delete a tenant and its schema'

    def add_arguments(self, parser):
        parser.add_argument('tenant_id', type=str, help='Tenant UUID')
        parser.add_argument('--confirm', action='store_true', help='Confirm deletion')

    def handle(self, *args, **options):
        tenant_id = options['tenant_id']
        
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING('Use --confirm flag to actually delete the tenant')
            )
            return
        
        try:
            tenant = Tenant.objects.get(id=tenant_id)
            schema_name = tenant.schema_name
            
            # Drop PostgreSQL schema
            with connection.cursor() as cursor:
                cursor.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
            
            # Delete tenant record
            tenant.delete()
            
            self.stdout.write(
                self.style.SUCCESS(f'Successfully deleted tenant "{tenant.name}" and schema "{schema_name}"')
            )
        except Tenant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Tenant with ID "{tenant_id}" not found')
            )