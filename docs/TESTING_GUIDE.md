# Store Header Testing Guide

This guide will help you test the store header functionality using the mock auth server.

## Prerequisites

1. **Mock Auth Server**: Must be running on port 5001
2. **Django Server**: Must be running on port 8000
3. **Test Data**: Ensure you have test stores in your database

## Quick Start

### 1. Start the Mock Auth Server

```bash
python mock_auth_server.py
```

You should see:

```
Mock Authentication Server
========================================
Starting server on http://localhost:5001
```

### 2. Start the Django Server

```bash
python manage.py runserver
```

### 3. Run the Simple Test

```bash
python simple_test.py
```

## Expected Test Results

### ✅ Successful Test Output

```
🧪 Simple Store Header Test
========================================
1. Getting auth token...
✅ Got token: eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...

2. Testing exempt endpoint (user profile)...
   Status: 200
   ✅ Exempt endpoint works without store header

3. Testing inventory endpoint WITHOUT store header...
   Status: 400
   ✅ Correctly rejected without store header
   Error: Store context required
   Message: Please include X-Store-Code header

4. Testing inventory endpoint WITH store header...
   Status: 200
   ✅ Works with store header

5. Testing with invalid store code...
   Status: 400
   ✅ Correctly rejected invalid store code
   Error: Invalid store code
   Message: The provided store code does not exist or is not active
```

## Debug Output

When you run the tests, you should see debug output in your Django server console:

```
🔍 StoreContextMiddleware: Processing /api/v1/inventory/medicines/
   User authenticated: True
   User: staff@pharm.com
   Store header 'X-Store-Code': MAIN001
   Store lookup result: <Store: Main Store>
   ✅ Store context set: Main Store (MAIN001)

🔍 StoreContextValidationMiddleware: Processing /api/v1/inventory/medicines/
   Exempt endpoints: ['/api/v1/signup/', '/api/v1/auth/status/', ...]
   ❌ Path is NOT exempt
   ✅ Store context found: <Store: Main Store>
```

## Manual Testing with curl

### 1. Get Auth Token

```bash
curl -X POST http://localhost:5001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "staff@pharm.com"}'
```

### 2. Test Exempt Endpoint (No Store Header)

```bash
curl -X GET http://localhost:8000/api/v1/user/profile/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json"
```

**Expected**: Status 200

### 3. Test Inventory Endpoint (No Store Header)

```bash
curl -X GET http://localhost:8000/api/v1/inventory/medicines/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json"
```

**Expected**: Status 400 with error message

### 4. Test Inventory Endpoint (With Store Header)

```bash
curl -X GET http://localhost:8000/api/v1/inventory/medicines/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -H "X-Store-Code: MAIN001"
```

**Expected**: Status 200

## Troubleshooting

### Issue: "Store code not available"

**Possible Causes:**

1. No stores exist in the database
2. Store code doesn't match what's in the database
3. Store is not active

**Solution:**

1. Check your database for stores:

   ```python
   from core.models import Store
   Store.objects.all().values('name', 'store_code', 'is_active')
   ```

2. Create a test store if none exist:
   ```python
   from core.models import Store, Tenant
   tenant = Tenant.objects.first()
   store = Store.objects.create(
       name="Main Store",
       store_code="MAIN001",
       tenant=tenant,
       is_active=True
   )
   ```

### Issue: "No debug output"

**Solution:**

1. Make sure Django server is running in debug mode
2. Check that the middleware is in the correct order in settings.py
3. Restart the Django server after making changes

### Issue: "Authentication failed"

**Solution:**

1. Make sure mock auth server is running on port 5001
2. Check that the test user exists in the mock server
3. Verify the token is being sent correctly

## Test Store Codes

The test scripts use these store codes:

- `MAIN001` - Main store (should exist)
- `INVALID123` - Invalid store (should fail)

Make sure you have a store with code `MAIN001` in your database.

## Frontend Request Examples

### JavaScript/Fetch

```javascript
// Get auth token first
const authResponse = await fetch("http://localhost:5001/auth/login", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email: "staff@pharm.com" }),
});
const { access_token } = await authResponse.json();

// Make API request with store header
const response = await fetch(
  "http://localhost:8000/api/v1/inventory/medicines/",
  {
    headers: {
      Authorization: `Bearer ${access_token}`,
      "Content-Type": "application/json",
      "X-Store-Code": "MAIN001",
    },
  }
);
```

### Axios

```javascript
import axios from "axios";

// Get auth token
const authResponse = await axios.post("http://localhost:5001/auth/login", {
  email: "staff@pharm.com",
});

// Make API request
const response = await axios.get(
  "http://localhost:8000/api/v1/inventory/medicines/",
  {
    headers: {
      Authorization: `Bearer ${authResponse.data.access_token}`,
      "X-Store-Code": "MAIN001",
    },
  }
);
```

### React Hook Example

```javascript
import { useState, useEffect } from "react";

function usePharmacyAPI() {
  const [token, setToken] = useState(null);
  const [storeCode, setStoreCode] = useState("MAIN001");

  const login = async () => {
    const response = await fetch("http://localhost:5001/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "staff@pharm.com" }),
    });
    const data = await response.json();
    setToken(data.access_token);
  };

  const apiRequest = async (endpoint) => {
    if (!token) throw new Error("Not authenticated");

    const response = await fetch(`http://localhost:8000/api/v1/${endpoint}`, {
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "X-Store-Code": storeCode,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.status}`);
    }

    return response.json();
  };

  return { login, apiRequest, setStoreCode };
}
```

## Common Error Messages

| Error                     | Meaning                     | Solution                       |
| ------------------------- | --------------------------- | ------------------------------ |
| `Store context required`  | Missing X-Store-Code header | Add the header to your request |
| `Invalid store code`      | Store code doesn't exist    | Use a valid store code         |
| `Authentication required` | Missing or invalid token    | Get a valid auth token         |
| `No active subscription`  | Tenant subscription issue   | Check tenant subscription      |

## Next Steps

1. Run the simple test: `python simple_test.py`
2. Check the debug output in your Django console
3. If tests pass, try the comprehensive test: `python test_store_header.py`
4. Integrate the store header into your frontend application
