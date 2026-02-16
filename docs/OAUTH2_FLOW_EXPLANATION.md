# OAuth2 Flow Explanation for Pharmacy Management System

## 🔐 Overview

Your pharmacy management system uses OAuth2 authentication with a multi-tenant architecture. This document explains how the OAuth2 flows work, from initial authentication to tenant setup and ongoing API access.

## 🏗️ System Architecture

### **Multi-Tenant Structure**

- **Central Database**: Contains tenant records and user mappings
- **Tenant Schemas**: Each pharmacy gets its own PostgreSQL schema
- **OAuth2 Integration**: External OAuth2 server handles authentication
- **Bearer Token Flow**: JWT tokens for API access

### **Key Components**

1. **OAuth2 Server**: External authentication provider
2. **Central Database**: Manages tenants and user mappings
3. **Tenant Schemas**: Isolated data for each pharmacy
4. **Authentication Middleware**: Validates tokens and routes requests

## 🔄 OAuth2 Flow Steps

### **Step 1: Initial Authentication**

```
User → OAuth2 Server → Bearer Token
```

1. **User authenticates** with external OAuth2 server (Google, Auth0, etc.)
2. **OAuth2 server returns** a Bearer token (JWT)
3. **Frontend stores** the token for API requests

### **Step 2: Token Validation**

```
API Request → OAuth2Authentication → User Lookup
```

**Process:**

1. **API request** includes `Authorization: Bearer <token>` header
2. **OAuth2Authentication** extracts token from header
3. **Token validation** by calling OAuth2 server's `/userinfo` endpoint
4. **User lookup** in central database using `central_id` (OAuth2 `sub`)

### **Step 3: User Status Check**

```
User Found → Return User Object
User Not Found → Mark for Signup
```

**Two possible outcomes:**

#### **A. Existing User**

```python
# User exists in system
user = User.objects.get(central_id=user_data['sub'])
return (user, token)  # Authenticated
```

#### **B. New User**

```python
# User doesn't exist - needs signup
request.oauth_user_data = user_data
request.requires_signup = True
return (None, token)  # Requires signup
```

## 🚀 Authentication Endpoints

### **1. Auth Status Check** (`GET /api/v1/auth/status/`)

**Purpose:** Check if user is authenticated and needs signup

**Flow:**

```python
@api_view(['GET'])
@permission_classes([AllowAny])
def auth_status(request):
    auth_header = request.META.get('HTTP_AUTHORIZATION')

    if not auth_header:
        return Response({'authenticated': False, 'requires_signup': False})

    # Validate token with OAuth2 server
    auth = OAuth2Authentication()
    result = auth.authenticate(request)

    if result is None:
        return Response({'authenticated': False, 'requires_signup': False})

    user, token = result

    if user is None and hasattr(request, 'requires_signup'):
        return Response({
            'authenticated': True,
            'requires_signup': True,
            'oauth_user': {
                'email': request.oauth_user_data.get('email'),
                'name': request.oauth_user_data.get('name'),
                'sub': request.oauth_user_data.get('sub')
            }
        })

    return Response({
        'authenticated': True,
        'requires_signup': False,
        'user_id': str(user.id),
        'tenant_id': str(user.tenant.id)
    })
```

**Response Examples:**

#### **Unauthenticated User**

```json
{
  "authenticated": false,
  "requires_signup": false
}
```

#### **New User (Needs Signup)**

```json
{
  "authenticated": true,
  "requires_signup": true,
  "oauth_user": {
    "email": "john@pharmacy.com",
    "name": "John Doe",
    "sub": "oauth2|123456789"
  }
}
```

#### **Existing User**

```json
{
  "authenticated": true,
  "requires_signup": false,
  "user_id": "uuid-string",
  "tenant_id": "uuid-string"
}
```

### **2. User Signup** (`POST /api/v1/signup/`)

**Purpose:** Complete tenant setup for new users

**Flow:**

```python
@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    # Verify OAuth authentication
    if not hasattr(request, 'oauth_user_data'):
        return Response({'error': 'OAuth authentication required'}, 401)

    # Validate signup data
    serializer = SignupSerializer(data=request.data)
    if serializer.is_valid():
        # Create tenant and user
        result = SignupService.create_tenant_with_admin(
            oauth_user_data=request.oauth_user_data,
            signup_data=serializer.validated_data
        )

        return Response({
            'message': 'Tenant created successfully',
            'tenant_id': str(result['tenant'].id),
            'user_id': str(result['user'].id),
            'store_id': str(result['store'].id),
            'tenant_info': TenantService.get_tenant_info(result['user'])
        }, 201)
```

**Request Body:**

```json
{
  "tenant_name": "City Pharmacy",
  "store_name": "Main Branch",
  "address": "123 Main Street, City",
  "phone": "+1234567890"
}
```

**Response:**

```json
{
  "message": "Tenant created successfully",
  "tenant_id": "uuid-string",
  "user_id": "uuid-string",
  "store_id": "uuid-string",
  "tenant_info": {
    "tenant_name": "City Pharmacy",
    "store_name": "Main Branch"
  }
}
```

### **3. User Profile** (`GET /api/v1/user/profile/`)

**Purpose:** Get current user profile and tenant information

**Flow:**

```python
@api_view(['GET'])
def user_profile(request):
    if not request.user:
        return Response({'error': 'Authentication required'}, 401)

    user_data = UserProfileSerializer(request.user).data
    tenant_info = TenantService.get_tenant_info(request.user)

    return Response({
        'user': user_data,
        'tenant': tenant_info
    })
```

## 🏢 Tenant Creation Process

### **Step-by-Step Tenant Setup**

When a new user signs up, the system creates a complete tenant environment:

#### **1. Schema Creation**

```python
# Generate unique schema name
base_name = slugify(signup_data['business_name'])[:20]
schema_name = f"{base_name}_{str(uuid.uuid4())[:8]}"

# Create PostgreSQL schema
with connection.cursor() as cursor:
    cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
    cursor.execute(f'SET search_path TO "{schema_name}"')
```

#### **2. Database Migration**

```python
# Run migrations in tenant schema
call_command('migrate', verbosity=0, interactive=False)
call_command('loaddata', 'fixtures/initial_data.json', verbosity=0)
```

#### **3. User Creation**

```python
# Create admin user in tenant schema
admin_user = User.objects.create(
    central_id=oauth_user_data['sub'],  # OAuth2 user ID
    tenant=tenant,
    email=oauth_user_data.get('email'),
    name=oauth_user_data.get('name'),
    role_id='admin',
    is_active=True
)
```

#### **4. Store Setup**

```python
# Create default store
default_store = Store.objects.create(
    tenant=tenant,
    name=signup_data.get('store_name'),
    address=signup_data.get('address'),
    phone=signup_data.get('phone'),
    is_active=True
)

# Assign admin to store
UserStore.objects.create(
    user=admin_user,
    store=default_store
)
```

## 🔒 Security Features

### **1. Token Validation**

- Every API request validates the Bearer token
- OAuth2 server confirms token authenticity
- Automatic token refresh handling

### **2. Tenant Isolation**

- Each tenant has isolated PostgreSQL schema
- Users can only access their tenant's data
- Cross-tenant data access is prevented

### **3. User Access Control**

- Users are mapped to specific stores
- Role-based permissions (admin, staff, etc.)
- Store-specific access restrictions

### **4. Multi-Store Support**

- Users can be assigned to multiple stores
- Store-specific data filtering
- Cross-store operations require proper permissions

## 📱 Frontend Integration

### **Typical Frontend Flow**

#### **1. Initial Load**

```javascript
// Check authentication status
const response = await fetch("/api/v1/auth/status/", {
  headers: {
    Authorization: `Bearer ${token}`,
  },
});

const authStatus = await response.json();

if (authStatus.authenticated && authStatus.requires_signup) {
  // Redirect to signup form
  showSignupForm(authStatus.oauth_user);
} else if (authStatus.authenticated) {
  // User is ready to use the app
  loadDashboard();
} else {
  // Redirect to login
  redirectToLogin();
}
```

#### **2. Signup Process**

```javascript
// Complete signup
const signupResponse = await fetch("/api/v1/signup/", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    tenant_name: "City Pharmacy",
    store_name: "Main Branch",
    address: "123 Main Street",
    phone: "+1234567890",
  }),
});

const signupResult = await signupResponse.json();
// Redirect to dashboard
```

#### **3. API Requests**

```javascript
// All subsequent API requests include the token
const apiResponse = await fetch("/api/v1/medicines/", {
  headers: {
    Authorization: `Bearer ${token}`,
  },
});
```

## 🔧 Configuration

### **Environment Variables**

```bash
# OAuth2 Server Configuration
OAUTH2_SERVER_URL=https://your-oauth-server.com

# Database Configuration
DB_NAME=pharmacy_central
DB_USER=pharmacy_user
DB_PASSWORD=secure_password
DB_HOST=localhost
DB_PORT=5432

# Django Configuration
SECRET_KEY=your-secret-key
DEBUG=False
```

### **Django Settings**

```python
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'core.authentication.OAuth2Authentication',
        'core.authentication.SignupRequiredAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

OAUTH2_SERVER_URL = config('OAUTH2_SERVER_URL')
```

## 🚨 Error Handling

### **Common Error Scenarios**

#### **1. Invalid Token**

```json
{
  "detail": "Invalid token"
}
```

#### **2. OAuth Server Unavailable**

```json
{
  "detail": "OAuth server unavailable"
}
```

#### **3. Signup Required**

```json
{
  "error": "OAuth authentication required"
}
```

#### **4. Tenant Creation Failed**

```json
{
  "error": "Signup failed: [specific error message]"
}
```

## 🔄 Token Refresh

### **Automatic Token Refresh**

The system supports automatic token refresh through the OAuth2 server:

1. **Token Expiry Detection**: OAuth2 server returns 401 for expired tokens
2. **Refresh Token Flow**: Frontend uses refresh token to get new access token
3. **Seamless Renewal**: New token is used for subsequent requests

## 📊 Monitoring and Logging

### **Authentication Events**

- User login/logout events
- Token validation attempts
- Tenant creation events
- Failed authentication attempts

### **Security Monitoring**

- Invalid token attempts
- Cross-tenant access attempts
- Unauthorized API access
- OAuth server connectivity issues

## 🎯 Best Practices

### **1. Token Management**

- Store tokens securely (HttpOnly cookies or secure storage)
- Implement automatic token refresh
- Clear tokens on logout

### **2. Error Handling**

- Graceful handling of OAuth server downtime
- Clear error messages for users
- Proper fallback mechanisms

### **3. Security**

- Validate all OAuth2 responses
- Implement proper CORS policies
- Use HTTPS for all communications

### **4. Performance**

- Cache user information when appropriate
- Minimize OAuth2 server calls
- Efficient tenant schema switching

This OAuth2 flow provides a secure, scalable authentication system that supports multi-tenant pharmacy management with proper isolation and access control.
