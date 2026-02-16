# Admin Dashboard Flows: Tenant & Subscription Management

## 🏢 Overview

This document outlines all the key flows and API interactions the frontend team needs to implement the admin dashboard for tracking tenants, usage, and subscriptions.

---

## 1. **Authentication & Session Management**

- **Admin Login**: OAuth2 or custom login → receive access token
- **Session Refresh**: Token refresh/renewal
- **Logout**: Invalidate session/token

---

## 2. **Tenant Management**

- **List Tenants**: `/api/v1/core/tenants/`
- **View Tenant Details**: `/api/v1/core/tenants/{id}/`
- **Create/Edit Tenant**: `/api/v1/core/tenants/` (POST/PUT)
- **Deactivate/Reactivate Tenant**: `/api/v1/core/tenants/{id}/` (PATCH)
- **View Tenant Users/Stores**: `/api/v1/users/?tenant={id}` `/api/v1/stores/?tenant={id}`
- **Impersonate Tenant**: (if supported, for support/debug)

---

## 3. **Subscription Plan Management**

- **List Plans**: `/api/v1/core/subscription-plans/`
- **Create/Edit Plan**: `/api/v1/core/subscription-plans/` (POST/PUT)
- **Activate/Deactivate Plan**: `/api/v1/core/subscription-plans/{id}/` (PATCH)
- **View Plan Usage**: (tenants on each plan)

---

## 4. **Tenant Subscription Management**

- **List All Subscriptions**: `/api/v1/core/tenant-subscriptions/`
- **View Subscription Details**: `/api/v1/core/tenant-subscriptions/{id}/`
- **Change Tenant Plan**: `/api/v1/core/tenant-subscriptions/{id}/` (PATCH/PUT)
- **View Subscription Status**: (active, trial, past due, canceled, expired)
- **View Usage vs. Limits**: (users, stores, features)

---

## 5. **Payment Tracking**

- **List All Payments**: `/api/v1/core/subscription-payments/`
- **View Payment Details**: `/api/v1/core/subscription-payments/{id}/`
- **Filter by Tenant/Status/Date**: (query params)
- **Manual Payment Entry/Adjustment**: (if needed)

---

## 6. **Usage Analytics**

- **Tenant Usage Overview**: Users, stores, sales, inventory, API calls, etc.
- **Plan Distribution**: Number of tenants per plan
- **Revenue Analytics**: Total MRR, ARR, churn, etc.
- **Growth Metrics**: New tenants, upgrades, downgrades
- **Export Data**: CSV/Excel export for reporting

---

## 7. **Support & Actions**

- **Impersonate Tenant**: For troubleshooting
- **Send Notifications**: To tenants (email, in-app)
- **Suspend/Reactivate Tenant**: For non-payment or abuse
- **Audit Logs**: View all admin actions

---

## 8. **Security**

- **Role-Based Access**: Only superadmins can access admin dashboard
- **Audit Trail**: All admin actions logged
- **Sensitive Actions**: Require confirmation/multi-factor

---

## 📝 **Summary Table: Key Admin Flows**

| Flow                 | API Endpoint(s)                                               |
| -------------------- | ------------------------------------------------------------- |
| List Tenants         | `/api/v1/core/tenants/`                                       |
| View Tenant Details  | `/api/v1/core/tenants/{id}/`                                  |
| Manage Users/Stores  | `/api/v1/users/`, `/api/v1/stores/`                           |
| List Plans           | `/api/v1/core/subscription-plans/`                            |
| Manage Plans         | `/api/v1/core/subscription-plans/`                            |
| List Subscriptions   | `/api/v1/core/tenant-subscriptions/`                          |
| Manage Subscriptions | `/api/v1/core/tenant-subscriptions/`                          |
| List Payments        | `/api/v1/core/subscription-payments/`                         |
| Usage Analytics      | `/api/v1/core/tenants/`, `/api/v1/core/tenant-subscriptions/` |
| Support Actions      | (custom endpoints as needed)                                  |

---

**This document should be used as the master reference for all admin dashboard flows, API calls, and analytics logic.**
