# Redis Password Implementation Guide

This document explains how Redis password authentication has been implemented in the pharmacy backend system.

## Overview

Redis password authentication has been added to secure Redis connections for:

- Celery broker and result backend
- Django cache backend
- WebSocket channel layers
- Session storage

## Configuration

### Environment Variables

Add the following variables to your `.env` file:

```bash
# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=your_secure_redis_password_here
REDIS_DB=0

# Redis URLs with password (for Celery and Django)
REDIS_URL=redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}/${REDIS_DB}
CELERY_BROKER_URL=${REDIS_URL}
CELERY_RESULT_BACKEND=${REDIS_URL}

# Redis Cache Configuration
REDIS_CACHE_DB=1
REDIS_CACHE_URL=redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}/${REDIS_CACHE_DB}

# Redis Channel Layer Configuration (for WebSockets)
REDIS_CHANNEL_LAYER_DB=2
REDIS_CHANNEL_LAYER_URL=redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}/${REDIS_CHANNEL_LAYER_DB}
```

### Django Settings

The Redis password configuration has been implemented in:

1. **`backend/settings.py`** - Main settings file
2. **`backend/settings/docker.py`** - Docker-specific settings

Key changes:

- Redis password environment variable support
- Dynamic Redis URL generation with password
- Channel layers configuration with password
- Cache configuration with password

### Docker Configuration

#### Docker Compose

The `docker-compose.yml` file has been updated to:

1. **Redis Service**:

   - Start Redis with password protection: `redis-server --requirepass ${REDIS_PASSWORD}`
   - Health check with password authentication
   - Environment variable for password

2. **Application Services**:
   - Pass Redis password to all services (pharmacy_be, celery_worker, celery_beat)
   - Environment variable configuration

#### Start Scripts

The `start_asgi.sh` script has been updated to:

- Include Redis password environment variable
- Test Redis connection with password authentication
- Provide feedback on connection status

#### Dockerfile

The `Dockerfile` has been updated to:

- Include Redis password environment variable in embedded scripts
- Add Redis connection testing with password authentication
- Support both ASGI and WSGI startup scripts with Redis password
- Provide health checks for Redis with password authentication

## Implementation Details

### Redis URL Generation

The system dynamically generates Redis URLs based on whether a password is provided:

```python
# Build Redis URLs with password if provided
if REDIS_PASSWORD:
    REDIS_URL = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}'
else:
    REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'
```

### Channel Layers Configuration

WebSocket channel layers are configured to use password authentication:

```python
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [{
                'host': REDIS_HOST,
                'port': REDIS_PORT,
                'password': REDIS_PASSWORD,
            }] if REDIS_PASSWORD else [(REDIS_HOST, REDIS_PORT)],
        },
    },
}
```

### Celery Configuration

Celery broker and result backend URLs include password authentication:

```python
CELERY_BROKER_URL = f'{REDIS_URL}/0'
CELERY_RESULT_BACKEND = f'{REDIS_URL}/0'
```

### Cache Configuration

Django cache backend uses Redis with password:

```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': f'{REDIS_URL}/1',
    }
}
```

## Testing

### Test Script

A test script `test_redis_password.py` has been created to verify Redis password configuration:

```bash
# Run the test script
python test_redis_password.py
```

The test script verifies:

- Basic Redis connection with password
- Celery Redis URL format
- Read/write operations
- Authentication success/failure

### Manual Testing

1. **Start Redis with password**:

   ```bash
   redis-server --requirepass your_password
   ```

2. **Test connection**:

   ```bash
   redis-cli -a your_password ping
   ```

3. **Test Django application**:

   ```bash
   python manage.py runserver
   ```

4. **Test Celery**:
   ```bash
   celery -A backend worker --loglevel=info
   ```

## Security Considerations

### Password Strength

- Use strong, unique passwords for Redis
- Avoid default or common passwords
- Consider using password managers for secure storage

### Environment Variables

- Never commit `.env` files to version control
- Use different passwords for different environments
- Rotate passwords regularly

### Network Security

- Restrict Redis access to trusted networks
- Use firewall rules to limit access
- Consider using Redis SSL/TLS for additional security

## Troubleshooting

### Common Issues

1. **Authentication Error**:

   - Verify Redis password is correct
   - Check environment variable is set
   - Ensure Redis is started with password protection

2. **Connection Refused**:

   - Check Redis is running
   - Verify host and port configuration
   - Check firewall settings

3. **Channel Layer Errors**:
   - Verify channels_redis package is installed
   - Check channel layer configuration
   - Ensure Redis database is accessible

### Debug Commands

```bash
# Check Redis status
redis-cli -a your_password ping

# Check Redis configuration
redis-cli -a your_password config get requirepass

# Monitor Redis connections
redis-cli -a your_password monitor

# Check Django settings
python manage.py shell -c "from django.conf import settings; print(settings.CHANNEL_LAYERS)"
```

## Migration Guide

### From No Password to Password

1. **Update environment variables**:

   ```bash
   REDIS_PASSWORD=your_new_password
   ```

2. **Restart Redis with password**:

   ```bash
   redis-server --requirepass your_new_password
   ```

3. **Update application configuration**:

   - Ensure all services use the new password
   - Update Docker Compose if using containers

4. **Test all components**:
   - Django application
   - Celery workers
   - WebSocket connections
   - Cache operations

### From Password to No Password

1. **Remove password from environment**:

   ```bash
   unset REDIS_PASSWORD
   ```

2. **Restart Redis without password**:

   ```bash
   redis-server
   ```

3. **Update application configuration**:
   - Remove password from all services
   - Update Docker Compose configuration

## Best Practices

1. **Use strong passwords**: Minimum 12 characters with mixed case, numbers, and symbols
2. **Environment separation**: Use different passwords for development, staging, and production
3. **Regular rotation**: Change Redis passwords periodically
4. **Monitoring**: Monitor Redis access logs for suspicious activity
5. **Backup**: Ensure Redis data is backed up regularly
6. **Documentation**: Keep password management procedures documented

## Support

For issues related to Redis password implementation:

1. Check the troubleshooting section above
2. Review Redis logs for error messages
3. Test with the provided test script
4. Verify environment variable configuration
5. Check Django and Celery logs for connection errors
