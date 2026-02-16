from drf_spectacular.utils import OpenApiExample, OpenApiResponse, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers


# -------------------------------
# Serializers
# -------------------------------

class SignupRequestSerializer(serializers.Serializer):
    tenant_name = serializers.CharField(help_text="Name of the tenant/business")
    store_name = serializers.CharField(help_text="Name of the store")
    address = serializers.CharField(required=False, help_text="Business address")
    phone = serializers.CharField(required=False, help_text="Contact phone number")


class SignupResponseSerializer(serializers.Serializer):
    message = serializers.CharField(help_text="Success message")
    tenant_id = serializers.UUIDField(help_text="UUID of the created tenant")
    user_id = serializers.UUIDField(help_text="UUID of the created user")
    store_id = serializers.UUIDField(help_text="UUID of the created store")
    user_role = serializers.CharField(help_text="User role code for dashboard redirect")
    tenant_info = serializers.DictField(help_text="Additional tenant information")


class SubscriptionPlanDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField(help_text="Plan ID")
    name = serializers.CharField(help_text="Plan name")
    tier = serializers.CharField(help_text="Plan tier")
    price_per_month = serializers.DecimalField(max_digits=8, decimal_places=2, help_text="Monthly price")
    included_users = serializers.IntegerField(help_text="Included users")
    included_stores = serializers.IntegerField(help_text="Included stores")
    extra_user_price = serializers.DecimalField(max_digits=8, decimal_places=2, help_text="Extra user price")
    extra_store_price = serializers.DecimalField(max_digits=8, decimal_places=2, help_text="Extra store price")
    features = serializers.DictField(help_text="Plan features")
    is_active = serializers.BooleanField(help_text="Plan active status")
    description = serializers.CharField(help_text="Plan description")

class TenantSubscriptionDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField(help_text="Subscription ID")
    tenant = serializers.UUIDField(help_text="Tenant ID")
    tenant_name = serializers.CharField(help_text="Tenant name")
    plan = SubscriptionPlanDetailSerializer(help_text="Subscription plan details")
    status = serializers.CharField(help_text="Subscription status")
    current_period_start = serializers.DateTimeField(help_text="Current period start")
    current_period_end = serializers.DateTimeField(help_text="Current period end")
    users_limit = serializers.IntegerField(help_text="User limit")
    stores_limit = serializers.IntegerField(help_text="Store limit")
    extra_users = serializers.IntegerField(help_text="Extra users")
    extra_stores = serializers.IntegerField(help_text="Extra stores")
    next_billing_date = serializers.DateTimeField(help_text="Next billing date")
    last_payment_amount = serializers.DecimalField(max_digits=8, decimal_places=2, help_text="Last payment amount")
    last_payment_date = serializers.DateTimeField(help_text="Last payment date")
    created_at = serializers.DateTimeField(help_text="Created at")
    updated_at = serializers.DateTimeField(help_text="Updated at")

class UserStoreDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField(help_text="Store ID")
    name = serializers.CharField(help_text="Store name")
    address = serializers.CharField(help_text="Store address")
    phone = serializers.CharField(help_text="Store phone")

class TenantDetailSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField(help_text="Tenant ID")
    tenant_name = serializers.CharField(help_text="Tenant name")
    schema_name = serializers.CharField(help_text="Schema name")
    user_stores = UserStoreDetailSerializer(many=True, help_text="User stores")
    subscription = TenantSubscriptionDetailSerializer(help_text="Subscription details", allow_null=True)

class UserDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField(help_text="User ID")
    email = serializers.EmailField(help_text="User email")
    name = serializers.CharField(help_text="User name")

class UserProfileResponseSerializer(serializers.Serializer):
    user = UserDetailSerializer(help_text="User profile information")
    tenant = TenantDetailSerializer(help_text="Tenant information including subscription details")

class UsageTrackingResponseSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField(help_text="Tenant ID")
    tenant_name = serializers.CharField(help_text="Tenant name")
    subscription = serializers.DictField(help_text="Subscription information")
    usage = serializers.DictField(help_text="Usage analytics")
    limits = serializers.DictField(help_text="Current limits")
    next_billing = serializers.DateTimeField(help_text="Next billing date", allow_null=True)
    last_updated = serializers.DateTimeField(help_text="Last updated timestamp")


class AuthStatusResponseSerializer(serializers.Serializer):
    authenticated = serializers.BooleanField(help_text="Whether user is authenticated")
    requires_signup = serializers.BooleanField(help_text="Whether user needs to complete signup")
    user_id = serializers.UUIDField(required=False, help_text="UUID of the authenticated user")
    tenant_id = serializers.UUIDField(required=False, help_text="UUID of the user's tenant")
    oauth_user = serializers.DictField(required=False, help_text="OAuth user data for signup")


class TenantMigrateResponseSerializer(serializers.Serializer):
    message = serializers.CharField(help_text="Migration status message")


class ErrorResponseSerializer(serializers.Serializer):
    error = serializers.CharField(help_text="Error message")


# -------------------------------
# Responses
# -------------------------------

SIGNUP_RESPONSE_SCHEMA = OpenApiResponse(
    response=SignupResponseSerializer,
    description="Tenant created successfully",
    examples=[
        OpenApiExample(
            name="Signup Success",
            value={
                "message": "Tenant created successfully",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001", 
                "store_id": "550e8400-e29b-41d4-a716-446655440002",
                "tenant_info": {
                    "tenant_name": "City Pharmacy",
                    "store_name": "Main Branch"
                }
            }
        )
    ]
)

USER_PROFILE_RESPONSE_SCHEMA = OpenApiResponse(
    response=UserProfileResponseSerializer,
    description="User profile retrieved successfully",
    examples=[
        OpenApiExample(
            name="User Profile",
            value={
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "email": "user@example.com",
                    "name": "John Doe"
                },
                "tenant": {
                    "tenant_id": "550e8400-e29b-41d4-a716-446655440001",
                    "tenant_name": "City Pharmacy",
                    "schema_name": "city_pharmacy_12345",
                    "user_stores": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440002",
                            "name": "Main Branch",
                            "address": "123 Main St",
                            "phone": "+1234567890"
                        }
                    ],
                    "subscription": {
                        "id": "550e8400-e29b-41d4-a716-446655440003",
                        "tenant": "550e8400-e29b-41d4-a716-446655440001",
                        "tenant_name": "City Pharmacy",
                        "plan": {
                            "id": "550e8400-e29b-41d4-a716-446655440004",
                            "name": "Professional Plan",
                            "tier": "tier2",
                            "price_per_month": "99.00",
                            "included_users": 5,
                            "included_stores": 2,
                            "extra_user_price": "10.00",
                            "extra_store_price": "20.00",
                            "features": {"inventory": True, "sales": True},
                            "is_active": True,
                            "description": "Professional pharmacy management"
                        },
                        "status": "active",
                        "current_period_start": "2024-01-01T00:00:00Z",
                        "current_period_end": "2024-02-01T00:00:00Z",
                        "users_limit": 5,
                        "stores_limit": 2,
                        "extra_users": 0,
                        "extra_stores": 0,
                        "next_billing_date": "2024-02-01T00:00:00Z",
                        "last_payment_amount": "99.00",
                        "last_payment_date": "2024-01-01T00:00:00Z",
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z"
                    }
                }
            }
        )
    ]
)

AUTH_STATUS_RESPONSE_SCHEMA = OpenApiResponse(
    response=AuthStatusResponseSerializer,
    description="Authentication status checked",
    examples=[
        OpenApiExample(
            name="Authenticated User",
            value={
                "authenticated": True,
                "requires_signup": False,
                "user_id": "550e8400-e29b-41d4-a716-446655440000",
                "tenant_id": "550e8400-e29b-41d4-a716-446655440001"
            }
        ),
        OpenApiExample(
            name="Requires Signup",
            value={
                "authenticated": True,
                "requires_signup": True,
                "oauth_user": {
                    "email": "newuser@example.com",
                    "name": "New User",
                    "sub": "oauth_sub_id"
                }
            }
        ),
        OpenApiExample(
            name="Not Authenticated",
            value={
                "authenticated": False,
                "requires_signup": False
            }
        )
    ]
)

TENANT_MIGRATE_RESPONSE_SCHEMA = OpenApiResponse(
    response=TenantMigrateResponseSerializer,
    description="Migration completed successfully",
    examples=[
        OpenApiExample(
            name="Migration Complete",
            value={
                "message": "Migration completed for City Pharmacy"
            }
        )
    ]
)

ERROR_RESPONSE_SCHEMA = OpenApiResponse(
    response=ErrorResponseSerializer,
    description="Error response",
    examples=[
        OpenApiExample(
            name="Error Example",
            value={
                "error": "An error occurred"
            }
        )
    ]
)

# -------------------------------
# Common Responses
# -------------------------------

UNAUTHORIZED_RESPONSE = OpenApiResponse(
    description="Unauthorized - Authentication required",
    response=ErrorResponseSerializer,
    examples=[
        OpenApiExample(
            name="Unauthorized",
            value={"error": "Authentication required"}
        )
    ]
)

BAD_REQUEST_RESPONSE = OpenApiResponse(
    description="Bad Request - Invalid data provided",
    response=ErrorResponseSerializer,
    examples=[
        OpenApiExample(
            name="Bad Request",
            value={"error": "Invalid data provided"}
        )
    ]
)

FORBIDDEN_RESPONSE = OpenApiResponse(
    description="Forbidden - Insufficient permissions",
    response=ErrorResponseSerializer,
    examples=[
        OpenApiExample(
            name="Forbidden",
            value={"error": "Insufficient permissions"}
        )
    ]
)

NOT_FOUND_RESPONSE = OpenApiResponse(
    description="Not Found - Resource not found",
    response=ErrorResponseSerializer,
    examples=[
        OpenApiExample(
            name="Not Found",
            value={"error": "Resource not found"}
        )
    ]
)

INTERNAL_SERVER_ERROR_RESPONSE = OpenApiResponse(
    description="Internal Server Error",
    response=ErrorResponseSerializer,
    examples=[
        OpenApiExample(
            name="Internal Server Error",
            value={"error": "Internal server error occurred"}
        )
    ]
)

# -------------------------------
# Parameters
# -------------------------------

PAGE_PARAMETER = OpenApiParameter(
    name='page',
    type=OpenApiTypes.INT,
    location=OpenApiParameter.QUERY,
    description="Page number for pagination",
    required=False
)

SEARCH_PARAMETER = OpenApiParameter(
    name='search',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    description="Search term",
    required=False
)

AUTHORIZATION_PARAMETER = OpenApiParameter(
    name='Authorization',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.HEADER,
    description="Bearer token required",
    required=True
)
