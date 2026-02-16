from django.core.management.base import BaseCommand
from django.db import connection
from core.models import Tenant

class Command(BaseCommand):
    help = 'Create a new tenant with dedicated schema'

    def add_arguments(self, parser):
        parser.add_argument('name', type=str, help='Tenant name')
        parser.add_argument('schema_name', type=str, help='Schema name (unique)')

    def handle(self, *args, **options):
        tenant_name = options['name']
        schema_name = options['schema_name']
        
        # Create tenant record
        tenant = Tenant.objects.create(
            name=tenant_name,
            schema_name=schema_name
        )
        
        # Create PostgreSQL schema
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
            cursor.execute(f'SET search_path TO "{schema_name}"')
            
            # Create tables in tenant schema
            from django.core.management import call_command
            call_command('migrate', verbosity=0, interactive=False)
            
            # Load initial data for tenant
            call_command('loaddata', 'fixtures/initial_data.json', verbosity=0)
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created tenant "{tenant_name}" with schema "{schema_name}"')
        )