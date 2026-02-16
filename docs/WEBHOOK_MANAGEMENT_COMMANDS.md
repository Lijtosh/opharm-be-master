# Webhook Management Commands

This document describes the Django management commands for configuring and managing webhooks with the external payment service.

## Overview

For security reasons, webhook configuration is handled via Django management commands rather than API endpoints. These commands should only be run by system administrators with server access.

## Available Commands

### 1. `configure_webhook`

Configure webhook settings with the external payment service.

#### Usage

```bash
python manage.py configure_webhook --webhook-url <URL> [OPTIONS]
```

#### Required Arguments

- `--webhook-url`: The URL where the external service should send webhook notifications

#### Optional Arguments

- `--webhook-secret`: Secret key for webhook signature verification
- `--enable`: Enable webhooks (default: True)
- `--disable`: Disable webhooks
- `--test`: Test webhook configuration after setting it up

#### Examples

**Basic Configuration:**

```bash
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --webhook-secret "your-super-secret-webhook-key"
```

**Configure and Test:**

```bash
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --webhook-secret "your-super-secret-webhook-key" \
  --test
```

**Disable Webhooks:**

```bash
python manage.py configure_webhook \
  --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
  --disable
```

#### Expected Output

```
Configuring webhook with external payment service...
Webhook URL: https://your-domain.com/api/v1/payment-webhooks/receive_webhook/
Webhook enabled: True
Webhook secret: [CONFIGURED]
✓ Webhook configuration updated successfully!

Webhook Settings:
  webhook_url: https://your-domain.com/api/v1/payment-webhooks/receive_webhook/
  webhook_enabled: True
  timeout: 30
  max_retries: 3
  retry_delay: 5
```

---

### 2. `webhook_status`

Get webhook status and settings from the external payment service.

#### Usage

```bash
python manage.py webhook_status [OPTIONS]
```

#### Optional Arguments

- `--detailed`: Show detailed webhook information

#### Examples

**Basic Status:**

```bash
python manage.py webhook_status
```

**Detailed Status:**

```bash
python manage.py webhook_status --detailed
```

#### Expected Output

```
Getting webhook status from external payment service...

==================================================
WEBHOOK STATUS
==================================================
Status: active
Enabled: True
Health: healthy
URL: https://your-domain.com/api/v1/payment-webhooks/receive_webhook/
Last Test: 2024-01-15T10:30:00Z

------------------------------
DETAILED SETTINGS
------------------------------
webhook_url: https://your-domain.com/api/v1/payment-webhooks/receive_webhook/
webhook_enabled: True
timeout: 30
max_retries: 3
retry_delay: 5
webhook_secret: [HIDDEN]
```

---

### 3. `test_webhook`

Test webhook configuration with the external payment service.

#### Usage

```bash
python manage.py test_webhook [OPTIONS]
```

#### Optional Arguments

- `--verbose`: Show verbose output including request/response details

#### Examples

**Basic Test:**

```bash
python manage.py test_webhook
```

**Verbose Test:**

```bash
python manage.py test_webhook --verbose
```

#### Expected Output

```
Testing webhook configuration with external payment service...

==================================================
WEBHOOK TEST RESULTS
==================================================
✓ Webhook test PASSED!
Webhook URL: https://your-domain.com/api/v1/payment-webhooks/receive_webhook/
Status Code: 200
Response: OK

------------------------------
HEALTH CHECK
------------------------------
✓ Webhook endpoint is responding correctly

------------------------------
RECOMMENDATIONS
------------------------------
✓ Webhook configuration is working correctly
✓ External payment service can reach your webhook endpoint
✓ Ready to receive payment notifications
```

## Setup Workflow

### Initial Setup

1. **Configure the webhook URL:**

   ```bash
   python manage.py configure_webhook \
     --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
     --webhook-secret "your-super-secret-webhook-key"
   ```

2. **Test the configuration:**

   ```bash
   python manage.py test_webhook --verbose
   ```

3. **Verify status:**
   ```bash
   python manage.py webhook_status --detailed
   ```

### Regular Maintenance

**Check webhook health:**

```bash
python manage.py webhook_status
```

**Test webhook connectivity:**

```bash
python manage.py test_webhook
```

### Troubleshooting

**If webhook tests fail:**

1. **Check webhook endpoint accessibility:**

   ```bash
   curl -X GET "https://your-domain.com/api/v1/payment-webhooks/test/"
   ```

2. **Verify webhook status:**

   ```bash
   python manage.py webhook_status --detailed
   ```

3. **Test with verbose output:**

   ```bash
   python manage.py test_webhook --verbose
   ```

4. **Reconfigure if needed:**
   ```bash
   python manage.py configure_webhook \
     --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
     --webhook-secret "your-super-secret-webhook-key" \
     --test
   ```

## Security Considerations

### Command Access

- These commands should only be run by system administrators
- Commands require server access and cannot be executed via API
- Webhook secrets are never displayed in plain text (shown as [HIDDEN])

### Best Practices

1. **Use strong webhook secrets:**

   ```bash
   # Generate a strong secret
   openssl rand -hex 32
   ```

2. **Use HTTPS URLs only:**

   ```bash
   # Good
   --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/"

   # Bad
   --webhook-url "http://your-domain.com/api/v1/payment-webhooks/receive_webhook/"
   ```

3. **Test after configuration:**

   ```bash
   python manage.py configure_webhook \
     --webhook-url "https://your-domain.com/api/v1/payment-webhooks/receive_webhook/" \
     --webhook-secret "$(openssl rand -hex 32)" \
     --test
   ```

4. **Regular health checks:**
   ```bash
   # Add to cron for regular monitoring
   0 */6 * * * /path/to/venv/bin/python /path/to/manage.py webhook_status
   ```

## Environment Variables

Make sure your webhook secret is also configured in your environment:

```bash
# In your .env file
WEBHOOK_SECRET_KEY=your-super-secret-webhook-key
```

## Error Handling

### Common Errors

**Payment service not accessible:**

```
CommandError: Payment service error: Payment service communication failed: Connection refused
```

**Solution:** Check that `SUBSCRIPTION_PAYMENT_SERVICE_URL` is correct and the service is running.

**Invalid webhook URL:**

```
CommandError: Payment service error: Invalid webhook URL format
```

**Solution:** Ensure the webhook URL is properly formatted and uses HTTPS.

**Webhook test failed:**

```
✗ Webhook test FAILED!
Error: Connection timeout
```

**Solution:** Check firewall settings and ensure your webhook endpoint is accessible from the internet.

## Integration with External Service

The management commands communicate with the external payment service endpoints:

- `POST /api/platform-webhooks/configure/` - Configure webhook settings
- `GET /api/platform-webhooks/settings/` - Get webhook settings
- `POST /api/platform-webhooks/test/` - Test webhook configuration
- `GET /api/platform-webhooks/status/` - Get webhook status

## Monitoring

### Health Monitoring

Set up regular monitoring using cron jobs:

```bash
# Check webhook status every 6 hours
0 */6 * * * /path/to/venv/bin/python /path/to/manage.py webhook_status >> /var/log/webhook_status.log 2>&1

# Test webhook daily
0 2 * * * /path/to/venv/bin/python /path/to/manage.py test_webhook >> /var/log/webhook_test.log 2>&1
```

### Log Analysis

Monitor the logs for webhook health:

```bash
# Check recent webhook status
tail -f /var/log/webhook_status.log

# Check webhook test results
tail -f /var/log/webhook_test.log
```

## Support

For issues with webhook management commands:

1. Check the external payment service is running on the configured URL
2. Verify network connectivity between services
3. Check webhook endpoint accessibility from external networks
4. Review Django logs for detailed error messages
5. Use `--verbose` flags for detailed troubleshooting output

---

_This document covers the complete webhook management command system for secure webhook configuration with the external payment service._
