# Fixture Loading Management Command

This document describes the `load_fixtures` management command that allows you to load initial data fixtures after migrations are completed.

## Overview

The `load_fixtures` command is designed to:

- Run migrations automatically before loading fixtures
- Load one or multiple fixture files
- Support tenant-specific schema loading
- Provide detailed feedback and error handling
- Support dry-run mode for testing

## Basic Usage

### Load default fixtures

```bash
python manage.py load_fixtures
```

This will:

1. Run all pending migrations
2. Load `fixtures/initial_data.json`

### Load specific fixture files

```bash
python manage.py load_fixtures --fixture-files fixtures/initial_data.json fixtures/test_data.json
```

### Load fixtures using a pattern

```bash
python manage.py load_fixtures --fixture-pattern "fixtures/*.json"
```

### Load fixtures into a specific tenant schema

```bash
python manage.py load_fixtures --tenant-schema "tenant_123"
```

### Skip migrations

```bash
python manage.py load_fixtures --skip-migrations
```

### Dry run (see what would be loaded)

```bash
python manage.py load_fixtures --dry-run
```

## Command Options

| Option              | Description                               | Default                          |
| ------------------- | ----------------------------------------- | -------------------------------- |
| `--fixture-files`   | List of fixture files to load             | `['fixtures/initial_data.json']` |
| `--fixture-pattern` | Glob pattern to match fixture files       | None                             |
| `--skip-migrations` | Skip running migrations before loading    | False                            |
| `--tenant-schema`   | Load fixtures into specific tenant schema | None                             |
| `--dry-run`         | Show what would be loaded without loading | False                            |

## Examples

### Development Setup

```bash
# Load initial data for development
python manage.py load_fixtures

# Load multiple fixture files
python manage.py load_fixtures --fixture-files fixtures/initial_data.json fixtures/dev_data.json
```

### Production Deployment

```bash
# Load fixtures after deployment (migrations already run)
python manage.py load_fixtures --skip-migrations

# Load fixtures for specific tenant
python manage.py load_fixtures --tenant-schema "pharmacy_001" --skip-migrations
```

### Testing

```bash
# See what fixtures would be loaded
python manage.py load_fixtures --dry-run

# Load test data
python manage.py load_fixtures --fixture-pattern "fixtures/test_*.json"
```

## Fixture File Format

Fixtures should be in Django's standard JSON format:

```json
[
  {
    "model": "app.model",
    "pk": "primary_key",
    "fields": {
      "field1": "value1",
      "field2": "value2"
    }
  }
]
```

## Error Handling

The command provides detailed error reporting:

- Shows which files were successfully loaded
- Lists any files that failed to load
- Provides specific error messages for debugging
- Continues loading other files even if one fails

## Integration with Other Commands

This command can be integrated with other deployment scripts:

```bash
#!/bin/bash
# Deployment script example
python manage.py migrate
python manage.py load_fixtures --skip-migrations
python manage.py collectstatic --noinput
```

## Notes

- The command automatically runs migrations unless `--skip-migrations` is specified
- When using `--tenant-schema`, the command temporarily switches to that schema for loading
- The command validates that fixture files exist before attempting to load them
- All operations are wrapped in proper error handling with informative messages
