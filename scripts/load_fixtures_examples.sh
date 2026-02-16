#!/bin/bash

# Examples of using the load_fixtures management command
# Make sure to activate your virtual environment first

echo "=== Fixture Loading Command Examples ==="
echo ""

# Example 1: Basic usage (runs migrations + loads default fixtures)
echo "1. Basic usage (runs migrations + loads default fixtures):"
echo "python manage.py load_fixtures"
echo ""

# Example 2: Load specific fixture files
echo "2. Load specific fixture files:"
echo "python manage.py load_fixtures --fixture-files fixtures/initial_data.json fixtures/test_data.json"
echo ""

# Example 3: Load fixtures using a pattern
echo "3. Load fixtures using a pattern:"
echo "python manage.py load_fixtures --fixture-pattern \"fixtures/*.json\""
echo ""

# Example 4: Skip migrations (useful for production)
echo "4. Skip migrations (useful for production):"
echo "python manage.py load_fixtures --skip-migrations"
echo ""

# Example 5: Load into specific tenant schema
echo "5. Load into specific tenant schema:"
echo "python manage.py load_fixtures --tenant-schema \"pharmacy_001\" --skip-migrations"
echo ""

# Example 6: Dry run (see what would be loaded)
echo "6. Dry run (see what would be loaded):"
echo "python manage.py load_fixtures --dry-run"
echo ""

# Example 7: Load multiple fixtures with pattern
echo "7. Load multiple fixtures with pattern:"
echo "python manage.py load_fixtures --fixture-pattern \"fixtures/test_*.json\" --skip-migrations"
echo ""

echo "=== Common Use Cases ==="
echo ""

echo "Development setup:"
echo "python manage.py load_fixtures"
echo ""

echo "Production deployment (after migrations):"
echo "python manage.py load_fixtures --skip-migrations"
echo ""

echo "Tenant-specific setup:"
echo "python manage.py load_fixtures --tenant-schema \"tenant_123\" --skip-migrations"
echo ""

echo "Testing (dry run first):"
echo "python manage.py load_fixtures --dry-run"
echo "python manage.py load_fixtures --fixture-pattern \"fixtures/test_*.json\""
echo ""

echo "=== Integration with deployment scripts ==="
echo ""
echo "Example deployment script:"
echo "#!/bin/bash"
echo "python manage.py migrate"
echo "python manage.py load_fixtures --skip-migrations"
echo "python manage.py collectstatic --noinput"
echo "gunicorn backend.wsgi:application"
