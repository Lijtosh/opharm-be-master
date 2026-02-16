# Automatic Webhook Key Generation

This document describes the automatic webhook key generation system implemented in the pharmacy backend.

## Overview

The system now automatically generates secure webhook secret keys instead of requiring manual configuration. This improves security by ensuring that webhook keys are cryptographically secure and eliminates the risk of using default or weak keys.

## Features

### 🔐 Automatic Key Generation

- **Secure Generation**: Uses Python's `secrets` module for cryptographically secure random key generation
- **Configurable Length**: Default 64 characters, customizable from 32 to 128 characters
- **Character Set**: Uses alphanumeric characters plus `-` and `_` for URL-safe keys

### 🔄 Key Management

- **Auto-Detection**: Automatically detects if a key is missing or using default value
- **Regeneration**: Ability to regenerate keys when needed
- **Persistence**: Save keys to `.env` file for permanent storage
- **Environment Integration**: Seamlessly integrates with Django settings

### 🛠️ Management Commands

- **Dedicated Key Management**: `manage_webhook_key` command for key operations
- **Enhanced Configuration**: `configure_webhook` command with auto-generation options
- **Key Information**: Display current key status and information

## Usage

### 1. Automatic Key Generation

The system automatically generates a webhook key if none is set or if using the default value:

```python
from core.services import WebhookKeyService

# Get current key (auto-generates if needed)
webhook_key = WebhookKeyService.get_webhook_key()
```

### 2. Manual Key Management

#### Generate a New Key

```bash
# Generate a new 64-character key
python manage.py manage_webhook_key --generate

# Generate a custom length key
python manage.py manage_webhook_key --generate --length 128

# Generate and save to .env file
python manage.py manage_webhook_key --generate --save-to-env
```

#### Regenerate Existing Key

```bash
# Regenerate the current key
python manage.py manage_webhook_key --regenerate

# Regenerate with custom length and save
python manage.py manage_webhook_key --regenerate --length 96 --save-to-env
```

#### View Key Information

```bash
# Show current key information
python manage.py manage_webhook_key --show

# Just run the command (shows info by default)
python manage.py manage_webhook_key
```

### 3. Webhook Configuration with Auto-Generation

#### Configure Webhook with Auto-Generated Key

```bash
# Configure webhook with auto-generated key
python manage.py configure_webhook \
    --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
    --auto-generate-key \
    --save-key-to-env \
    --test
```

#### Configure with Custom Key Length

```bash
# Configure with custom key length
python manage.py configure_webhook \
    --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
    --auto-generate-key \
    --key-length 128 \
    --save-key-to-env
```

## API Reference

### WebhookKeyService

#### `generate_webhook_key(length=64)`

Generate a secure random webhook key.

**Parameters:**

- `length` (int): Length of the key (default: 64)

**Returns:**

- `str`: Secure random webhook key

#### `get_webhook_key()`

Get the current webhook key from environment or generate a new one.

**Returns:**

- `str`: Current webhook key

#### `regenerate_webhook_key()`

Regenerate the webhook key and update environment.

**Returns:**

- `str`: New webhook key

#### `save_webhook_key_to_file(key, file_path=None)`

Save webhook key to a file for persistence.

**Parameters:**

- `key` (str): Webhook key to save
- `file_path` (str): Path to save the key (optional, defaults to `.env`)

**Returns:**

- `bool`: True if saved successfully

#### `get_webhook_key_info()`

Get information about the current webhook key.

**Returns:**

- `dict`: Information about the webhook key

## Security Features

### 🔒 Cryptographically Secure

- Uses Python's `secrets` module for secure random generation
- Generates keys with high entropy
- URL-safe character set for webhook compatibility

### 🛡️ Environment Integration

- Automatically integrates with Django settings
- Supports `.env` file persistence
- Environment variable fallback

### 🔍 Key Validation

- Detects default/weak keys
- Provides key information and status
- Warns about security issues

## Configuration

### Environment Variables

The system respects the following environment variables:

```bash
# Manual webhook key (optional - auto-generated if not set)
WEBHOOK_SECRET_KEY=your-custom-key

# Django settings integration
WEBHOOK_SECRET_KEY=auto-generated-key
```

### Settings Integration

The webhook key is automatically integrated with Django settings:

```python
# backend/settings.py
WEBHOOK_SECRET_KEY = os.environ.get('WEBHOOK_SECRET_KEY', 'your-webhook-secret-key')
```

## Testing

### Run Test Script

```bash
# Test the webhook key generation functionality
python test_webhook_key_generation.py
```

### Manual Testing

```bash
# Test key generation
python manage.py manage_webhook_key --generate --save-to-env

# Test webhook configuration
python manage.py configure_webhook \
    --webhook-url "https://example.com/webhook" \
    --auto-generate-key \
    --test
```

## Best Practices

### 🔐 Key Security

1. **Use Auto-Generation**: Let the system generate keys automatically
2. **Regular Rotation**: Regenerate keys periodically for security
3. **Secure Storage**: Save keys to `.env` file for persistence
4. **Environment Isolation**: Use different keys for different environments

### 🛠️ Management

1. **Monitor Key Status**: Regularly check key information
2. **Backup Keys**: Keep secure backups of webhook keys
3. **Access Control**: Limit access to key management commands
4. **Logging**: Monitor key generation and usage

### 🔄 Integration

1. **Webhook Configuration**: Use auto-generation with webhook setup
2. **Testing**: Test webhook endpoints after key changes
3. **Documentation**: Document key management procedures
4. **Monitoring**: Monitor webhook delivery and signature verification

## Troubleshooting

### Common Issues

#### Key Not Generated

```bash
# Check if key exists
python manage.py manage_webhook_key --show

# Force generation
python manage.py manage_webhook_key --generate
```

#### Key Not Saved

```bash
# Check file permissions
ls -la .env

# Save manually
python manage.py manage_webhook_key --save-to-env
```

#### Webhook Verification Fails

```bash
# Regenerate key
python manage.py manage_webhook_key --regenerate

# Reconfigure webhook
python manage.py configure_webhook \
    --webhook-url "your-webhook-url" \
    --regenerate-key \
    --test
```

### Debug Information

Enable debug logging to see key generation details:

```python
import logging
logging.getLogger('core.services').setLevel(logging.DEBUG)
```

## Migration Guide

### From Manual Keys

If you're currently using manually configured webhook keys:

1. **Backup Current Key**: Save your current key securely
2. **Generate New Key**: Use auto-generation for better security
3. **Update Configuration**: Reconfigure webhooks with new key
4. **Test Integration**: Verify webhook functionality
5. **Update Documentation**: Update any documentation with new procedures

### From Default Keys

If you're using the default webhook key:

1. **Generate Secure Key**: Use auto-generation immediately
2. **Save to Environment**: Persist the new key
3. **Update Webhooks**: Reconfigure all webhook endpoints
4. **Verify Security**: Test webhook signature verification

## Future Enhancements

### Planned Features

- **Database Storage**: Store keys in database for multi-instance deployments
- **Key Rotation**: Automated key rotation schedules
- **Audit Logging**: Comprehensive audit trail for key operations
- **API Endpoints**: REST API for key management
- **Encryption**: Encrypt stored keys for additional security

### Integration Opportunities

- **Secrets Management**: Integration with external secrets managers
- **Kubernetes**: Integration with Kubernetes secrets
- **Cloud Providers**: Integration with cloud provider secret services
- **Monitoring**: Integration with monitoring and alerting systems
