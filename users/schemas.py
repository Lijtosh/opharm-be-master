from drf_yasg import openapi

# User Schemas
USER_LIST_RESPONSE = openapi.Response(
    description="List of users retrieved successfully",
    examples={
        "application/json": {
            "count": 5,
            "next": None,
            "previous": None,
            "results": [
                {
                    "id": "uuid-string",
                    "email": "john@pharmacy.com",
                    "name": "John Doe",
                    "role": "admin",
                    "role_name": "Administrator",
                    "is_active": True,
                    "created_at": "2024-01-15T10:30:00Z",
                    "stores": [
                        {
                            "store": "uuid-string",
                            "store_name": "Main Store",
                            "store_address": "123 Main Street"
                        }
                    ]
                }
            ]
        }
    }
)

USER_CREATE_RESPONSE = openapi.Response(
    description="User created successfully",
    examples={
        "application/json": {
            "id": "uuid-string",
            "email": "jane@pharmacy.com",
            "name": "Jane Smith",
            "role": "staff",
            "role_name": "Staff Member",
            "is_active": True,
            "stores": [
                {
                    "store": "uuid-string",
                    "store_name": "Main Store",
                    "store_address": "123 Main Street"
                }
            ]
        }
    }
)

# Role Schemas
ROLE_LIST_RESPONSE = openapi.Response(
    description="List of roles retrieved successfully",
    examples={
        "application/json": [
            {
                "code": "admin",
                "display_name": "Administrator",
                "is_active": True
            },
            {
                "code": "manager",
                "display_name": "Store Manager",
                "is_active": True
            },
            {
                "code": "staff",
                "display_name": "Staff Member",
                "is_active": True
            }
        ]
    }
)

# Staff Invitation Schemas
INVITATION_LIST_RESPONSE = openapi.Response(
    description="List of staff invitations retrieved successfully",
    examples={
        "application/json": {
            "count": 3,
            "next": None,
            "previous": None,
            "results": [
                {
                    "id": "uuid-string",
                    "email": "newstaff@pharmacy.com",
                    "name": "New Staff Member",
                    "role": "staff",
                    "status": "pending",
                    "expires_at": "2024-01-22T10:30:00Z",
                    "created_at": "2024-01-15T10:30:00Z",
                    "invited_by": {
                        "id": "uuid-string",
                        "name": "John Doe"
                    }
                }
            ]
        }
    }
)

INVITATION_CREATE_RESPONSE = openapi.Response(
    description="Staff invitation created successfully",
    examples={
        "application/json": {
            "invitation_id": "uuid-string",
            "email": "newstaff@pharmacy.com",
            "status": "pending",
            "message": "Invitation sent successfully",
            "expires_at": "2024-01-22T10:30:00Z"
        }
    }
)

INVITATION_ACCEPT_RESPONSE = openapi.Response(
    description="Staff invitation accepted successfully",
    examples={
        "application/json": {
            "message": "Invitation accepted successfully",
            "user_id": "uuid-string",
            "role": "Staff Member",
            "stores": [
                {
                    "id": "uuid-string",
                    "name": "Main Store"
                }
            ]
        }
    }
)

# Common Parameters
USER_STORE_PARAMETER = openapi.Parameter(
    'store',
    openapi.IN_QUERY,
    description="Filter users by store ID",
    type=openapi.TYPE_STRING,
    format=openapi.FORMAT_UUID,
    required=False
)

USER_ROLE_PARAMETER = openapi.Parameter(
    'role',
    openapi.IN_QUERY,
    description="Filter users by role",
    type=openapi.TYPE_STRING,
    required=False
)

USER_IS_ACTIVE_PARAMETER = openapi.Parameter(
    'is_active',
    openapi.IN_QUERY,
    description="Filter users by active status",
    type=openapi.TYPE_BOOLEAN,
    required=False
)

INVITATION_STATUS_PARAMETER = openapi.Parameter(
    'status',
    openapi.IN_QUERY,
    description="Filter invitations by status",
    type=openapi.TYPE_STRING,
    enum=['pending', 'accepted', 'expired', 'cancelled'],
    required=False
)

INVITATION_EMAIL_PARAMETER = openapi.Parameter(
    'email',
    openapi.IN_QUERY,
    description="Filter invitations by email",
    type=openapi.TYPE_STRING,
    required=False
) 