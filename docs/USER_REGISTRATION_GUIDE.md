# User Registration API Guide

This guide provides comprehensive documentation for registering users through the OAuth server API endpoints.

## Table of Contents

- [Overview](#overview)
- [API Endpoints](#api-endpoints)
- [User Types](#user-types)
- [Registration Endpoints](#registration-endpoints)
- [Request/Response Examples](#requestresponse-examples)
- [Error Handling](#error-handling)
- [Post-Registration Flow](#post-registration-flow)
- [Integration Examples](#integration-examples)
- [Best Practices](#best-practices)

## Overview

The OAuth server provides two main registration endpoints for different user types:

1. **Regular User Registration** (`/auth/register/`) - For patients, doctors, and providers
2. **Staff Registration** (`/auth/register/staff/`) - For staff members under existing providers

All registrations automatically log in the user and redirect them to appropriate pages based on their role.

## API Endpoints

| Endpoint                | Method | Purpose                   | Authentication |
| ----------------------- | ------ | ------------------------- | -------------- |
| `/auth/register/`       | POST   | Register regular users    | None required  |
| `/auth/register/staff/` | POST   | Register staff members    | None required  |
| `/auth/user-info/`      | GET    | Get current user info     | Required       |
| `/auth/user-details/`   | GET    | Get user details by query | Required       |

## User Types

### 1. Patients

- **Role**: `patient`
- **Access**: Basic patient functionality
- **Redirect**: Dashboard after registration

### 2. Doctors

- **Role**: `doctor`
- **Access**: Medical professional features
- **Redirect**: Setup wizard (KYC verification required)

### 3. Providers

- **Role**: `provider`
- **Access**: Healthcare organization features
- **Redirect**: Setup wizard (KYC + KYB verification required)

### 4. Staff

- **Role**: `staff`
- **Access**: Staff features under a provider
- **Redirect**: Dashboard after registration
- **Requirement**: Must be linked to existing provider

## Registration Endpoints

### 1. Regular User Registration

**Endpoint:** `POST /auth/register/`

**Purpose:** Register patients, doctors, and providers

#### Request Body

```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "password_confirm": "string",
  "role": "patient|doctor|provider",
  "phone_number": "string",
  "terms_agreement": true
}
```

#### Field Descriptions

| Field              | Type    | Required | Description                       |
| ------------------ | ------- | -------- | --------------------------------- |
| `username`         | string  | Yes      | Unique username                   |
| `email`            | string  | Yes      | Valid email address               |
| `password`         | string  | Yes      | Strong password (validated)       |
| `password_confirm` | string  | Yes      | Must match password               |
| `role`             | string  | Yes      | One of: patient, doctor, provider |
| `phone_number`     | string  | No       | Phone number with country code    |
| `terms_agreement`  | boolean | Yes      | Must be true                      |

#### Response (Success - 201 Created)

```json
{
  "message": "User registered successfully and logged in.",
  "uuid": "user-uuid-here",
  "user_id": 123,
  "email": "user@example.com",
  "role": "patient",
  "redirect_url": "/auth/dashboard/"
}
```

### 2. Staff Registration

**Endpoint:** `POST /auth/register/staff/`

**Purpose:** Register staff members under existing providers

#### Request Body

```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "password_confirm": "string",
  "phone_number": "string",
  "provider_uuid": "uuid-string",
  "terms_agreement": true
}
```

#### Field Descriptions

| Field              | Type    | Required | Description                    |
| ------------------ | ------- | -------- | ------------------------------ |
| `username`         | string  | Yes      | Unique username                |
| `email`            | string  | Yes      | Valid email address            |
| `password`         | string  | Yes      | Strong password (validated)    |
| `password_confirm` | string  | Yes      | Must match password            |
| `phone_number`     | string  | No       | Phone number with country code |
| `provider_uuid`    | string  | Yes      | UUID of existing provider      |
| `terms_agreement`  | boolean | Yes      | Must be true                   |

#### Response (Success - 201 Created)

```json
{
  "message": "Staff registered successfully and logged in.",
  "uuid": "staff-uuid-here",
  "user_id": 456,
  "email": "staff@example.com",
  "role": "staff",
  "provider_uuid": "provider-uuid-here",
  "redirect_url": "/auth/dashboard/"
}
```

## Request/Response Examples

### Example 1: Register a Patient

```bash
curl -X POST http://localhost:8000/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "SecurePass123!",
    "password_confirm": "SecurePass123!",
    "role": "patient",
    "phone_number": "+1234567890",
    "terms_agreement": true
  }'
```

**Response:**

```json
{
  "message": "User registered successfully and logged in.",
  "uuid": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": 1,
  "email": "john@example.com",
  "role": "patient",
  "redirect_url": "/auth/dashboard/"
}
```

### Example 2: Register a Doctor

```bash
curl -X POST http://localhost:8000/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "dr_smith",
    "email": "dr.smith@hospital.com",
    "password": "DoctorPass123!",
    "password_confirm": "DoctorPass123!",
    "role": "doctor",
    "phone_number": "+1234567890",
    "terms_agreement": true
  }'
```

**Response:**

```json
{
  "message": "User registered successfully and logged in.",
  "uuid": "550e8400-e29b-41d4-a716-446655440001",
  "user_id": 2,
  "email": "dr.smith@hospital.com",
  "role": "doctor",
  "redirect_url": "/auth/setup-wizard/"
}
```

### Example 3: Register a Provider

```bash
curl -X POST http://localhost:8000/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "hospital_provider",
    "email": "admin@hospital.com",
    "password": "ProviderPass123!",
    "password_confirm": "ProviderPass123!",
    "role": "provider",
    "phone_number": "+1234567890",
    "terms_agreement": true
  }'
```

**Response:**

```json
{
  "message": "User registered successfully and logged in.",
  "uuid": "550e8400-e29b-41d4-a716-446655440002",
  "user_id": 3,
  "email": "admin@hospital.com",
  "role": "provider",
  "redirect_url": "/auth/setup-wizard/"
}
```

### Example 4: Register Staff for Provider

```bash
curl -X POST http://localhost:8000/auth/register/staff/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "nurse_jane",
    "email": "jane@hospital.com",
    "password": "NursePass123!",
    "password_confirm": "NursePass123!",
    "phone_number": "+1234567890",
    "provider_uuid": "550e8400-e29b-41d4-a716-446655440002",
    "terms_agreement": true
  }'
```

**Response:**

```json
{
  "message": "Staff registered successfully and logged in.",
  "uuid": "550e8400-e29b-41d4-a716-446655440003",
  "user_id": 4,
  "email": "jane@hospital.com",
  "role": "staff",
  "provider_uuid": "550e8400-e29b-41d4-a716-446655440002",
  "redirect_url": "/auth/dashboard/"
}
```

## Error Handling

### Common Error Responses

#### 400 Bad Request - Validation Errors

```json
{
  "password": ["This field is required."],
  "password_confirm": ["Passwords don't match"],
  "terms_agreement": [
    "You must agree to the Terms of Service and Privacy Policy"
  ],
  "email": ["User with this email already exists."]
}
```

#### 400 Bad Request - Staff Registration Errors

```json
{
  "provider_uuid": ["Provider not found or invalid provider UUID"],
  "non_field_errors": ["Invalid provider UUID"]
}
```

### Error Codes

| Status Code | Description                          |
| ----------- | ------------------------------------ |
| `201`       | Created - Registration successful    |
| `400`       | Bad Request - Validation errors      |
| `500`       | Internal Server Error - Server error |

## Post-Registration Flow

### Automatic Login

- Users are automatically logged in after successful registration
- Session is established for immediate use

### Role-Based Redirects

| Role       | Redirect URL          | Purpose                         |
| ---------- | --------------------- | ------------------------------- |
| `patient`  | `/auth/dashboard/`    | Access patient dashboard        |
| `doctor`   | `/auth/setup-wizard/` | Complete KYC verification       |
| `provider` | `/auth/setup-wizard/` | Complete KYC + KYB verification |
| `staff`    | `/auth/dashboard/`    | Access staff dashboard          |

### Setup Wizard (Doctors & Providers)

After registration, doctors and providers are redirected to a setup wizard where they must complete:

1. **KYC (Know Your Customer) Verification**

   - Identity verification
   - Document upload
   - Personal information validation

2. **KYB (Know Your Business) Verification** (Providers only)
   - Business registration
   - License verification
   - Organization documents

## Integration Examples

### Python Integration

```python
import requests
import json

class OAuthRegistrationClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url

    def register_user(self, user_data):
        """Register a regular user"""
        response = requests.post(
            f"{self.base_url}/auth/register/",
            json=user_data,
            headers={"Content-Type": "application/json"}
        )
        return response.json(), response.status_code

    def register_staff(self, staff_data):
        """Register a staff member"""
        response = requests.post(
            f"{self.base_url}/auth/register/staff/",
            json=staff_data,
            headers={"Content-Type": "application/json"}
        )
        return response.json(), response.status_code

# Usage
client = OAuthRegistrationClient()

# Register a provider
provider_data = {
    "username": "my_provider",
    "email": "provider@company.com",
    "password": "SecurePass123!",
    "password_confirm": "SecurePass123!",
    "role": "provider",
    "phone_number": "+1234567890",
    "terms_agreement": True
}

response, status = client.register_user(provider_data)
if status == 201:
    provider_uuid = response['uuid']
    print(f"Provider registered: {provider_uuid}")

    # Register staff for the provider
    staff_data = {
        "username": "my_staff",
        "email": "staff@company.com",
        "password": "SecurePass123!",
        "password_confirm": "SecurePass123!",
        "phone_number": "+1234567890",
        "provider_uuid": provider_uuid,
        "terms_agreement": True
    }

    staff_response, staff_status = client.register_staff(staff_data)
    if staff_status == 201:
        print(f"Staff registered: {staff_response['uuid']}")
```

### JavaScript Integration

```javascript
class OAuthRegistrationClient {
  constructor(baseUrl = "http://localhost:8000") {
    this.baseUrl = baseUrl;
  }

  async registerUser(userData) {
    const response = await fetch(`${this.baseUrl}/auth/register/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(userData),
    });
    return await response.json();
  }

  async registerStaff(staffData) {
    const response = await fetch(`${this.baseUrl}/auth/register/staff/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(staffData),
    });
    return await response.json();
  }
}

// Usage
const client = new OAuthRegistrationClient();

// Register a patient
const patientData = {
  username: "john_doe",
  email: "john@example.com",
  password: "SecurePass123!",
  password_confirm: "SecurePass123!",
  role: "patient",
  phone_number: "+1234567890",
  terms_agreement: true,
};

client
  .registerUser(patientData)
  .then((response) => console.log("Patient registered:", response))
  .catch((error) => console.error("Registration failed:", error));
```

## Best Practices

### 1. Password Requirements

- Use strong passwords with mixed case, numbers, and special characters
- Minimum length as per Django's password validation
- Never store passwords in plain text

### 2. Email Validation

- Ensure email addresses are valid and unique
- Consider email verification for production use

### 3. Terms Agreement

- Always require explicit agreement to terms
- Store agreement timestamp for compliance

### 4. Error Handling

- Implement proper error handling for all API calls
- Display user-friendly error messages
- Validate data on both client and server side

### 5. Security Considerations

- Use HTTPS in production
- Implement rate limiting for registration endpoints
- Validate all input data
- Consider CAPTCHA for public registration

### 6. User Experience

- Provide clear feedback during registration
- Handle redirects appropriately based on user role
- Guide users through setup wizard for doctors/providers

## Troubleshooting

### Common Issues

1. **Password Mismatch**: Ensure `password` and `password_confirm` match exactly
2. **Terms Agreement**: Must be `true` (boolean, not string)
3. **Provider UUID**: Must be valid UUID of existing provider with role 'provider'
4. **Email Uniqueness**: Email must be unique across all users
5. **Username Uniqueness**: Username must be unique across all users

### Debugging Tips

1. Check server logs for detailed error messages
2. Validate JSON format before sending requests
3. Ensure all required fields are included
4. Verify provider UUID exists before staff registration
5. Test with different user roles to understand redirect behavior

## Support

For additional support or questions about the registration API:

- Check server logs for detailed error messages
- Verify endpoint URLs and request format
- Ensure all required fields are provided
- Test with different user roles to understand behavior

---

_This guide covers the complete user registration process for the OAuth server. For additional API documentation, refer to the Swagger documentation at `/swagger/` when the server is running._
