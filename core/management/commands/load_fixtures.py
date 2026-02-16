from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import connection
from django.conf import settings
import os
import glob

class Command(BaseCommand):
    help = 'Load initial fixtures after migrations are completed'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fixture-files',
            nargs='+',
            default=['fixtures/initial_data.json'],
            help='List of fixture files to load (default: fixtures/initial_data.json)'
        )
        parser.add_argument(
            '--fixture-pattern',
            type=str,
            help='Glob pattern to match fixture files (e.g., "fixtures/*.json")'
        )
        parser.add_argument(
            '--skip-migrations',
            action='store_true',
            help='Skip running migrations before loading fixtures'
        )
        parser.add_argument(
            '--tenant-schema',
            type=str,
            help='Load fixtures into a specific tenant schema'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be loaded without actually loading fixtures'
        )

    def handle(self, *args, **options):
        fixture_files = options['fixture_files']
        fixture_pattern = options['fixture_pattern']
        skip_migrations = options['skip_migrations']
        tenant_schema = options['tenant_schema']
        dry_run = options['dry_run']

        # Determine which fixture files to load
        if fixture_pattern:
            fixture_files = glob.glob(fixture_pattern)
            if not fixture_files:
                self.stdout.write(
                    self.style.WARNING(f'No files found matching pattern "{fixture_pattern}"')
                )
                return

        # Validate fixture files exist
        valid_files = []
        for fixture_file in fixture_files:
            if os.path.exists(fixture_file):
                valid_files.append(fixture_file)
            else:
                self.stdout.write(
                    self.style.WARNING(f'Fixture file "{fixture_file}" not found, skipping...')
                )

        if not valid_files:
            self.stdout.write(
                self.style.ERROR('No valid fixture files found to load')
            )
            return

        if dry_run:
            self.stdout.write('DRY RUN - Would load the following fixture files:')
            for fixture_file in valid_files:
                self.stdout.write(f'  - {fixture_file}')
            return

        # Run migrations first (unless skipped)
        if not skip_migrations:
            self.stdout.write('Running migrations...')
            try:
                call_command('migrate', verbosity=1, interactive=False)
                self.stdout.write(
                    self.style.SUCCESS('Migrations completed successfully')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Migration failed: {str(e)}')
                )
                return

        # Load fixtures
        loaded_count = 0
        failed_files = []

        for fixture_file in valid_files:
            self.stdout.write(f'Loading fixtures from "{fixture_file}"...')
            
            try:
                if tenant_schema:
                    # Load fixtures into specific tenant schema
                    with connection.cursor() as cursor:
                        cursor.execute(f'SET search_path TO "{tenant_schema}"')
                        call_command('loaddata', fixture_file, verbosity=1)
                        cursor.execute('SET search_path TO DEFAULT')
                else:
                    # Load fixtures into default schema
                    call_command('loaddata', fixture_file, verbosity=1)
                
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully loaded fixtures from "{fixture_file}"')
                )
                loaded_count += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Failed to load fixtures from "{fixture_file}": {str(e)}')
                )
                failed_files.append(fixture_file)

        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write('FIXTURE LOADING SUMMARY')
        self.stdout.write('='*50)
        self.stdout.write(f'Successfully loaded: {loaded_count} files')
        
        if failed_files:
            self.stdout.write(f'Failed to load: {len(failed_files)} files')
            for failed_file in failed_files:
                self.stdout.write(f'  - {failed_file}')
            self.stdout.write(
                self.style.WARNING('Some fixtures failed to load. Check the errors above.')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('All fixtures loaded successfully!')
            )
