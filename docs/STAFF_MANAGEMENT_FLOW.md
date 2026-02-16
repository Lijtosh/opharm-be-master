# Staff Management Flow Documentation

## 🏢 Overview

The pharmacy management system includes a comprehensive staff management system that allows administrators to add staff members, assign roles, manage store access, and handle staff invitations. This document outlines the complete flow for staff management operations.

## 👥 System Roles

### **Available Roles**

1. **Administrator** (`admin`)

   - Full system access
   - Can manage all users and stores
   - Can create staff invitations
   - Can assign any role to users

2. **Store Manager** (`manager`)

   - Manage specific stores
   - View store-specific reports
   - Manage inventory for assigned stores
   - Can view staff in their stores

3. **Staff Member** (`staff`)
   - Basic pharmacy operations
   - Access to assigned stores only
   - Can perform sales and inventory tasks
   - Limited administrative access

## 🔄 Staff Management Flows

### **Flow 1: Direct Staff Creation (Admin Only)**

#### **Step 1: Admin Creates Staff Account**

```
Admin → API → Create User → Assign Role & Stores
```

**Endpoint:** `POST /api/v1/users/`

**Request Body:**

```json
{
  "email": "jane@pharmacy.com",
  "name": "Jane Smith",
  "role": "staff",
  "store_ids": ["uuid-store-1", "uuid-store-2"],
  "is_active": true
}
```

**Response:**

```json
{
  "id": "uuid-user-id",
  "email": "jane@pharmacy.com",
  "name": "Jane Smith",
  "role": "staff",
  "role_name": "Staff Member",
  "is_active": true,
  "stores": [
    {
      "store": "uuid-store-1",
      "store_name": "Main Store",
      "store_address": "123 Main Street"
    }
  ]
}
```

#### **Step 2: Staff Authentication**

- Staff member uses OAuth2 authentication
- System validates their email matches the created account
- Staff gains access to assigned stores and role permissions

### **Flow 2: Staff Invitation System**

#### **Step 1: Admin Creates Invitation**

```
Admin → Create Invitation → Send Email → Staff Receives Invitation
```

**Endpoint:** `POST /api/v1/invitations/`

**Request Body:**

```json
{
  "email": "newstaff@pharmacy.com",
  "name": "New Staff Member",
  "role": "staff",
  "store_ids": ["uuid-store-1"],
  "message": "Welcome to our pharmacy team!"
}
```

**Response:**

```json
{
  "invitation_id": "uuid-invitation-id",
  "email": "newstaff@pharmacy.com",
  "status": "pending",
  "message": "Invitation sent successfully",
  "expires_at": "2024-01-22T10:30:00Z"
}
```

#### **Step 2: Invitation Email (TODO)**

```python
# Email template would include:
# - Invitation link with token
# - Role and store assignments
# - Expiry date
# - Welcome message
```

#### **Step 3: Staff Accepts Invitation**

```
Staff → Click Invitation Link → OAuth2 Login → Accept Invitation → Account Created
```

**Endpoint:** `POST /api/v1/invitations/{invitation_id}/accept/`

**Response:**

```json
{
  "message": "Invitation accepted successfully",
  "user_id": "uuid-user-id",
  "role": "Staff Member",
  "stores": [
    {
      "id": "uuid-store-1",
      "name": "Main Store"
    }
  ]
}
```

## 🔧 API Endpoints

### **User Management**

#### **1. List Users** `GET /api/v1/users/`

- **Admin**: Can see all users in tenant
- **Staff**: Can only see themselves
- **Filters**: `store`, `role`, `is_active`

#### **2. Create User** `POST /api/v1/users/`

- **Admin Only**: Creates new staff account
- **Auto-assigns**: Tenant from admin's tenant

#### **3. Update User** `PUT /api/v1/users/{id}/`

- **Admin**: Can update any user in tenant
- **Staff**: Can only update their own profile
- **Prevents**: Self-role change to admin

#### **4. Deactivate User** `PATCH /api/v1/users/{id}/deactivate/`

- **Admin Only**: Deactivates user account
- **Prevents**: Self-deactivation

#### **5. Activate User** `PATCH /api/v1/users/{id}/activate/`

- **Admin Only**: Reactivates user account

#### **6. User Stores** `GET /api/v1/users/{id}/stores/`

- **Admin**: Can view any user's stores
- **Staff**: Can only view their own stores

### **Role Management**

#### **1. List Roles** `GET /api/v1/roles/`

- **All Users**: View available roles
- **Read-only**: No role creation/modification

### **Invitation Management**

#### **1. List Invitations** `GET /api/v1/invitations/`

- **Admin**: All invitations in tenant
- **Staff**: Only invitations they sent
- **Filters**: `status`, `email`

#### **2. Create Invitation** `POST /api/v1/invitations/`

- **Admin Only**: Creates new invitation
- **Auto-generates**: Token and expiry date

#### **3. Accept Invitation** `POST /api/v1/invitations/{id}/accept/`

- **Any User**: Accept invitation if email matches
- **Creates**: New user account with role and stores

#### **4. Cancel Invitation** `PATCH /api/v1/invitations/{id}/cancel/`

- **Admin Only**: Cancels pending invitation

#### **5. Resend Invitation** `POST /api/v1/invitations/{id}/resend/`

- **Admin Only**: Extends expiry and regenerates token

## 🔐 Security & Permissions

### **Permission Matrix**

| Action                 | Admin | Manager | Staff |
| ---------------------- | ----- | ------- | ----- |
| View all users         | ✅    | ❌      | ❌    |
| Create users           | ✅    | ❌      | ❌    |
| Update any user        | ✅    | ❌      | ❌    |
| Update own profile     | ✅    | ✅      | ✅    |
| Deactivate users       | ✅    | ❌      | ❌    |
| Create invitations     | ✅    | ❌      | ❌    |
| Accept invitations     | ✅    | ✅      | ✅    |
| View all stores        | ✅    | ❌      | ❌    |
| Access assigned stores | ✅    | ✅      | ✅    |

### **Data Isolation**

- **Tenant-based**: Users can only access their tenant's data
- **Store-based**: Users can only access their assigned stores
- **Role-based**: Permissions based on user role
- **Self-protection**: Users cannot modify their own admin status

## 📱 Frontend Integration Examples

### **1. Admin Dashboard - User Management**

```javascript
// List all users
const users = await fetch("/api/v1/users/", {
  headers: { Authorization: `Bearer ${token}` },
});

// Create new staff member
const newUser = await fetch("/api/v1/users/", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    email: "newstaff@pharmacy.com",
    name: "New Staff Member",
    role: "staff",
    store_ids: ["uuid-store-1"],
    is_active: true,
  }),
});

// Update user role
const updateUser = await fetch("/api/v1/users/uuid-user-id/", {
  method: "PUT",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    role: "manager",
    store_ids: ["uuid-store-1", "uuid-store-2"],
  }),
});
```

### **2. Staff Invitation Flow**

```javascript
// Create invitation
const invitation = await fetch("/api/v1/invitations/", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    email: "invite@pharmacy.com",
    name: "Invited Staff",
    role: "staff",
    store_ids: ["uuid-store-1"],
    message: "Welcome to our team!",
  }),
});

// Accept invitation (from invitation email)
const acceptInvitation = await fetch(
  "/api/v1/invitations/uuid-invitation-id/accept/",
  {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  }
);
```

### **3. User Profile Management**

```javascript
// Update own profile
const updateProfile = await fetch("/api/v1/users/uuid-user-id/", {
  method: "PUT",
  headers: {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    name: "Updated Name",
    email: "updated@pharmacy.com",
  }),
});

// View accessible stores
const stores = await fetch("/api/v1/users/uuid-user-id/stores/", {
  headers: { Authorization: `Bearer ${token}` },
});
```

## 🎯 Best Practices

### **1. User Creation**

- Always validate email uniqueness
- Assign appropriate roles based on responsibilities
- Grant store access based on work location
- Set reasonable default permissions

### **2. Role Assignment**

- Follow principle of least privilege
- Regularly review role assignments
- Document role responsibilities
- Provide role-based training

### **3. Invitation Management**

- Set reasonable expiry times (7 days default)
- Include clear welcome messages
- Track invitation status
- Provide resend functionality

### **4. Security**

- Validate all user inputs
- Implement proper error handling
- Log all user management actions
- Regular security audits

## 🔄 Workflow Examples

### **Scenario 1: New Store Manager**

1. **Admin creates invitation** for store manager role
2. **Invitation sent** via email with store assignments
3. **Manager accepts invitation** and creates account
4. **Manager gains access** to assigned stores
5. **Manager can manage** staff in their stores

### **Scenario 2: Staff Role Change**

1. **Admin updates user** role from staff to manager
2. **Admin assigns** additional stores to manager
3. **System updates** user permissions automatically
4. **Manager gains** new store access and permissions

### **Scenario 3: Staff Deactivation**

1. **Admin deactivates** staff member account
2. **Staff loses access** to all stores immediately
3. **Admin can reactivate** account if needed
4. **System maintains** audit trail of changes

## 📊 Monitoring & Analytics

### **User Activity Tracking**

- Login/logout events
- Role changes
- Store access patterns
- Permission usage

### **Invitation Analytics**

- Invitation acceptance rates
- Time to acceptance
- Expired invitations
- Role distribution

### **Security Monitoring**

- Failed login attempts
- Unauthorized access attempts
- Role escalation attempts
- Cross-tenant access attempts

This staff management system provides comprehensive user administration capabilities while maintaining security and data isolation across tenants and stores.
