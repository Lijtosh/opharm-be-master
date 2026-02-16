# Staff Registration Implementation Guide

This document explains how to use the updated staff registration system that follows the User Registration Guide specifications.

## Overview

The staff registration system has been updated to align with the OAuth server API specifications. It supports two main approaches:

1. **Direct OAuth Server Registration** - Register staff directly with the OAuth server
2. **Service Layer Integration** - Use the internal service layer for staff invitations

## Updated Implementation

### Key Changes Made

1. **Correct OAuth Endpoints**: Now uses `/auth/register/staff/` for staff registration
2. **Required Fields**: Added `terms_agreement` and `provider_uuid` fields
3. **Improved Error Handling**: Better error responses matching the guide
4. **Provider Validation**: Ensures only providers can invite staff

### Updated Service Methods

#### `OAuthRegistrationService.register_user_with_oauth()`

**New Parameters:**

- `provider_uuid` (optional): UUID of the provider inviting the staff
- `phone_number` (optional): Staff member's phone number
- `terms_agreement` (required): Must be True

**Updated Request Structure:**

```python
registration_data = {
    'username': username,
    'email': email,
    'password': password,
    'password_confirm': password,
    'phone_number': phone_number,
    'terms_agreement': True,
    'provider_uuid': provider_uuid  # For staff registration
}
```

#### `StaffInvitationService.create_invitation_with_oauth_registration()`

**Enhanced Features:**

- Validates that the inviting user is a provider
- Passes provider UUID to OAuth server
- Improved error handling
- Better response structure

## Usage Examples

### 1. Direct OAuth Server Registration

```python
import requests

# Staff registration data according to guide
staff_data = {
    "username": "nurse_jane",
    "email": "jane@hospital.com",
    "password": "NursePass123!",
    "password_confirm": "NursePass123!",
    "phone_number": "+1234567890",
    "provider_uuid": "550e8400-e29b-41d4-a716-446655440002",
    "terms_agreement": True
}

response = requests.post(
    "http://localhost:8000/auth/register/staff/",
    json=staff_data,
    headers={"Content-Type": "application/json"}
)

if response.status_code == 201:
    data = response.json()
    print(f"Staff registered: {data['uuid']}")
    print(f"Redirect URL: {data['redirect_url']}")
```

### 2. Using the Service Layer

```python
from users.services import StaffInvitationService

# Invitation data
invitation_data = {
    'email': 'jane@hospital.com',
    'name': 'Jane Smith',
    'phone_number': '+1234567890',
    'role': 'staff',
    'store_ids': ['store-uuid-1', 'store-uuid-2']
}

# Assuming 'provider_user' is a User object with provider role
result = StaffInvitationService.create_invitation_with_oauth_registration(
    invitation_data=invitation_data,
    invited_by=provider_user
)

if result['success']:
    print("Staff invitation created successfully")
    print(f"OAuth UUID: {result['oauth_result']['uuid']}")
else:
    print(f"Error: {result['error']}")
```

### 3. API Endpoint Usage

#### Create Staff via API

```bash
curl -X POST http://localhost:8000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "email": "jane@hospital.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "role": "staff",
    "store_ids": ["store-uuid-1"],
    "register_with_oauth": true
  }'
```

#### Create Staff Invitation via API

```bash
curl -X POST http://localhost:8000/api/v1/invitations/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "email": "jane@hospital.com",
    "name": "Jane Smith",
    "role": "staff",
    "store_ids": ["store-uuid-1"],
    "phone_number": "+1234567890"
  }'
```

## Response Formats

### Successful Registration (201 Created)

```json
{
  "message": "Staff registered successfully and logged in.",
  "uuid": "550e8400-e29b-41d4-a716-446655440003",
  "user_id": 456,
  "email": "jane@hospital.com",
  "role": "staff",
  "provider_uuid": "550e8400-e29b-41d4-a716-446655440002",
  "redirect_url": "/auth/dashboard/"
}
```

### Validation Errors (400 Bad Request)

```json
{
  "password": ["This field is required."],
  "password_confirm": ["Passwords don't match"],
  "terms_agreement": [
    "You must agree to the Terms of Service and Privacy Policy"
  ],
  "provider_uuid": ["Provider not found or invalid provider UUID"]
}
```

## Error Handling

The updated implementation provides comprehensive error handling:

### Common Error Scenarios

1. **Invalid Provider UUID**

   ```json
   {
     "provider_uuid": ["Provider not found or invalid provider UUID"]
   }
   ```

2. **Password Mismatch**

   ```json
   {
     "password_confirm": ["Passwords don't match"]
   }
   ```

3. **Terms Not Agreed**

   ```json
   {
     "terms_agreement": [
       "You must agree to the Terms of Service and Privacy Policy"
     ]
   }
   ```

4. **Email Already Exists**
   ```json
   {
     "email": ["User with this email already exists."]
   }
   ```

## Integration with Views

The updated service integrates seamlessly with existing views:

### UserViewSet.create()

- Supports `register_with_oauth` parameter
- Uses `StaffInvitationService` for OAuth registration
- Returns comprehensive response with OAuth details

### StaffInvitationViewSet.create()

- Creates staff invitations with OAuth registration
- Validates provider permissions
- Returns user and invitation details

## Testing

Run the example script to test the implementation:

```bash
python example_staff_registration.py
```

This will demonstrate:

- Direct OAuth server registration
- Error handling with invalid data
- Service layer integration

## Best Practices

1. **Always validate provider permissions** before creating staff invitations
2. **Use strong passwords** and ensure password confirmation matches
3. **Require terms agreement** for all staff registrations
4. **Handle OAuth server errors** gracefully with proper error messages
5. **Log registration attempts** for audit purposes
6. **Validate provider UUID** exists before staff registration

## Troubleshooting

### Common Issues

1. **Provider UUID Not Found**

   - Ensure the inviting user has a valid `central_id`
   - Verify the provider exists in the OAuth server

2. **OAuth Server Connection Failed**

   - Check `OAUTH_SERVER_URL` setting
   - Verify OAuth server is running
   - Check network connectivity

3. **Validation Errors**
   - Ensure all required fields are provided
   - Verify email format and uniqueness
   - Check password strength requirements

### Debug Tips

1. Enable debug logging in the service methods
2. Check OAuth server logs for detailed error messages
3. Verify request format matches guide specifications
4. Test with different user roles and permissions

## Migration Notes

If you're updating from the previous implementation:

1. **Update API calls** to use new endpoint structure
2. **Add required fields** (`terms_agreement`, `provider_uuid`)
3. **Update error handling** to match new response format
4. **Test thoroughly** with existing staff invitations

---

This implementation now fully aligns with the User Registration Guide and provides robust staff registration capabilities.
