# Payment Gateway Credentials Setup Guide

## 🎯 **Overview**

This guide helps you set up the payment gateway credentials for the CheckoutSessionService integration.

## 📁 **Files Created**

### 1. **`.env`** - Environment Variables File

- **Status**: ✅ Created with placeholder values
- **Purpose**: Stores all payment gateway credentials and configuration
- **Security**: Should never be committed to version control

### 2. **`env_template.txt`** - Template File

- **Status**: ✅ Created
- **Purpose**: Template for creating new .env files
- **Security**: Safe to commit to version control

### 3. **`update_credentials.py`** - Credential Update Script

- **Status**: ✅ Created
- **Purpose**: Interactive script to update credentials
- **Usage**: `python update_credentials.py`

## 🔐 **Required Credentials**

When you register with the payment gateway service, you will receive:

```bash
# OAuth Client Credentials
CLIENT_ID=client_1234567890abcdef
CLIENT_SECRET=secret_abcdef1234567890

# Payment Gateway Service URL
PAYMENT_GATEWAY_URL=https://api.payment-gateway.com

# Webhook Secret Key (shown only once during registration)
WEBHOOK_SECRET_KEY=whsec_1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef
```

## 🚀 **Setup Instructions**

### **Step 1: Verify .env File**

```bash
# Check if .env file exists
ls -la .env

# View current credentials (placeholder values)
python update_credentials.py show
```

### **Step 2: Update Credentials (When Received)**

```bash
# Interactive update
python update_credentials.py

# Or manually edit .env file
nano .env
```

### **Step 3: Verify Credentials**

```bash
# Test the CheckoutSessionService with new credentials
python test_checkout_session_service.py
```

## 📋 **Environment Variables Reference**

### **Payment Gateway Credentials**

```bash
# OAuth Client Credentials (provided by payment gateway service)
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here

# Payment Gateway Service URL (provided by payment gateway service)
PAYMENT_GATEWAY_URL=https://payment-gateway.com

# Webhook Secret Key (provided by payment gateway service)
WEBHOOK_SECRET_KEY=your_webhook_secret_key_here
```

### **Django Settings**

```bash
# Django Secret Key
SECRET_KEY=your-django-secret-key-here

# Debug Mode
DEBUG=True

# Allowed Hosts
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
DATABASE_URL=sqlite:///db.sqlite3
```

### **Payment Gateway Integration Settings**

```bash
# Webhook URL for your microservice
WEBHOOK_URL=https://your-service.com/webhooks/payments

# Payment Gateway API Version
PAYMENT_GATEWAY_API_VERSION=v1

# Payment Gateway OAuth Scopes
PAYMENT_GATEWAY_SCOPES=read_payments write_payments
```

### **Security Settings**

```bash
# CORS Settings
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# SSL/TLS Settings
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
```

### **Development Settings**

```bash
# Development Server Port
PORT=8001

# Static Files
STATIC_URL=/static/
STATIC_ROOT=staticfiles/

# Media Files
MEDIA_URL=/media/
MEDIA_ROOT=media/
```

## 🔧 **Using the Update Script**

### **Interactive Update**

```bash
python update_credentials.py
```

**Example Output:**

```
🔐 Payment Gateway Credentials Update Tool
==================================================
📝 Please enter the credentials provided by the payment gateway service:

Enter CLIENT_ID: client_1234567890abcdef
Enter CLIENT_SECRET: secret_abcdef1234567890
Enter PAYMENT_GATEWAY_URL: https://api.payment-gateway.com
Enter WEBHOOK_SECRET_KEY: whsec_1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef

✅ Credentials updated successfully!

📋 Updated credentials:
   CLIENT_ID: client_1234567890abcdef
   CLIENT_SECRET: ****************
   PAYMENT_GATEWAY_URL: https://api.payment-gateway.com
   WEBHOOK_SECRET_KEY: ************************************************

🔧 Next steps:
   1. Test the credentials with: python test_checkout_session_service.py
   2. Implement API endpoints
   3. Deploy your microservice
```

### **View Current Credentials**

```bash
python update_credentials.py show
```

**Example Output:**

```
📋 Current credentials in .env file:
========================================
   CLIENT_ID: client_1234567890abcdef
   CLIENT_SECRET: ****************
   PAYMENT_GATEWAY_URL: https://api.payment-gateway.com
   WEBHOOK_SECRET_KEY: ************************************************
```

## 🛡️ **Security Best Practices**

### **1. Never Commit .env File**

```bash
# Ensure .env is in .gitignore
echo ".env" >> .gitignore
```

### **2. Use Strong Credentials**

- Use the exact credentials provided by the payment gateway service
- Never modify or generate your own credentials
- Keep credentials secure and never share them

### **3. Environment-Specific Configuration**

```bash
# Development
DEBUG=True
SECURE_SSL_REDIRECT=False

# Production
DEBUG=False
SECURE_SSL_REDIRECT=True
```

### **4. Regular Credential Rotation**

- Monitor for credential expiration
- Update credentials when provided by payment gateway service
- Test credentials after updates

## 🧪 **Testing Credentials**

### **Test CheckoutSessionService**

```bash
# Run the test script
python test_checkout_session_service.py
```

### **Expected Test Results**

```
✅ CheckoutSessionService tests completed!

📋 Summary:
   - ✅ Core methods implemented
   - ✅ Validation working
   - ✅ External gateway integration ready
   - ✅ Payment processing with credentials
```

### **Test OAuth Authentication**

```bash
# Test OAuth token retrieval
python -c "
import os
import requests
from dotenv import load_dotenv

load_dotenv()

client_id = os.getenv('CLIENT_ID')
client_secret = os.getenv('CLIENT_SECRET')
gateway_url = os.getenv('PAYMENT_GATEWAY_URL')

if all([client_id, client_secret, gateway_url]):
    response = requests.post(f'{gateway_url}/o/token/', {
        'grant_type': 'client_credentials',
        'client_id': client_id,
        'client_secret': client_secret,
        'scope': 'read_payments write_payments'
    })
    print(f'OAuth Status: {response.status_code}')
    if response.status_code == 200:
        print('✅ OAuth authentication successful')
    else:
        print('❌ OAuth authentication failed')
else:
    print('❌ Credentials not configured')
"
```

## 🚨 **Troubleshooting**

### **Common Issues**

#### **1. Credentials Not Found**

```bash
# Error: Payment gateway credentials not configured
# Solution: Update .env file with actual credentials
python update_credentials.py
```

#### **2. OAuth Authentication Failed**

```bash
# Error: Failed to get access token
# Solution: Verify credentials are correct
python update_credentials.py show
```

#### **3. Webhook Signature Verification Failed**

```bash
# Error: Invalid webhook signature
# Solution: Verify WEBHOOK_SECRET_KEY is correct
python update_credentials.py show
```

#### **4. .env File Not Found**

```bash
# Error: .env file not found
# Solution: Create .env file from template
cp env_template.txt .env
```

## 📞 **Support**

### **Payment Gateway Service Support**

- Contact the payment gateway service for credential issues
- Use provided support channels for technical questions
- Report security incidents immediately

### **Local Development Support**

- Check the test scripts for debugging
- Review the implementation documentation
- Verify environment variable configuration

## 🎉 **Next Steps**

After setting up credentials:

1. **Test Integration**: Run `python test_checkout_session_service.py`
2. **Implement API Endpoints**: Create views and serializers
3. **Deploy Microservice**: Deploy with proper environment configuration
4. **Monitor Integration**: Monitor webhook delivery and payment processing
5. **Scale as Needed**: Add additional features and optimizations

---

**Remember**: Keep your credentials secure and never share them. The payment gateway service provides all necessary credentials after app registration.
