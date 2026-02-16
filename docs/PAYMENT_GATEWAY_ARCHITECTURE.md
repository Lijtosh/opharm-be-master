# Payment Gateway Architecture & OAuth Flow

## 🏗️ **System Architecture**

### **Two Separate OAuth Systems**

The system uses **two separate OAuth systems** for different purposes:

1. **Payment Gateway OAuth** (for payment processing)
2. **External Auth OAuth** (for Django authentication)

## 🔐 **1. Payment Gateway OAuth**

### **Purpose**

- Authenticate with the payment gateway service
- Access payment gateway APIs
- Process checkout sessions and payments

### **Configuration**

```bash
# Payment Gateway Credentials
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
PAYMENT_GATEWAY_URL=http://localhost:8005  # Payment gateway service
```

### **OAuth Flow**

```python
# CheckoutSessionService uses this for payment processing
token_response = requests.post(f"{gateway_url}/o/token/", {
    'grant_type': 'client_credentials',
    'client_id': client_id,
    'client_secret': client_secret,
    'scope': 'read_payments write_payments'
})
```

### **API Endpoints Used**

- `POST http://localhost:8005/o/token/` - Get OAuth token
- `POST http://localhost:8005/api/v1/checkout-sessions/create/` - Create checkout session
- `POST http://localhost:8005/api/v1/checkout-sessions/{id}/process/` - Process payment
- `GET http://localhost:8005/api/v1/checkout-sessions/{id}/` - Get session status

## 🔐 **2. External Auth OAuth**

### **Purpose**

- Authenticate users with the main Django application
- Handle user sessions and permissions
- Manage tenant access

### **Configuration**

```bash
# External Auth Credentials
EXTERNAL_AUTH_URL=http://localhost:8000
AUTH_USERINFO_URL=http://localhost:8000/api/v1/user/profile/
AUTH_TOKEN_VERIFY_URL=http://localhost:8000/api/v1/auth/verify/
AUTH_CLIENT_ID=your_auth_client_id_here
AUTH_CLIENT_SECRET=your_auth_client_secret_here
OAUTH_SERVER_URL=http://localhost:8000
```

### **OAuth Flow**

```python
# Django uses this for user authentication
# This is handled by Django's authentication system
```

## 🔄 **How They Work Together**

### **CheckoutSessionService Flow**

1. **User Authentication**: User authenticates with Django (External Auth OAuth)
2. **Create Checkout Session**: Django calls CheckoutSessionService
3. **Payment Gateway OAuth**: CheckoutSessionService authenticates with payment gateway
4. **Process Payment**: Payment gateway processes the payment
5. **Webhook**: Payment gateway sends webhook to Django

### **Example Flow**

```python
# 1. User is authenticated with Django (External Auth)
# 2. User requests to create checkout session
checkout_session = CheckoutSessionService.create_checkout_session(
    tenant=tenant,
    subscription=subscription,
    action_type='upgrade',
    plan=plan
)

# 3. CheckoutSessionService authenticates with payment gateway
# Uses PAYMENT_GATEWAY_URL for OAuth
token_response = requests.post(f"{PAYMENT_GATEWAY_URL}/o/token/", {
    'grant_type': 'client_credentials',
    'client_id': CLIENT_ID,
    'client_secret': CLIENT_SECRET,
    'scope': 'read_payments write_payments'
})

# 4. Payment gateway processes the request
# 5. Webhook is sent back to Django
```

## 🎯 **Key Points**

### **✅ Correct Implementation**

- **CheckoutSessionService** uses `PAYMENT_GATEWAY_URL` for OAuth
- **Django Authentication** uses `EXTERNAL_AUTH_URL` for OAuth
- **Two separate systems** for different purposes

### **🔧 Current Configuration**

```bash
# Payment Gateway (for payment processing)
PAYMENT_GATEWAY_URL=http://localhost:8005

# External Auth (for Django authentication)
EXTERNAL_AUTH_URL=http://localhost:8000
```

### **📋 Service Responsibilities**

- **CheckoutSessionService**: Handles payment gateway communication
- **Django Authentication**: Handles user authentication
- **Webhook Processing**: Handles payment notifications

## 🧪 **Testing Verification**

### **OAuth URL Verification**

```bash
# Payment Gateway OAuth URL
echo "Payment Gateway OAuth: $PAYMENT_GATEWAY_URL/o/token/"
# Output: Payment Gateway OAuth: http://localhost:8005/o/token/

# External Auth OAuth URL
echo "External Auth OAuth: $EXTERNAL_AUTH_URL/o/token/"
# Output: External Auth OAuth: http://localhost:8000/o/token/
```

### **Service Usage**

```python
# CheckoutSessionService uses payment gateway OAuth
from core.services import CheckoutSessionService
# This correctly uses PAYMENT_GATEWAY_URL for OAuth

# Django authentication uses external auth OAuth
# This is handled by Django's authentication system
```

## 🎉 **Conclusion**

The implementation is **correct**:

1. **CheckoutSessionService** correctly uses `PAYMENT_GATEWAY_URL` for OAuth authentication
2. **Django** uses `EXTERNAL_AUTH_URL` for user authentication
3. **Two separate OAuth systems** serve different purposes
4. **No confusion** between the two systems

The architecture is properly designed with clear separation of concerns between payment processing and user authentication.
