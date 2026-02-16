from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.db import connection
from django.core.management import call_command
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from .models import Tenant, Store, Role, SubscriptionPlan, TenantSubscription, SubscriptionPayment
from .serializers import (
    TenantSerializer, StoreSerializer, RoleSerializer,
    SubscriptionPlanSerializer, TenantSubscriptionSerializer,
    SubscriptionPaymentSerializer, SignupSerializer, UserProfileSerializer,
    CheckoutSessionSerializer
)
from .schemas import UsageTrackingResponseSerializer
from .services import SignupService, TenantService, SubscriptionPaymentService, PaymentServiceError, CheckoutSessionService
from .microservice_client import PaymentGatewayError
from django.conf import settings
from .authentication import SignupRequiredAuthentication
from .store_context import StoreContext
from .schemas import (
    SignupRequestSerializer,
    SignupResponseSerializer,
    UserProfileResponseSerializer,
    AuthStatusResponseSerializer,
    TenantMigrateResponseSerializer,
    ErrorResponseSerializer,
    UNAUTHORIZED_RESPONSE,
    BAD_REQUEST_RESPONSE,
    INTERNAL_SERVER_ERROR_RESPONSE,
    PAGE_PARAMETER,
    SEARCH_PARAMETER
)
from .services import BillingService
from decimal import Decimal
from datetime import datetime
from django.utils import timezone
from .models import Invoice
from datetime import timedelta, datetime
import uuid
import logging
import time

logger = logging.getLogger(__name__)


@extend_schema(
    methods=['POST'],
    request=SignupRequestSerializer,
    responses={
        201: SignupResponseSerializer,
        400: BAD_REQUEST_RESPONSE,
        401: UNAUTHORIZED_RESPONSE,
        500: INTERNAL_SERVER_ERROR_RESPONSE
    },
    description="Complete tenant setup for new authenticated user. Requires valid OAuth token."
)
@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    """Complete tenant setup for new authenticated user"""
    if not hasattr(request, 'oauth_user_data'):
        return Response({'error': 'OAuth authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    # Convert SignupRequestSerializer data to SignupSerializer format

    print(request.data)
    signup_data = {
        'business_name': request.data.get('tenant_name'),
        'store_name': request.data.get('store_name'),
        'address': request.data.get('address'),
        'phone': request.data.get('phone'),
        'owner_name': request.oauth_user_data.get('username')
    }
    
    serializer = SignupSerializer(data=signup_data)
    print(f"dta: {signup_data}, user: {request.oauth_user_data}")
    if serializer.is_valid():
        try:
            result = SignupService.create_tenant_with_admin(
                oauth_user_data=request.oauth_user_data,
                signup_data=serializer.validated_data
            )

            print("result")
            user_role = result['user'].role.code if result['user'].role else 'admin'
            return Response({
                'message': 'Tenant created successfully',
                'tenant_id': str(result['tenant'].id),
                'user_id': str(result['user'].id),
                'store_id': str(result['store'].id),
                'user_role': user_role,
                'subscription': TenantSubscriptionSerializer(result['subscription']).data,
                'tenant_info': TenantService.get_tenant_info(result['user'])
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': f'Signup failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    else:
        print(serializer.errors)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    methods=['GET'],
    responses={
        200: UserProfileResponseSerializer,
        401: UNAUTHORIZED_RESPONSE,
    },
    description="Get current user profile and tenant information"
)
@api_view(['GET'])
def user_profile(request):
    """Get current user profile and tenant information"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    user_data = UserProfileSerializer(request.user).data
    tenant_info = TenantService.get_tenant_info(request.user)
    return Response({'user': user_data, 'tenant': tenant_info})


@extend_schema(
    methods=['GET'],
    responses={200: AuthStatusResponseSerializer},
    description="Check authentication status and signup requirements"
)
@api_view(['GET'])
@permission_classes([AllowAny])
def auth_status(request):
    """Check authentication status and signup requirements"""
    # Check if user requires signup (this happens before user is created)
    if hasattr(request, 'requires_signup') and request.requires_signup:
        return Response({
            'authenticated': True,
            'requires_signup': True,
            'oauth_user': {
                'email': request.oauth_user_data.get('email'),
                'name': request.oauth_user_data.get('name'),
                'sub': request.oauth_user_data.get('sub')
            }
        })

    # Check if user is authenticated
    if hasattr(request, 'user') and request.user:
        return Response({
            'authenticated': True,
            'requires_signup': False,
            'user_id': str(request.user.id),
            'tenant_id': str(request.user.tenant.id)
        })

    # No authentication
    return Response({'authenticated': False, 'requires_signup': False})


@extend_schema(
    tags=['Tenants'],
    description="ViewSet for managing tenants. Provides CRUD operations for tenant management."
)
class TenantViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing tenants.
    Provides CRUD operations for tenant management including creation,
    retrieval, updating, and deletion of tenant records.
    """
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        description="Create a new tenant (disabled - use signup endpoint)",
        responses={
            405: OpenApiResponse(description="Method Not Allowed - Use signup endpoint for tenant creation")
        }
    )
    def create(self, request):
        return Response(
            {'error': 'Use signup endpoint for tenant creation'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    @extend_schema(
        responses={
            200: TenantMigrateResponseSerializer,
            500: INTERNAL_SERVER_ERROR_RESPONSE,
        },
        description="Run database migrations for a specific tenant"
    )
    @action(detail=True, methods=['post'])
    def migrate(self, request, pk=None):
        tenant = self.get_object()
        try:
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{tenant.schema_name}"')
                call_command('migrate', verbosity=1, interactive=False)
            return Response({'message': f'Migration completed for {tenant.name}'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    tags=['Stores'],
    description="ViewSet for managing stores. Handles store information and user access control."
)
class StoreViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing stores.
    Handles store information and user access control for multi-store
    pharmacy operations.
    """
    queryset = Store.objects.all()
    serializer_class = StoreSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user and hasattr(self.request.user, 'tenant'):
            return Store.objects.filter(
                tenant=self.request.user.tenant,
                userstore__user=self.request.user
            )
        return Store.objects.none()


@extend_schema(
    tags=['Roles'],
    description="ViewSet for managing user roles. Provides read-only access to role information."
)
class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.filter(is_active=True)
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    tags=['Subscriptions'],
    description="ViewSet for managing subscription plans. Admin-only access."
)
class SubscriptionPlanViewSet(viewsets.ModelViewSet):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsAdminUser]


@extend_schema(
    tags=['Subscriptions'],
    description="Public endpoint for viewing available subscription plans."
)
class PublicSubscriptionPlanViewSet(viewsets.ReadOnlyModelViewSet):
    """Public viewset for viewing subscription plans without authentication."""
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = []  # No authentication required
    pagination_class = None  # Return all plans


@extend_schema(
    tags=['Subscriptions'],
    description="ViewSet for managing tenant subscriptions."
)
class TenantSubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = TenantSubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'tenant') and user.tenant:
            return TenantSubscription.objects.filter(tenant=user.tenant)
        return TenantSubscription.objects.all()

    @extend_schema(
        summary="Get current subscription",
        description="Get current tenant's subscription details with usage information",
        responses={
            200: OpenApiResponse(
                description="Current subscription retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Current Subscription",
                        value={
                            "subscription": {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "status": "active",
                                "current_period_start": "2024-01-01T00:00:00Z",
                                "current_period_end": "2024-02-01T00:00:00Z",
                                "users_limit": 5,
                                "stores_limit": 2,
                                "extra_users": 0,
                                "extra_stores": 0,
                                "next_billing_date": "2024-02-01T00:00:00Z",
                                "last_payment_amount": "29.99",
                                "last_payment_date": "2024-01-01T00:00:00Z",
                                "plan": {
                                    "id": "550e8400-e29b-41d4-a716-446655440001",
                                    "name": "Basic Plan",
                                    "tier": "tier1",
                                    "price_per_month": "29.99",
                                    "included_users": 5,
                                    "included_stores": 2
                                },
                                "tenant": {
                                    "id": "550e8400-e29b-41d4-a716-446655440002",
                                    "name": "Test Pharmacy"
                                }
                            },
                            "usage": {
                                "current_users": 3,
                                "current_stores": 1,
                                "user_usage_percentage": 60,
                                "store_usage_percentage": 50
                            }
                        }
                    )
                ]
            ),
            404: OpenApiResponse(description="No subscription found")
        }
    )
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current tenant's subscription details with usage information"""
        if not request.user.tenant:
            return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

        try:
            subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
        except TenantSubscription.DoesNotExist:
            return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

        # Calculate current usage
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        current_users = User.objects.filter(tenant=request.user.tenant, is_active=True).count()
        current_stores = Store.objects.filter(tenant=request.user.tenant, is_active=True).count()
        
        user_usage_percentage = (current_users / (subscription.users_limit + subscription.extra_users)) * 100 if (subscription.users_limit + subscription.extra_users) > 0 else 0
        store_usage_percentage = (current_stores / (subscription.stores_limit + subscription.extra_stores)) * 100 if (subscription.stores_limit + subscription.extra_stores) > 0 else 0

        response_data = {
            'subscription': TenantSubscriptionSerializer(subscription).data,
            'usage': {
                'current_users': current_users,
                'current_stores': current_stores,
                'user_usage_percentage': round(user_usage_percentage, 2),
                'store_usage_percentage': round(store_usage_percentage, 2)
            }
        }

        return Response(response_data, status=status.HTTP_200_OK)
    
    @extend_schema(
        summary="Get trial status",
        description="Get trial status with expiration details for current tenant",
        responses={
            200: OpenApiResponse(
                description="Trial status retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Active Trial",
                        value={
                            "is_trial": True,
                            "is_expired": False,
                            "is_active": True,
                            "status": "trial",
                            "current_period_end": "2024-01-16T10:30:00Z",
                            "days_remaining": 0,
                            "plan": {
                                "name": "Trial Plan",
                                "tier": "tier1"
                            }
                        }
                    ),
                    OpenApiExample(
                        name="Expired Trial",
                        value={
                            "is_trial": True,
                            "is_expired": True,
                            "is_active": False,
                            "status": "trial",
                            "current_period_end": "2024-01-15T10:30:00Z",
                            "days_remaining": 0,
                            "plan": {
                                "name": "Trial Plan",
                                "tier": "tier1"
                            }
                        }
                    )
                ]
            ),
            404: OpenApiResponse(description="No subscription found")
        }
    )
    @action(detail=False, methods=['get'])
    def trial_status(self, request):
        """Get trial status with expiration details"""
        if not request.user.tenant:
            return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
        except TenantSubscription.DoesNotExist:
            return Response({'error': 'No subscription found'}, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            'is_trial': subscription.status == 'trial',
            'is_expired': subscription.is_trial_expired(),
            'is_active': subscription.is_subscription_active(),
            'status': subscription.status,
            'current_period_end': subscription.current_period_end,
            'days_remaining': subscription.days_until_expiry(),
            'plan': {
                'name': subscription.plan.name,
                'tier': subscription.plan.tier
            }
        }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Subscription Payments'],
    description="ViewSet for managing subscription payments and processing payments through external service."
)
class SubscriptionPaymentViewSet(viewsets.ModelViewSet):
    serializer_class = SubscriptionPaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'tenant') and user.tenant:
            return SubscriptionPayment.objects.filter(tenant=user.tenant)
        return SubscriptionPayment.objects.all()

    # Removed process_payment action - using only checkout/confirm-payment/ endpoint

    @extend_schema(
        summary="Get payment history",
        description="Get payment history for current subscription with pagination",
        parameters=[
            {
                'name': 'page',
                'in': 'query',
                'description': 'Page number',
                'required': False,
                'schema': {'type': 'integer', 'default': 1}
            },
            {
                'name': 'page_size',
                'in': 'query',
                'description': 'Items per page (max 100)',
                'required': False,
                'schema': {'type': 'integer', 'default': 20}
            },
            {
                'name': 'status',
                'in': 'query',
                'description': 'Filter by payment status',
                'required': False,
                'schema': {'type': 'string', 'enum': ['completed', 'pending', 'failed', 'refunded', 'canceled']}
            },
            {
                'name': 'payment_method',
                'in': 'query',
                'description': 'Filter by payment method',
                'required': False,
                'schema': {'type': 'string'}
            }
        ],
        responses={
            200: OpenApiResponse(
                description="Payment history retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Payment History",
                        value={
                            "count": 5,
                            "next": None,
                            "previous": None,
                            "results": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440000",
                                    "amount": "29.99",
                                    "currency": "USD",
                                    "status": "completed",
                                    "payment_method": "stripe",
                                    "external_reference": "pi_1234567890",
                                    "paid_at": "2024-01-15T10:30:00Z",
                                    "created_at": "2024-01-15T10:29:45Z",
                                    "notes": "Monthly subscription payment",
                                    "invoice_number": "INV-001-2024"
                                }
                            ]
                        }
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get payment history for current subscription"""
        if not request.user.tenant:
            return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

        try:
            subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
        except TenantSubscription.DoesNotExist:
            return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

        # Get payments for this subscription
        payments = SubscriptionPayment.objects.filter(subscription=subscription)

        # Apply filters
        status_filter = request.query_params.get('status')
        if status_filter:
            payments = payments.filter(status=status_filter)

        payment_method_filter = request.query_params.get('payment_method')
        if payment_method_filter:
            payments = payments.filter(payment_method=payment_method_filter)

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = payments.count()
        paginated_payments = payments[start:end]

        # Prepare response
        response_data = {
            'count': total_count,
            'next': f"?page={page + 1}" if end < total_count else None,
            'previous': f"?page={page - 1}" if page > 1 else None,
            'results': SubscriptionPaymentSerializer(paginated_payments, many=True).data
        }

        return Response(response_data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Calculate subscription fees",
        description="Calculate subscription fees and charges for a given amount",
        parameters=[
            {
                'name': 'amount',
                'in': 'query',
                'description': 'Base amount for fee calculation',
                'required': True,
                'schema': {'type': 'string', 'format': 'decimal'}
            },
            {
                'name': 'payment_method',
                'in': 'query',
                'description': 'Payment method for fee calculation',
                'required': False,
                'schema': {'type': 'string', 'enum': ['wallet', 'mpesa', 'card'], 'default': 'wallet'}
            }
        ],
        responses={
            200: OpenApiResponse(
                description="Fees calculated successfully",
                examples=[
                    OpenApiExample(
                        name="Fee Calculation",
                        value={
                            "status": "success",
                            "message": "Subscription fees calculated successfully",
                            "data": {
                                "base_amount": "5000.00",
                                "payment_method": "mpesa",
                                "fee_breakdown": {
                                    "platform_fee": "0.00",
                                    "mpesa_fee": "25.00",
                                    "total_fees": "25.00"
                                },
                                "total_amount": "5025.00",
                                "currency": "KES",
                                "fee_percentage": "0.5",
                                "notes": [
                                    "Platform subscription payments have no platform fees",
                                    "M-Pesa charges apply for mobile payments"
                                ]
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Invalid parameters"),
            500: OpenApiResponse(description="Internal server error")
        }
    )
    @action(detail=False, methods=['get'])
    def calculate_fees(self, request):
        """Calculate subscription fees"""
        try:
            # Get query parameters
            amount = request.query_params.get('amount')
            payment_method = request.query_params.get('payment_method', 'wallet')
            
            if not amount:
                return Response({
                    'error': 'Amount is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Validate amount
            try:
                amount_decimal = Decimal(amount)
                if amount_decimal <= 0:
                    return Response({
                        'error': 'Amount must be positive'
                    }, status=status.HTTP_400_BAD_REQUEST)
            except (ValueError, TypeError):
                return Response({
                    'error': 'Invalid amount format'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Calculate fees
            payment_service = SubscriptionPaymentService()
            result = payment_service.calculate_fees(
                amount=amount_decimal,
                payment_method=payment_method
            )
            
            return Response(result, status=status.HTTP_200_OK)
            
        except PaymentServiceError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({
                'error': 'Invalid parameter format'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': 'Internal server error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




@extend_schema(
    tags=['Store Context'],
    description="ViewSet for managing store context. Provides endpoints for setting and managing current store context."
)
class StoreContextViewSet(viewsets.ViewSet):
    """ViewSet for managing store context"""
    
    @extend_schema(
        tags=['Store Context'],
        description="Set current store context for user",
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'store_code': {
                        'type': 'string',
                        'description': 'Store code to set as current'
                    }
                },
                'required': ['store_code']
            }
        },
        responses={
            200: OpenApiResponse(
                description="Store context set successfully",
                examples=[
                    OpenApiExample(
                        name="Success Example",
                        value={
                            "message": "Store context set successfully",
                            "store": {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Main Store",
                                "store_code": "MAIN001"
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Invalid store code"),
            404: OpenApiResponse(description="Store not found")
        }
    )
    @action(detail=False, methods=['post'])
    def set_current_store(self, request):
        """Set current store context via header (deprecated - use X-Store-Code header)"""
        return Response({
            'message': 'Store context should be set via X-Store-Code header',
            'error': 'Use X-Store-Code header instead of this endpoint'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @extend_schema(
        tags=['Store Context'],
        description="Get current store context for user",
        responses={
            200: OpenApiResponse(
                description="Current store context retrieved",
                examples=[
                    OpenApiExample(
                        name="Current Store Example",
                        value={
                            "store": {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Main Store",
                                "store_code": "MAIN001"
                            }
                        }
                    )
                ]
            ),
            404: OpenApiResponse(description="No store context set")
        }
    )
    @action(detail=False, methods=['get'])
    def get_current_store(self, request):
        """Get current store context from request"""
        store = getattr(request, 'current_store', None)
        if not store:
            return Response(
                {'error': 'No store context set. Please include X-Store-Code header.'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response({
            'store': {
                'id': str(store.id),
                'name': store.name,
                'store_code': store.store_code
            }
        })
    
    @extend_schema(
        tags=['Store Context'],
        description="Clear current store context for user",
        responses={
            200: OpenApiResponse(
                description="Store context cleared successfully",
                examples=[
                    OpenApiExample(
                        name="Success Example",
                        value={
                            "message": "Store context cleared successfully"
                        }
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['post'])
    def clear_current_store(self, request):
        """Clear current store context (deprecated - remove X-Store-Code header)"""
        return Response({
            'message': 'Store context should be cleared by removing X-Store-Code header',
            'error': 'Remove X-Store-Code header instead of using this endpoint'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @extend_schema(
        tags=['Store Context'],
        description="Get available stores for user",
        responses={
            200: OpenApiResponse(
                description="Available stores retrieved",
                examples=[
                    OpenApiExample(
                        name="Stores Example",
                        value={
                            "stores": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440000",
                                    "name": "Main Store",
                                    "store_code": "MAIN001"
                                },
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440001",
                                    "name": "Branch Store",
                                    "store_code": "BRANCH001"
                                }
                            ]
                        }
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def get_available_stores(self, request):
        """Get available stores for user"""
        if request.user.role_id == 'admin':
            # Admin can access all stores in tenant
            stores = Store.objects.filter(
                tenant=request.user.tenant,
                is_active=True
            )
        else:
            # Regular users can access their assigned stores
            stores = request.user.stores.filter(is_active=True)
        
        return Response({
            'stores': [
                {
                    'id': str(store.id),
                    'name': store.name,
                    'store_code': store.store_code
                }
                for store in stores
            ]
        })


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Usage tracking data retrieved successfully",
            response=UsageTrackingResponseSerializer,
            examples=[
                OpenApiExample(
                    name="Usage Tracking Example",
                    value={
                        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
                        "tenant_name": "City Pharmacy",
                        "subscription": {
                            "plan_name": "Professional Plan",
                            "status": "active",
                            "current_period": {
                                "start": "2024-01-01T00:00:00Z",
                                "end": "2024-02-01T00:00:00Z"
                            }
                        },
                        "usage": {
                            "users": {
                                "current": 3,
                                "limit": 5,
                                "extra": 0,
                                "percentage": 60,
                                "status": "within_limits"
                            },
                            "stores": {
                                "current": 2,
                                "limit": 2,
                                "extra": 0,
                                "percentage": 100,
                                "status": "at_limit"
                            },
                            "sales": {
                                "current_month": 150,
                                "last_month": 120,
                                "growth_percentage": 25
                            },
                            "inventory": {
                                "total_products": 500,
                                "low_stock_items": 15,
                                "expiring_soon": 8
                            }
                        },
                        "limits": {
                            "users_limit": 5,
                            "stores_limit": 2,
                            "extra_users": 0,
                            "extra_stores": 0
                        },
                        "next_billing": "2024-02-01T00:00:00Z",
                        "last_updated": "2024-01-15T10:30:00Z"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Not Found - Tenant or subscription not found")
    },
    description="Get detailed usage tracking information for current tenant"
)
@api_view(['GET'])
def usage_tracking(request):
    """Get detailed usage tracking information for current tenant"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    tenant = request.user.tenant
    
    try:
        subscription = TenantSubscription.objects.get(tenant=tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get current usage counts
    from users.models import User
    from core.models import Store
    from sales.models import Sale
    from inventory.models import MedicineFormulation, InventoryBatch
    
    current_users = User.objects.filter(tenant=tenant, is_active=True).count()
    current_stores = Store.objects.filter(tenant=tenant, is_active=True).count()
    
    # Get sales data for current month
    from django.utils import timezone
    from datetime import datetime, timedelta
    
    now = timezone.now()
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
    
    current_month_sales = Sale.objects.filter(
        store__tenant=tenant,
        created_at__gte=current_month_start
    ).count()
    
    last_month_sales = Sale.objects.filter(
        store__tenant=tenant,
        created_at__gte=last_month_start,
        created_at__lt=current_month_start
    ).count()
    
    # Calculate growth percentage
    growth_percentage = 0
    if last_month_sales > 0:
        growth_percentage = ((current_month_sales - last_month_sales) / last_month_sales) * 100
    
    # Get inventory data
    total_products = MedicineFormulation.objects.filter(medicine__tenant=tenant, is_active=True).count()
    
    # Get low stock items (you can adjust the threshold)
    low_stock_threshold = 10
    low_stock_items = InventoryBatch.objects.filter(
        store__tenant=tenant,
        quantity__lte=low_stock_threshold,
        quantity__gt=0
    ).count()
    
    # Get expiring soon items (within 30 days)
    expiring_soon = InventoryBatch.objects.filter(
        store__tenant=tenant,
        expiry_date__lte=now + timedelta(days=30),
        expiry_date__gt=now,
        quantity__gt=0
    ).count()
    
    # Calculate usage percentages
    users_percentage = (current_users / (subscription.users_limit + subscription.extra_users)) * 100 if (subscription.users_limit + subscription.extra_users) > 0 else 0
    stores_percentage = (current_stores / (subscription.stores_limit + subscription.extra_stores)) * 100 if (subscription.stores_limit + subscription.extra_stores) > 0 else 0
    
    # Determine status
    def get_usage_status(current, limit, extra):
        total_limit = limit + extra
        if current >= total_limit:
            return "at_limit"
        elif current >= total_limit * 0.8:  # 80% threshold
            return "approaching_limit"
        else:
            return "within_limits"
    
    usage_data = {
        "tenant_id": str(tenant.id),
        "tenant_name": tenant.name,
        "subscription": {
            "plan_name": subscription.plan.name,
            "status": subscription.status,
            "current_period": {
                "start": subscription.current_period_start.isoformat(),
                "end": subscription.current_period_end.isoformat()
            }
        },
        "usage": {
            "users": {
                "current": current_users,
                "limit": subscription.users_limit,
                "extra": subscription.extra_users,
                "percentage": round(users_percentage, 1),
                "status": get_usage_status(current_users, subscription.users_limit, subscription.extra_users)
            },
            "stores": {
                "current": current_stores,
                "limit": subscription.stores_limit,
                "extra": subscription.extra_stores,
                "percentage": round(stores_percentage, 1),
                "status": get_usage_status(current_stores, subscription.stores_limit, subscription.extra_stores)
            },
            "sales": {
                "current_month": current_month_sales,
                "last_month": last_month_sales,
                "growth_percentage": round(growth_percentage, 1)
            },
            "inventory": {
                "total_products": total_products,
                "low_stock_items": low_stock_items,
                "expiring_soon": expiring_soon
            }
        },
        "limits": {
            "users_limit": subscription.users_limit,
            "stores_limit": subscription.stores_limit,
            "extra_users": subscription.extra_users,
            "extra_stores": subscription.extra_stores
        },
        "next_billing": subscription.next_billing_date.isoformat() if subscription.next_billing_date else None,
        "last_updated": now.isoformat()
    }
    
    return Response(usage_data)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Billing calculation retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Billing Calculation Example",
                    value={
                        "billing_date": "2024-01-15",
                        "billing_period": {
                            "start": "2024-01-01T00:00:00Z",
                            "end": "2024-02-01T00:00:00Z"
                        },
                        "plan_details": {
                            "plan_name": "Professional Plan",
                            "plan_tier": "tier2",
                            "base_price": "29.99"
                        },
                        "usage_summary": {
                            "current_users": 3,
                            "included_users": 2,
                            "extra_users": 1,
                            "current_stores": 2,
                            "included_stores": 1,
                            "extra_stores": 1
                        },
                        "cost_breakdown": {
                            "base_plan": "29.99",
                            "extra_users": {
                                "quantity": 1,
                                "unit_price": "5.00",
                                "total": "5.00"
                            },
                            "extra_stores": {
                                "quantity": 1,
                                "unit_price": "10.00",
                                "total": "10.00"
                            },
                            "subtotal": "44.99",
                            "discount": "0.00",
                            "tax": {
                                "rate": "0.00",
                                "amount": "0.00"
                            },
                            "total": "44.99"
                        },
                        "currency": "USD",
                        "status": "calculated"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Calculate current subscription bill based on usage"
)
@api_view(['GET'])
def calculate_bill(request):
    """Calculate current subscription bill based on usage"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get billing date from query params or use current date
    billing_date_str = request.GET.get('billing_date')
    billing_date = None
    if billing_date_str:
        try:
            billing_date = datetime.strptime(billing_date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Invalid billing_date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)

    # Calculate bill
    bill_calculation = BillingService.calculate_subscription_bill(subscription, billing_date)
    
    return Response(bill_calculation)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Invoice generated successfully",
            examples=[
                OpenApiExample(
                    name="Invoice Example",
                    value={
                        "invoice_number": "INV-550e8400-20240115",
                        "tenant": {
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "City Pharmacy"
                        },
                        "subscription": {
                            "id": "550e8400-e29b-41d4-a716-446655440001",
                            "status": "active"
                        },
                        "billing_date": "2024-01-15",
                        "due_date": "2024-02-14",
                        "billing_period": {
                            "start": "2024-01-01T00:00:00Z",
                            "end": "2024-02-01T00:00:00Z"
                        },
                        "line_items": [
                            {
                                "description": "Professional Plan - Base Plan",
                                "quantity": 1,
                                "unit_price": "29.99",
                                "total": "29.99",
                                "type": "base_plan"
                            }
                        ],
                        "summary": {
                            "subtotal": "44.99",
                            "discount": "0.00",
                            "tax": "0.00",
                            "total": "44.99"
                        },
                        "currency": "USD",
                        "status": "draft"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Generate invoice for current subscription"
)
@api_view(['GET'])
def generate_invoice(request):
    """Generate invoice for current subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get billing date from query params or use current date
    billing_date_str = request.GET.get('billing_date')
    billing_date = None
    if billing_date_str:
        try:
            billing_date = datetime.strptime(billing_date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Invalid billing_date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)

    # Generate invoice
    invoice = BillingService.generate_invoice(subscription, billing_date)
    
    return Response(invoice)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Billing history retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Billing History Example",
                    value={
                        "history": [
                            {
                                "payment_id": "550e8400-e29b-41d4-a716-446655440002",
                                "amount": "44.99",
                                "currency": "USD",
                                "status": "completed",
                                "payment_method": "stripe",
                                "paid_at": "2024-01-15T10:30:00Z",
                                "created_at": "2024-01-15T10:30:00Z",
                                "notes": "Invoice: INV-550e8400-20240115"
                            }
                        ],
                        "total_payments": 1,
                        "total_amount": "44.99"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Get billing history for current subscription"
)
@api_view(['GET'])
def billing_history(request):
    """Get billing history for current subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get limit from query params
    limit = int(request.GET.get('limit', 12))
    
    # Get billing history
    history = BillingService.get_billing_history(subscription, limit)
    
    # Calculate totals
    total_payments = len(history)
    total_amount = sum(Decimal(str(payment['amount'])) for payment in history)
    
    return Response({
        'history': history,
        'total_payments': total_payments,
        'total_amount': str(total_amount)
    })


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Upcoming bills retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Upcoming Bills Example",
                    value={
                        "next_billing_date": "2024-02-01T00:00:00Z",
                        "upcoming_bills": [
                            {
                                "billing_date": "2024-02-01",
                                "amount": "44.99",
                                "currency": "USD"
                            }
                        ],
                        "current_balance": "0.00",
                        "payment_terms": "Net 30"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Get upcoming billing information"
)
@api_view(['GET'])
def upcoming_bills(request):
    """Get upcoming billing information"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get upcoming bills
    upcoming_bills_data = BillingService.get_upcoming_bills(subscription)
    
    return Response(upcoming_bills_data)


# Removed standalone process_payment function - using only checkout/confirm-payment/ endpoint


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Invoices retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Invoices List Example",
                    value={
                        "count": 5,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "invoice_number": "INV-550e8400-20240115",
                                "tenant_name": "City Pharmacy",
                                "billing_date": "2024-01-15",
                                "due_date": "2024-02-14",
                                "total_amount": "44.99",
                                "status": "draft",
                                "generated_by_task": True,
                                "created_at": "2024-01-15T10:30:00Z"
                            }
                        ]
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="No invoices found")
    },
    description="Get all invoices for current tenant"
)
@api_view(['GET'])
def list_invoices(request):
    """Get all invoices for current tenant"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    # Get query parameters
    status_filter = request.GET.get('status')
    generated_by_task = request.GET.get('generated_by_task')
    
    # Build queryset
    invoices = Invoice.objects.filter(tenant=request.user.tenant)
    
    if status_filter:
        invoices = invoices.filter(status=status_filter)
    
    if generated_by_task is not None:
        generated_by_task = generated_by_task.lower() == 'true'
        invoices = invoices.filter(generated_by_task=generated_by_task)
    
    # Pagination
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 10))
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = invoices.count()
    invoices_page = invoices[start:end]
    
    # Serialize results
    results = []
    for invoice in invoices_page:
        results.append({
            'id': str(invoice.id),
            'invoice_number': invoice.invoice_number,
            'tenant_name': invoice.tenant.name,
            'billing_date': invoice.billing_date,
            'due_date': invoice.due_date,
            'total_amount': str(invoice.total_amount),
            'status': invoice.status,
            'generated_by_task': invoice.generated_by_task,
            'is_overdue': invoice.is_overdue,
            'days_overdue': invoice.days_overdue,
            'created_at': invoice.created_at
        })
    
    return Response({
        'count': total_count,
        'next': f"?page={page + 1}" if end < total_count else None,
        'previous': f"?page={page - 1}" if page > 1 else None,
        'results': results
    })


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Invoice details retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Invoice Detail",
                    value={
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "invoice_number": "INV-550e8400-20240115",
                        "tenant": {
                            "id": "550e8400-e29b-41d4-a716-446655440001",
                            "name": "City Pharmacy"
                        },
                        "subscription": {
                            "id": "550e8400-e29b-41d4-a716-446655440002",
                            "plan_name": "Professional Plan"
                        },
                        "billing_date": "2024-01-15",
                        "due_date": "2024-02-14",
                        "billing_period": {
                            "start": "2024-01-01T00:00:00Z",
                            "end": "2024-02-01T00:00:00Z"
                        },
                        "line_items": [
                            {
                                "description": "Professional Plan - Base Plan",
                                "quantity": 1,
                                "unit_price": "29.99",
                                "total": "29.99",
                                "type": "base_plan"
                            }
                        ],
                        "summary": {
                            "subtotal": "44.99",
                            "discount": "0.00",
                            "tax": "0.00",
                            "total": "44.99"
                        },
                        "currency": "USD",
                        "status": "paid",
                        "generated_by_task": False,
                        "is_overdue": False,
                        "days_overdue": 0,
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Invoice not found")
    },
    description="Get detailed invoice information"
)
@api_view(['GET'])
def get_invoice_detail(request, invoice_id):
    """Get detailed invoice information"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        invoice = Invoice.objects.get(id=invoice_id, tenant=request.user.tenant)
    except Invoice.DoesNotExist:
        return Response({'error': 'Invoice not found'}, status=status.HTTP_404_NOT_FOUND)

    # Get line items from JSON data
    line_items = invoice.get_line_items()

    return Response({
        'id': str(invoice.id),
        'invoice_number': invoice.invoice_number,
        'tenant': {
            'id': str(invoice.tenant.id),
            'name': invoice.tenant.name
        },
        'subscription': {
            'id': str(invoice.subscription.id),
            'plan_name': invoice.subscription.plan.name
        },
        'billing_date': invoice.billing_date.isoformat(),
        'due_date': invoice.due_date.isoformat(),
        'billing_period': {
            'start': invoice.billing_period_start.isoformat(),
            'end': invoice.billing_period_end.isoformat()
        },
        'line_items': line_items,
        'summary': {
            'subtotal': str(invoice.subtotal),
            'discount': str(invoice.discount_amount),
            'tax': str(invoice.tax_amount),
            'total': str(invoice.total_amount)
        },
        'currency': invoice.currency,
        'status': invoice.status,
        'generated_by_task': invoice.generated_by_task,
        'is_overdue': invoice.is_overdue,
        'days_overdue': invoice.days_overdue,
        'created_at': invoice.created_at.isoformat(),
        'paid_at': invoice.paid_at.isoformat() if invoice.paid_at else None
    }, status=status.HTTP_200_OK)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Expiring subscriptions retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Expiring Subscriptions Example",
                    value={
                        "total_expiring": 2,
                        "expiring_subscriptions": [
                            {
                                "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
                                "tenant_name": "City Pharmacy",
                                "plan_name": "Professional Plan",
                                "expiry_date": "2024-01-25",
                                "days_to_expiry": 5,
                                "current_period_end": "2024-01-25T00:00:00Z",
                                "next_billing_date": "2024-01-25T00:00:00Z"
                            }
                        ]
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE
    },
    description="Get subscriptions expiring in the next 10 days"
)
@api_view(['GET'])
def expiring_subscriptions(request):
    """Get subscriptions expiring in the next 10 days"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    # Get expiring subscriptions for current tenant
    today = timezone.now().date()
    expiring_date = today + timedelta(days=10)
    
    expiring_subscriptions = TenantSubscription.objects.filter(
        tenant=request.user.tenant,
        status='active',
        current_period_end__date__lte=expiring_date,
        current_period_end__date__gt=today
    ).select_related('plan')
    
    expiring_list = []
    for subscription in expiring_subscriptions:
        days_to_expiry = (subscription.current_period_end.date() - today).days
        
        expiring_list.append({
            'subscription_id': str(subscription.id),
            'tenant_name': subscription.tenant.name,
            'plan_name': subscription.plan.name,
            'expiry_date': subscription.current_period_end.date(),
            'days_to_expiry': days_to_expiry,
            'current_period_end': subscription.current_period_end,
            'next_billing_date': subscription.next_billing_date
        })
    
    return Response({
        'total_expiring': len(expiring_list),
        'expiring_subscriptions': expiring_list
    })


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Billing dashboard data retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Billing Dashboard Example",
                    value={
                        "subscription_stats": {
                            "total": 10,
                            "active": 8,
                            "trial": 1,
                            "past_due": 1
                        },
                        "invoice_stats": {
                            "total_invoices": 25,
                            "draft_invoices": 5,
                            "sent_invoices": 15,
                            "paid_invoices": 5,
                            "overdue_invoices": 2
                        },
                        "revenue_stats": {
                            "monthly_revenue": "1250.00",
                            "monthly_payments": 8,
                            "payment_methods": ["stripe", "paypal"]
                        },
                        "upcoming_bills": [
                            {
                                "billing_date": "2024-02-01",
                                "amount": "44.99",
                                "currency": "USD"
                            }
                        ],
                        "recent_invoices": [
                            {
                                "invoice_number": "INV-550e8400-20240115",
                                "amount": "44.99",
                                "status": "draft",
                                "due_date": "2024-02-14"
                            }
                        ]
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE
    },
    description="Get comprehensive billing dashboard data"
)
@api_view(['GET'])
def billing_dashboard(request):
    """Get comprehensive billing dashboard data"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    # Get subscription statistics
    subscription_stats = {
        'total': TenantSubscription.objects.filter(tenant=request.user.tenant).count(),
        'active': TenantSubscription.objects.filter(tenant=request.user.tenant, status='active').count(),
        'trial': TenantSubscription.objects.filter(tenant=request.user.tenant, status='trial').count(),
        'past_due': TenantSubscription.objects.filter(tenant=request.user.tenant, status='past_due').count(),
    }
    
    # Get invoice statistics
    invoices = Invoice.objects.filter(tenant=request.user.tenant)
    invoice_stats = {
        'total_invoices': invoices.count(),
        'draft_invoices': invoices.filter(status='draft').count(),
        'sent_invoices': invoices.filter(status='sent').count(),
        'paid_invoices': invoices.filter(status='paid').count(),
        'overdue_invoices': invoices.filter(status='overdue').count(),
    }
    
    # Get revenue statistics for current month
    current_month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_payments = SubscriptionPayment.objects.filter(
        tenant=request.user.tenant,
        created_at__gte=current_month_start,
        status='completed'
    )
    
    total_monthly_revenue = sum(payment.amount for payment in monthly_payments)
    payment_methods = list(monthly_payments.values_list('payment_method', flat=True).distinct())
    
    revenue_stats = {
        'monthly_revenue': str(total_monthly_revenue),
        'monthly_payments': monthly_payments.count(),
        'payment_methods': payment_methods
    }
    
    # Get upcoming bills
    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
        upcoming_bills_data = BillingService.get_upcoming_bills(subscription)
        upcoming_bills = upcoming_bills_data['upcoming_bills'][:3]  # Next 3 bills
    except TenantSubscription.DoesNotExist:
        upcoming_bills = []
    
    # Get recent invoices
    recent_invoices = []
    for invoice in invoices.order_by('-created_at')[:5]:
        recent_invoices.append({
            'invoice_number': invoice.invoice_number,
            'amount': str(invoice.total_amount),
            'status': invoice.status,
            'due_date': invoice.due_date,
            'is_overdue': invoice.is_overdue
        })
    
    return Response({
        'subscription_stats': subscription_stats,
        'invoice_stats': invoice_stats,
        'revenue_stats': revenue_stats,
        'upcoming_bills': upcoming_bills,
        'recent_invoices': recent_invoices
    })


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'action_type': {'type': 'string', 'enum': ['upgrade', 'renewal'], 'description': 'Type of checkout action'},
                    'plan_id': {'type': 'string', 'format': 'uuid', 'description': 'Plan ID for upgrade (required for upgrade)'},
                    'billing_cycle': {'type': 'string', 'enum': ['monthly', 'annual'], 'default': 'monthly'},
                    'payment_method': {'type': 'string', 'default': 'stripe'},
                    'auto_renew': {'type': 'boolean', 'default': True},
                    'coupon_code': {'type': 'string'},
                    'renewal_type': {'type': 'string', 'enum': ['standard', 'early'], 'default': 'standard'}
                },
                'required': ['action_type']
            },
            'examples': {
                'Plan Upgrade': {
                    'value': {
                        "action_type": "upgrade",
                        "plan_id": "550e8400-e29b-41d4-a716-446655440001",
                        "billing_cycle": "monthly",
                        "payment_method": "stripe",
                        "coupon_code": "WELCOME10"
                    }
                },
                'Subscription Renewal': {
                    'value': {
                        "action_type": "renewal",
                        "billing_cycle": "annual",
                        "payment_method": "stripe",
                        "auto_renew": True
                    }
                }
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Checkout session created successfully",
            examples=[
                OpenApiExample(
                    name="Upgrade Checkout Session",
                    value={
                        "checkout_session_id": "cs_1234567890abcdef",
                        "client_secret": "pi_1234567890abcdef_secret_12345678",
                        "amount": "26.99",
                        "currency": "USD",
                        "action_type": "upgrade",
                        "plan_name": "Professional Plan",
                        "billing_cycle": "monthly",
                        "payment_url": "https://checkout.stripe.com/pay/cs_1234567890abcdef",
                        "expires_at": "2024-01-15T11:30:00Z",
                        "pricing_breakdown": {
                            "base_plan_cost": "29.99",
                            "extra_users_cost": "5.00",
                            "extra_stores_cost": "0.00",
                            "subtotal": "34.99",
                            "discount_amount": "8.00",
                            "total_amount": "26.99",
                            "currency": "USD"
                        },
                        "invoice_preview": {
                            "invoice_number": "INV-UPGRADE-20240115",
                            "billing_date": "2024-01-15",
                            "due_date": "2024-02-14",
                            "line_items": [
                                {
                                    "description": "Professional Plan - Base Plan",
                                    "quantity": 1,
                                    "unit_price": "29.99",
                                    "total": "29.99",
                                    "type": "base_plan"
                                }
                            ],
                            "summary": {
                                "subtotal": "34.99",
                                "discount": "8.00",
                                "tax": "0.00",
                                "total": "26.99"
                            }
                        }
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid request data"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Create unified checkout session for subscription upgrades or renewals"
)
@api_view(['POST'])
def create_unified_checkout_session(request):
    """Create unified checkout session for upgrades or renewals"""
    logger.info(f"🌐 Creating checkout session - User: {request.user.email if request.user else 'Anonymous'}, Action: {request.data.get('action_type', 'unknown')}")
    
    if not request.user:
        logger.warning("❌ Checkout session creation failed - No authenticated user")
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        current_subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Validate request data using serializer
    from .serializers import CreateCheckoutSessionSerializer
    serializer = CreateCheckoutSessionSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    validated_data = serializer.validated_data
    action_type = validated_data['action_type']
    plan_id = validated_data.get('plan_id')
    billing_cycle = validated_data['billing_cycle']
    payment_method = validated_data['payment_method']
    auto_renew = validated_data['auto_renew']
    coupon_code = validated_data.get('coupon_code')
    renewal_type = validated_data['renewal_type']

    # Handle upgrade action
    if action_type == 'upgrade':
        # plan_id is already validated and converted to UUID by serializer
        try:
            new_plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response({'error': f'Plan not found or inactive'}, status=status.HTTP_404_NOT_FOUND)

        # Create checkout session using CheckoutSessionService
        checkout_session = CheckoutSessionService.create_checkout_session(
            tenant=request.user.tenant,
            subscription=current_subscription,
            action_type=action_type,
            plan=new_plan,
            billing_cycle=billing_cycle,
            coupon_code=coupon_code,
            payment_method=payment_method
        )

        # Calculate pricing for response
        pricing = BillingService.calculate_plan_pricing(
            current_subscription, 
            new_plan, 
            billing_cycle, 
            coupon_code
        )

        # Prepare invoice preview
        invoice_preview = {
            'invoice_number': f"INV-UPGRADE-{str(current_subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d')}",
            'billing_date': timezone.now().date().isoformat(),
            'due_date': (timezone.now().date() + timedelta(days=30)).isoformat(),
            'line_items': [
                {
                    'description': f"{new_plan.name} - Base Plan",
                    'quantity': 1,
                    'unit_price': pricing['base_plan_cost'],
                    'total': pricing['base_plan_cost'],
                    'type': 'base_plan'
                }
            ],
            'summary': {
                'subtotal': pricing['subtotal'],
                'discount': pricing['discount_amount'],
                'tax': '0.00',
                'total': pricing['total_amount']
            }
        }

    # Handle renewal action
    elif action_type == 'renewal':
        # Check if renewal is allowed using the new validation system
        renewal_check = CheckoutSessionService.is_renewal_allowed(current_subscription)
        
        if not renewal_check['allowed']:
            return Response({
                'error': renewal_check['reason']
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create checkout session using CheckoutSessionService
        try:
            checkout_session = CheckoutSessionService.create_checkout_session(
                tenant=request.user.tenant,
                subscription=current_subscription,
                action_type=action_type,
                billing_cycle=billing_cycle,
                renewal_type=renewal_type,
                payment_method=payment_method
            )
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        # Use the renewal invoice for pricing breakdown
        renewal_invoice = renewal_check['invoice']
        pricing_breakdown = {
            'base_plan_cost': str(renewal_invoice.subtotal),
            'extra_users_cost': '0.00',
            'extra_stores_cost': '0.00',
            'subtotal': str(renewal_invoice.subtotal),
            'discount_amount': str(renewal_invoice.discount_amount),
            'total_amount': str(renewal_invoice.total_amount),
            'currency': renewal_invoice.currency,
            'billing_cycle': billing_cycle,
            'usage_breakdown': {
                'current_users': 0,
                'current_stores': 0,
                'included_users': current_subscription.plan.included_users,
                'included_stores': current_subscription.plan.included_stores,
                'extra_users': 0,
                'extra_stores': 0
            }
        }

        # Prepare invoice preview using the renewal invoice
        invoice_preview = {
            'invoice_number': renewal_invoice.invoice_number,
            'billing_date': renewal_invoice.billing_date.isoformat(),
            'due_date': renewal_invoice.due_date.isoformat(),
            'line_items': renewal_invoice.line_items_data.get('line_items', []),
            'summary': {
                'subtotal': str(renewal_invoice.subtotal),
                'discount': str(renewal_invoice.discount_amount),
                'tax': str(renewal_invoice.tax_amount),
                'total': str(renewal_invoice.total_amount)
            }
        }

    # Prepare response
    response_data = {
        'checkout_session_id': checkout_session.checkout_session_id,
        'client_secret': f"pi_{str(uuid.uuid4())[:16]}_secret_{str(uuid.uuid4())[:8]}",
        'amount': str(checkout_session.amount),
        'currency': checkout_session.currency,
        'action_type': checkout_session.action_type,
        'plan_name': checkout_session.plan.name if checkout_session.plan else current_subscription.plan.name,
        'billing_cycle': billing_cycle,
        'payment_url': f"https://checkout.stripe.com/pay/{checkout_session.checkout_session_id}",
        'expires_at': checkout_session.expires_at.isoformat(),
        'pricing_breakdown': pricing_breakdown if action_type == 'renewal' else pricing,
        'invoice_preview': invoice_preview
    }

    logger.info(f"✅ Checkout session created successfully - Session ID: {checkout_session.checkout_session_id}, User: {request.user.email}, Action: {action_type}")
    return Response(response_data, status=status.HTTP_200_OK)


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'checkout_session_id': {'type': 'string'},
                    'payment_intent_id': {'type': 'string'},
                    'payment_method': {'type': 'string', 'default': 'stripe'},
                    'external_reference': {'type': 'string'},
                    'action_type': {'type': 'string', 'enum': ['upgrade', 'renewal']},
                    'plan_id': {'type': 'string', 'format': 'uuid', 'description': 'Plan ID for upgrade (required for upgrade action)'}
                },
                'required': ['checkout_session_id', 'payment_intent_id', 'action_type']
            },
            'examples': {
                'Confirm Upgrade': {
                    'value': {
                        "checkout_session_id": "cs_1234567890",
                        "payment_intent_id": "pi_1234567890",
                        "payment_method": "stripe",
                        "action_type": "upgrade",
                        "plan_id": "550e8400-e29b-41d4-a716-446655440001"
                    }
                },
                'Confirm Renewal': {
                    'value': {
                        "checkout_session_id": "cs_1234567890",
                        "payment_intent_id": "pi_1234567890",
                        "payment_method": "stripe",
                        "action_type": "renewal"
                    }
                }
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Payment confirmed successfully",
            examples=[
                OpenApiExample(
                    name="Upgrade Confirmation",
                    value={
                        "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
                        "action_type": "upgrade",
                        "plan_name": "Professional Plan",
                        "status": "active",
                        "next_billing_date": "2024-02-15T00:00:00Z",
                        "amount_paid": "26.99",
                        "currency": "USD",
                        "invoice_number": "INV-UPGRADE-20240115",
                        "message": "Subscription upgraded successfully"
                    }
                ),
                OpenApiExample(
                    name="Renewal Confirmation",
                    value={
                        "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
                        "action_type": "renewal",
                        "plan_name": "Professional Plan",
                        "status": "active",
                        "next_billing_date": "2024-03-15T00:00:00Z",
                        "amount_paid": "29.99",
                        "currency": "USD",
                        "invoice_number": "INV-RENEW-20240115",
                        "message": "Subscription renewed successfully"
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid payment confirmation"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Checkout session not found")
    },
    description="Confirm payment for unified checkout session (upgrade or renewal)"
)
@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'checkout_session_id': {
                        'type': 'string',
                        'description': 'Checkout session ID'
                    },
                    'payment_method': {
                        'type': 'string',
                        'enum': ['stripe', 'mpesa', 'card', 'wallet'],
                        'description': 'Payment method to use'
                    },
                    'payment_data': {
                        'type': 'object',
                        'description': 'Payment method specific data (e.g., phone number for M-Pesa)'
                    }
                },
                'required': ['checkout_session_id', 'payment_method']
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Payment processed successfully",
            examples=[
                OpenApiExample(
                    name="Payment Processed",
                    value={
                        "payment_intent_id": "pi_1234567890",
                        "status": "processing",
                        "checkout_session_id": "cs_1234567890",
                        "amount": "99.99",
                        "currency": "USD",
                        "payment_method": "stripe"
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid payment request"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Checkout session not found")
    },
    description="Process payment for unified checkout session"
)
@api_view(['POST'])
def process_unified_payment(request):
    """Process payment for unified checkout session"""
    logger.info(f"💳 Processing payment - User: {request.user.email if request.user else 'Anonymous'}, Session: {request.data.get('checkout_session_id', 'unknown')}")
    
    if not request.user:
        logger.warning("❌ Payment processing failed - No authenticated user")
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    # Validate request data
    checkout_session_id = request.data.get('checkout_session_id')
    payment_method = request.data.get('payment_method')
    request_payment_data = request.data.get('payment_data', {})

    if not checkout_session_id or not payment_method:
        return Response({'error': 'checkout_session_id and payment_method are required'}, status=status.HTTP_400_BAD_REQUEST)

    if payment_method not in ['stripe', 'mpesa', 'card', 'wallet']:
        return Response({'error': 'Invalid payment_method. Must be stripe, mpesa, card, or wallet'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get and validate checkout session
        checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
        
        if not checkout_session:
            return Response({'error': 'Checkout session not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Validate session belongs to current tenant
        if checkout_session.tenant != request.user.tenant:
            return Response({'error': 'Unauthorized access to checkout session'}, status=status.HTTP_403_FORBIDDEN)
        
        # Validate session
        validation_result = CheckoutSessionService.validate_checkout_session(checkout_session)
        if not validation_result['valid']:
            return Response({'error': validation_result['error']}, status=status.HTTP_400_BAD_REQUEST)

        # Process payment using the actual payment gateway microservice
        try:
            from .microservice_client import PaymentService
            payment_service = PaymentService()
            
            # Prepare payment data according to microservice format
            payment_data = {
                'amount': float(checkout_session.amount),
                'currency': checkout_session.currency,
                'external_reference': checkout_session.checkout_session_id,
                'customer_id': f"tenant_{request.user.tenant.id}",
                'payment_method': payment_method,
                'customer_email': request.user.email,
                'description': f"Subscription payment - {checkout_session.action_type}",
                'metadata': {
                    'checkout_session_id': checkout_session.checkout_session_id,
                    'action_type': checkout_session.action_type,
                    'tenant_id': str(request.user.tenant.id)
                }
            }
            
            # Add payment method specific data
            if payment_method == 'mpesa':
                phone_number = request_payment_data.get('phone_number')
                if not phone_number:
                    return Response({'error': 'phone_number is required for M-Pesa payments'}, status=status.HTTP_400_BAD_REQUEST)
                payment_data['customer_phone'] = phone_number
            elif payment_method == 'wallet':
                # Wallet payments might need additional data
                pass
            
            # Process payment through microservice
            result = payment_service.client.process_payment(payment_data)
            
            # Handle the response according to payment gateway format
            processed_result = payment_service.handle_payment_response(result)
            
            # Get payment details
            transaction_id = processed_result.get('transaction_id')
            payment_status = processed_result.get('status')
            
            # For M-Pesa and other asynchronous payments, we only mark as processing
            # The actual completion will come via webhook
            if payment_method in ['mpesa', 'wallet'] and payment_status in ['pending', 'processing']:
                # Mark as processing and wait for webhook
                checkout_session.mark_as_processing(transaction_id)
                
                # Store payment gateway data in metadata for webhook processing
                payment_gateway_data = {
                    'payment_method': payment_method,
                    'amount': str(checkout_session.amount),
                    'currency': checkout_session.currency,
                    'transaction_id': transaction_id,  # Store transaction ID for manual status checks
                    'checkout_request_id': result.get('data', {}).get('checkout_request_id'),
                    'merchant_request_id': result.get('data', {}).get('merchant_request_id'),
                    'main_transaction_id': result.get('data', {}).get('main_transaction_id'),
                    'gateway_response': result
                }
                
                # Update metadata with payment gateway data
                if not checkout_session.metadata:
                    checkout_session.metadata = {}
                checkout_session.metadata['payment_gateway_data'] = payment_gateway_data
                checkout_session.save()
                
                logger.info(f"🔄 Payment initiated - waiting for webhook confirmation. Session: {checkout_session.checkout_session_id}, Status: {payment_status}")
                
            else:
                # For synchronous payments (like Stripe), update status immediately
                checkout_session.update_payment_status(
                    payment_status=payment_status,
                    transaction_id=transaction_id,
                    payment_data={
                        'payment_method': payment_method,
                        'amount': str(checkout_session.amount),
                        'currency': checkout_session.currency,
                        'transaction_id': transaction_id,  # Store transaction ID for manual status checks
                        'checkout_request_id': result.get('data', {}).get('checkout_request_id'),
                        'merchant_request_id': result.get('data', {}).get('merchant_request_id'),
                        'main_transaction_id': result.get('data', {}).get('main_transaction_id')
                    }
                )
            
            # Return response in payment gateway format
            response_data = {
                'status': 'success',
                'data': {
                    'transaction_id': transaction_id,
                    'payment_status': payment_status,
                    'external_reference': checkout_session.checkout_session_id,
                    'amount': str(checkout_session.amount),
                    'currency': checkout_session.currency,
                    'payment_method': payment_method,
                    'checkout_request_id': result.get('data', {}).get('checkout_request_id'),
                    'merchant_request_id': result.get('data', {}).get('merchant_request_id'),
                    'main_transaction_id': result.get('data', {}).get('main_transaction_id')
                }
            }
            
            # Set appropriate message based on payment method and status
            if payment_method in ['mpesa', 'wallet'] and payment_status in ['pending', 'processing']:
                response_data['message'] = 'Payment initiated successfully. Waiting for confirmation via webhook.'
                response_data['data']['requires_webhook_confirmation'] = True
            else:
                response_data['message'] = processed_result.get('message', 'Payment processed successfully')
                response_data['data']['requires_webhook_confirmation'] = False
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Payment processing failed: {e}")
            return Response({
                'status': 'error',
                'message': f'Payment processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    except Exception as e:
        logger.error(f"Failed to process payment: {e}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'checkout_session_id': {
                        'type': 'string',
                        'description': 'Checkout session ID'
                    },
                    'transaction_id': {
                        'type': 'integer',
                        'description': 'Transaction ID from payment gateway (optional if stored in session)'
                    },
                    'action_type': {
                        'type': 'string',
                        'enum': ['upgrade', 'renewal'],
                        'description': 'Type of action (upgrade or renewal)'
                    },
                    'plan_id': {
                        'type': 'string',
                        'format': 'uuid',
                        'description': 'Plan ID (required for upgrade actions)'
                    },
                    'external_reference': {
                        'type': 'string',
                        'description': 'External payment reference'
                    }
                },
                'required': ['checkout_session_id', 'payment_intent_id', 'action_type']
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Payment confirmed successfully",
            examples=[
                OpenApiExample(
                    name="Payment Confirmed",
                    value={
                        "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
                        "action_type": "upgrade",
                        "plan_name": "Premium Plan",
                        "status": "active",
                        "next_billing_date": "2024-03-15T00:00:00Z",
                        "amount_paid": "99.99",
                        "currency": "USD",
                        "invoice_number": "INV-UPGRADE-12345678-20240315120000"
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid confirmation request"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Checkout session not found")
    },
    description="Confirm payment for unified checkout session"
)
@api_view(['POST'])
def confirm_unified_payment(request):
    """Confirm payment for unified checkout session"""
    logger.info(f"✅ Confirming payment - User: {request.user.email if request.user else 'Anonymous'}, Session: {request.data.get('checkout_session_id', 'unknown')}")
    
    if not request.user:
        logger.warning("❌ Payment confirmation failed - No authenticated user")
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    # Validate request data
    checkout_session_id = request.data.get('checkout_session_id')
    transaction_id = request.data.get('transaction_id')  # From payment gateway response
    action_type = request.data.get('action_type')
    plan_id = request.data.get('plan_id')
    external_reference = request.data.get('external_reference')

    if not checkout_session_id or not transaction_id or not action_type:
        return Response({'error': 'checkout_session_id, transaction_id, and action_type are required'}, status=status.HTTP_400_BAD_REQUEST)

    if action_type not in ['upgrade', 'renewal']:
        return Response({'error': 'Invalid action_type. Must be upgrade or renewal'}, status=status.HTTP_400_BAD_REQUEST)

    if action_type == 'upgrade' and not plan_id:
        return Response({'error': 'plan_id is required for upgrade action'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get and validate checkout session
        checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
        
        if not checkout_session:
            return Response({'error': 'Checkout session not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Validate session belongs to current tenant
        if checkout_session.tenant != request.user.tenant:
            return Response({'error': 'Unauthorized access to checkout session'}, status=status.HTTP_403_FORBIDDEN)
        
        # Validate session
        validation_result = CheckoutSessionService.validate_checkout_session(checkout_session)
        if not validation_result['valid']:
            return Response({'error': validation_result['error']}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if this is an asynchronous payment that should be handled by webhook
        if checkout_session.payment_method in ['mpesa', 'wallet']:
            # For async payments, we can still manually check status if webhook failed
            logger.info(f"🔍 Manual status check for {checkout_session.payment_method} payment - Session: {checkout_session_id}")
            
            # Get transaction ID from checkout session metadata or request
            transaction_id_from_session = checkout_session.metadata.get('transaction_id') if checkout_session.metadata else None
            transaction_id_to_check = transaction_id or transaction_id_from_session
            
            if not transaction_id_to_check:
                return Response({
                    'error': f'Transaction ID required for manual status check of {checkout_session.payment_method} payment',
                    'payment_method': checkout_session.payment_method,
                    'requires_transaction_id': True
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Check payment status with microservice
            try:
                from core.microservice_client import create_payment_service
                payment_service = create_payment_service()
                
                logger.info(f"🔍 Checking transaction status with microservice - Transaction ID: {transaction_id_to_check}")
                status_result = payment_service.client.get_transaction_status(transaction_id_to_check)
                
                logger.info(f"📊 Microservice status response: {status_result}")
                
                # Check if payment was successful
                payment_status = status_result.get('data', {}).get('status', 'unknown')
                if payment_status not in ['completed', 'success', 'paid']:
                    return Response({
                        'error': f'Payment not completed. Current status: {payment_status}',
                        'payment_status': payment_status,
                        'transaction_id': transaction_id_to_check,
                        'microservice_response': status_result
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                logger.info(f"✅ Payment verified via microservice - Status: {payment_status}")
                payment_verified = True
                
            except Exception as e:
                logger.error(f"❌ Error checking payment status with microservice: {e}")
                return Response({
                    'error': 'Failed to verify payment status with payment gateway',
                    'details': str(e),
                    'transaction_id': transaction_id_to_check
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            # For synchronous payments (like Stripe), use mock verification for now
            # In production, this should also check with the payment gateway
            logger.info(f"🔍 Manual status check for {checkout_session.payment_method} payment - Session: {checkout_session_id}")
            payment_verified = True
        
        if not payment_verified:
            return Response({'error': 'Payment verification failed'}, status=status.HTTP_400_BAD_REQUEST)

        # Only mark as processing if not already processing
        if checkout_session.status == 'pending':
            checkout_session.mark_as_processing(transaction_id)

        # Validate action type and plan for upgrade
        if action_type == 'upgrade':
            plan_id = request.data.get('plan_id')
            if not plan_id:
                return Response({'error': 'plan_id is required for upgrade action'}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                new_plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
                # Update checkout session with the target plan
                checkout_session.plan = new_plan
                checkout_session.save()
            except SubscriptionPlan.DoesNotExist:
                return Response({'error': 'Plan not found or inactive'}, status=status.HTTP_404_NOT_FOUND)

        # Mark session as completed - let signal handle the rest
        checkout_session.mark_as_completed(external_reference or transaction_id)

        return Response({
            'checkout_session_id': checkout_session.checkout_session_id,
            'action_type': action_type,
            'message': 'Payment confirmed successfully. Processing subscription update...'
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Failed to confirm payment: {e}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'enabled': {'type': 'boolean'},
                    'payment_method_id': {'type': 'string'}
                },
                'required': ['enabled']
            },
            'examples': {
                'Enable Auto-Renewal': {
                    'value': {
                        "enabled": True,
                        "payment_method_id": "pm_1234567890"
                    }
                },
                'Disable Auto-Renewal': {
                    'value': {
                        "enabled": False
                    }
                }
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Auto-renewal settings updated successfully",
            examples=[
                OpenApiExample(
                    name="Auto-Renewal Settings",
                    value={
                        "auto_renewal": {
                            "enabled": True,
                            "next_billing_date": "2024-03-15T00:00:00Z",
                            "payment_method": {
                                "id": "pm_1234567890",
                                "type": "card",
                                "last4": "4242"
                            }
                        },
                        "message": "Auto-renewal enabled successfully"
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid auto-renewal settings"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Enable or disable auto-renewal for subscription"
)
@api_view(['POST'])
def manage_auto_renewal(request):
    """Enable or disable auto-renewal for subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    enabled = request.data.get('enabled')
    payment_method_id = request.data.get('payment_method_id')

    if enabled is None:
        return Response({'error': 'enabled field is required'}, status=status.HTTP_400_BAD_REQUEST)

    if enabled and not payment_method_id:
        return Response({'error': 'payment_method_id is required when enabling auto-renewal'}, status=status.HTTP_400_BAD_REQUEST)

    # TODO: Add auto_renewal field to TenantSubscription model
    # subscription.auto_renewal_enabled = enabled
    # subscription.auto_renewal_payment_method_id = payment_method_id if enabled else None
    # subscription.save()

    return Response({
        'auto_renewal': {
            'enabled': enabled,
            'next_billing_date': subscription.next_billing_date.isoformat() if subscription.next_billing_date else None,
            'payment_method': {
                'id': payment_method_id,
                'type': 'card',
                'last4': '4242'
            } if enabled and payment_method_id else None
        },
        'message': f"Auto-renewal {'enabled' if enabled else 'disabled'} successfully"
    }, status=status.HTTP_200_OK)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Upgrade options retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Upgrade Options",
                    value={
                        "current_plan": {
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "Basic Plan",
                            "price_per_month": "9.99",
                            "included_users": 5,
                            "included_stores": 1
                        },
                        "available_plans": [
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440001",
                                "name": "Professional Plan",
                                "price_per_month": "29.99",
                                "included_users": 20,
                                "included_stores": 5,
                                "features": ["Advanced Analytics", "Priority Support"]
                            },
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440002",
                                "name": "Enterprise Plan",
                                "price_per_month": "99.99",
                                "included_users": 100,
                                "included_stores": 20,
                                "features": ["Custom Integrations", "Dedicated Support"]
                            }
                        ],
                        "current_usage": {
                            "users": 3,
                            "stores": 1,
                            "users_limit": 5,
                            "stores_limit": 1
                        }
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Get available upgrade options for current subscription"
)
@api_view(['GET'])
def get_upgrade_options(request):
    """Get available upgrade options for current subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        current_subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Get current plan details
    current_plan = {
        'id': str(current_subscription.plan.id),
        'name': current_subscription.plan.name,
        'price_per_month': str(current_subscription.plan.price_per_month or '0.00'),
        'included_users': current_subscription.plan.included_users,
        'included_stores': current_subscription.plan.included_stores
    }

    # Get available upgrade plans (plans with higher tiers only)
    available_plans = []
    current_tier = current_subscription.plan.tier
    
    # Define tier hierarchy for comparison
    tier_hierarchy = {
        'tier1': 1,
        'tier2': 2,
        'tier3': 3,
        'tier4': 4
    }
    
    current_tier_level = tier_hierarchy.get(current_tier, 0)
    
    for plan in SubscriptionPlan.objects.filter(is_active=True).exclude(id=current_subscription.plan.id):
        plan_tier_level = tier_hierarchy.get(plan.tier, 0)
        # Only show plans that are higher tier than current plan
        if plan_tier_level > current_tier_level:
            available_plans.append({
                'id': str(plan.id),
                'name': plan.name,
                'tier': plan.tier,
                'price_per_month': str(plan.price_per_month or '0.00'),
                'included_users': plan.included_users,
                'included_stores': plan.included_stores,
                'features': plan.features
            })

    # Get current usage (simplified - in real implementation, calculate actual usage)
    current_usage = {
        'users': 0,  # TODO: Calculate actual user count
        'stores': 0,  # TODO: Calculate actual store count
        'users_limit': current_subscription.plan.included_users,
        'stores_limit': current_subscription.plan.included_stores
    }

    return Response({
        'current_plan': current_plan,
        'available_plans': available_plans,
        'current_usage': current_usage
    }, status=status.HTTP_200_OK)


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'reason': {'type': 'string', 'description': 'Optional reason for cancellation'},
                    'effective_date': {'type': 'string', 'format': 'date', 'description': 'When to cancel (default: end of current period)'}
                }
            },
            'examples': {
                'Cancel Subscription': {
                    'value': {
                        "reason": "Switching to competitor",
                        "effective_date": "2024-03-15"
                    }
                }
            }
        }
    },
    responses={
        200: OpenApiResponse(
            description="Subscription cancelled successfully",
            examples=[
                OpenApiExample(
                    name="Cancellation Confirmation",
                    value={
                        "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
                        "status": "canceled",
                        "effective_date": "2024-03-15T00:00:00Z",
                        "message": "Subscription cancelled successfully"
                    }
                )
            ]
        ),
        400: OpenApiResponse(description="Invalid cancellation request"),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Cancel subscription"
)
@api_view(['POST'])
def cancel_subscription(request):
    """Cancel subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    reason = request.data.get('reason', '')
    effective_date = request.data.get('effective_date')

    # Determine effective date
    if effective_date:
        try:
            effective_date = datetime.strptime(effective_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Invalid effective_date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
    else:
        # Default to end of current period
        effective_date = subscription.current_period_end.date() if subscription.current_period_end else timezone.now().date()

    # Update subscription status
    subscription.status = 'canceled'
    subscription.canceled_at = timezone.now()
    subscription.save()

    return Response({
        'subscription_id': str(subscription.id),
        'status': subscription.status,
        'effective_date': effective_date.isoformat(),
        'message': 'Subscription cancelled successfully'
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Webhooks'],
    description="ViewSet for handling incoming payment webhook notifications from external service"
)
class PaymentWebhookViewSet(viewsets.ViewSet):
    """ViewSet for handling incoming payment webhook notifications from external payment service"""
    
    @extend_schema(
        summary="Receive payment webhook",
        description="Receive and process payment webhook notifications from external service",
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'notification_type': {
                        'type': 'string',
                        'description': 'Type of notification'
                    },
                    'timestamp': {
                        'type': 'string',
                        'format': 'date-time',
                        'description': 'Notification timestamp'
                    },
                    'platform_id': {
                        'type': 'string',
                        'description': 'Platform identifier'
                    },
                    'payment': {
                        'type': 'object',
                        'description': 'Payment information'
                    }
                }
            }
        },
        responses={
            200: OpenApiResponse(
                description="Webhook processed successfully",
                examples=[
                    OpenApiExample(
                        name="Success Response",
                        value={
                            "status": "received",
                            "message": "Webhook processed successfully"
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Invalid webhook data"),
            401: OpenApiResponse(description="Invalid signature"),
            500: OpenApiResponse(description="Internal server error")
        }
    )
    @action(detail=False, methods=['post'])
    def receive_webhook(self, request):
        """Receive and process payment webhook notification from external service"""
        try:
            # Verify webhook signature
            signature = request.headers.get('X-Notification-Signature')
            if not signature:
                return Response({
                    'error': 'Missing webhook signature'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Verify signature
            from .services import WebhookService, WebhookKeyService
            webhook_key = WebhookKeyService.get_webhook_key()
            if not WebhookService.verify_webhook_signature(
                request.body.decode('utf-8'),
                signature,
                webhook_key
            ):
                return Response({
                    'error': 'Invalid webhook signature'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Process webhook
            payload = request.data
            result = WebhookService.process_payment_webhook(payload)
            
            if result['status'] == 'processed':
                return Response({
                    'status': 'received',
                    'message': 'Webhook processed successfully'
                }, status=status.HTTP_200_OK)
            elif result['status'] == 'ignored':
                return Response({
                    'status': 'ignored',
                    'message': result['message']
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'error': result['message']
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Webhook processing failed: {e}")
            return Response({
                'error': 'Internal server error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @extend_schema(
        summary="Test webhook endpoint",
        description="Test webhook endpoint for verification",
        responses={
            200: OpenApiResponse(
                description="Webhook endpoint is working",
                examples=[
                    OpenApiExample(
                        name="Test Response",
                        value={
                            "status": "ok",
                            "message": "Webhook endpoint is working",
                            "timestamp": "2024-01-15T10:30:00Z"
                        }
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def test(self, request):
        """Test webhook endpoint"""
        from django.utils import timezone
        return Response({
            'status': 'ok',
            'message': 'Webhook endpoint is working',
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)


@extend_schema(
    methods=['GET'],
    parameters=[
        {
            'name': 'checkout_session_id',
            'in': 'query',
            'description': 'Checkout session ID',
            'required': True,
            'schema': {'type': 'string'}
        }
    ],
    responses={
        200: OpenApiResponse(
            description="Checkout session details retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Checkout Session Details",
                    value={
                        "checkout_session_id": "cs_1234567890abcdef",
                        "action_type": "upgrade",
                        "plan_name": "Professional Plan",
                        "amount": "26.99",
                        "currency": "USD",
                        "status": "pending",
                        "expires_at": "2024-01-15T11:30:00Z",
                        "is_expired": False,
                        "created_at": "2024-01-15T10:30:00Z",
                        "metadata": {
                            "billing_cycle": "monthly",
                            "coupon_code": "WELCOME10"
                        }
                    }
                )
            ]
        ),
        404: OpenApiResponse(description="Checkout session not found"),
        403: OpenApiResponse(description="Unauthorized access")
    },
    description="Get checkout session details"
)
@api_view(['GET'])
def get_checkout_session_details(request):
    """Get checkout session details"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    checkout_session_id = request.query_params.get('checkout_session_id')
    if not checkout_session_id:
        return Response({'error': 'checkout_session_id is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get checkout session
        checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
        
        if not checkout_session:
            return Response({'error': 'Checkout session not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Validate session belongs to current tenant
        if checkout_session.tenant != request.user.tenant:
            return Response({'error': 'Unauthorized access to checkout session'}, status=status.HTTP_403_FORBIDDEN)
        
        # Serialize checkout session
        serializer = CheckoutSessionSerializer(checkout_session)
        
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Failed to get checkout session details: {e}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(
    methods=['GET'],
    responses={
        200: OpenApiResponse(
            description="Renewal status retrieved successfully",
            examples=[
                OpenApiExample(
                    name="Renewal Allowed",
                    value={
                        "renewal_allowed": True,
                        "reason": "Renewal allowed - renewal invoice exists",
                        "days_to_expiry": 8,
                        "renewal_invoice": {
                            "invoice_number": "INV-RENEWAL-550e8400-20240115",
                            "amount": "29.99",
                            "due_date": "2024-02-14"
                        }
                    }
                ),
                OpenApiExample(
                    name="Renewal Not Allowed",
                    value={
                        "renewal_allowed": False,
                        "reason": "Renewal not yet available. Subscription expires in 15 days. Renewal invoices are generated 10 days before expiry.",
                        "days_to_expiry": 15,
                        "renewal_invoice": None
                    }
                )
            ]
        ),
        401: UNAUTHORIZED_RESPONSE,
        404: OpenApiResponse(description="Subscription not found")
    },
    description="Check if renewal is allowed for current subscription"
)
@api_view(['GET'])
def check_renewal_status(request):
    """Check if renewal is allowed for current subscription"""
    if not request.user:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    if not request.user.tenant:
        return Response({'error': 'No tenant associated with user'}, status=status.HTTP_404_NOT_FOUND)

    try:
        current_subscription = TenantSubscription.objects.get(tenant=request.user.tenant)
    except TenantSubscription.DoesNotExist:
        return Response({'error': 'No subscription found for tenant'}, status=status.HTTP_404_NOT_FOUND)

    # Check renewal status
    renewal_check = CheckoutSessionService.is_renewal_allowed(current_subscription)
    
    # Calculate days to expiry
    days_to_expiry = (current_subscription.current_period_end.date() - timezone.now().date()).days
    
    response_data = {
        'renewal_allowed': renewal_check['allowed'],
        'reason': renewal_check['reason'],
        'days_to_expiry': days_to_expiry,
        'subscription_status': current_subscription.status,
        'current_period_end': current_subscription.current_period_end.isoformat(),
        'renewal_invoice': None
    }
    
    # Add renewal invoice details if available
    if renewal_check['invoice']:
        response_data['renewal_invoice'] = {
            'invoice_number': renewal_check['invoice'].invoice_number,
            'amount': str(renewal_check['invoice'].total_amount),
            'due_date': renewal_check['invoice'].due_date.isoformat(),
            'billing_date': renewal_check['invoice'].billing_date.isoformat()
        }
    
    return Response(response_data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Subscriptions'],
    description="Get WebSocket connection information for checkout session status updates."
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_checkout_websocket_info(request, checkout_session_id):
    """
    Get WebSocket connection information for a checkout session.
    
    This endpoint provides the WebSocket URL and connection details that frontend
    clients can use to listen for real-time status updates during the payment process.
    """
    try:
        # Get checkout session
        checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
        if not checkout_session:
            return Response(
                {'error': 'Checkout session not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if user has access to this checkout session
        if checkout_session.tenant != request.user.tenant:
            return Response(
                {'error': 'Access denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Build WebSocket URL
        protocol = 'wss' if request.is_secure() else 'ws'
        host = request.get_host()
        websocket_url = f"{protocol}://{host}/ws/checkout/{checkout_session_id}/"
        
        return Response({
            'checkout_session_id': checkout_session_id,
            'websocket_url': websocket_url,
            'status': checkout_session.status,
            'expires_at': checkout_session.expires_at.isoformat(),
            'connection_info': {
                'protocol': protocol,
                'host': host,
                'path': f'/ws/checkout/{checkout_session_id}/'
            },
            'message_types': {
                'initial_status': 'Sent when client connects',
                'status_update': 'Sent when status changes',
                'checkout_completed': 'Sent when payment completes successfully',
                'checkout_failed': 'Sent when payment fails',
                'pong': 'Response to ping messages'
            },
            'example_messages': {
                'ping': {'type': 'ping'},
                'get_status': {'type': 'get_status'}
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting WebSocket info: {e}")
        return Response(
            {'error': 'Internal server error'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@extend_schema(
    tags=['Health'],
    description="Health check endpoint for Docker and load balancers."
)
@api_view(['GET'])
@permission_classes([])
def health_check(request):
    """
    Health check endpoint for Docker health checks and load balancers.
    Returns 200 OK if the application is healthy.
    """
    logger.info(f"🏥 Health check request from {request.META.get('REMOTE_ADDR', 'unknown')}")
    try:
        # Basic health check - can be extended with database and Redis checks
        logger.info("✅ Health check passed")
        return Response({
            'status': 'healthy',
            'timestamp': timezone.now().isoformat(),
            'service': 'pharmacy-backend',
            'version': '1.0.0'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return Response({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


@extend_schema(
    methods=['POST'],
    request={
        'application/json': {
            'schema': {
                'type': 'object',
                'properties': {
                    'checkout_session_id': {
                        'type': 'string',
                        'description': 'Checkout session ID'
                    },
                    'transaction_id': {
                        'type': 'integer',
                        'description': 'Transaction ID from payment gateway (optional if stored in session)'
                    }
                },
                'required': ['checkout_session_id']
            }
        }
    },
    responses={
        200: OpenApiResponse(description="Payment status check successful"),
        400: OpenApiResponse(description="Payment status check failed"),
        401: OpenApiResponse(description="Authentication required"),
        403: OpenApiResponse(description="Unauthorized access"),
        404: OpenApiResponse(description="Checkout session not found"),
        500: OpenApiResponse(description="Internal server error")
    },
    tags=['Checkout']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_payment_status(request):
    """
    Manually check payment status with payment gateway
    Useful when webhooks fail or are delayed
    """
    logger.info(f"🔍 Manual payment status check - User: {request.user.email if request.user else 'Anonymous'}")
    
    if not request.user:
        logger.warning("❌ Payment status check failed - No authenticated user")
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
    
    checkout_session_id = request.data.get('checkout_session_id')
    transaction_id = request.data.get('transaction_id')
    
    if not checkout_session_id:
        return Response({'error': 'checkout_session_id is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Get checkout session
        checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
        
        if not checkout_session:
            return Response({'error': 'Checkout session not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Validate session belongs to current tenant
        if checkout_session.tenant != request.user.tenant:
            return Response({'error': 'Unauthorized access to checkout session'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get transaction ID from session metadata if not provided
        if not transaction_id:
            transaction_id = checkout_session.metadata.get('payment_gateway_data', {}).get('transaction_id') if checkout_session.metadata else None
        
        if not transaction_id:
            return Response({
                'error': 'Transaction ID not found. Please provide transaction_id or ensure it was stored during payment processing.',
                'checkout_session_id': checkout_session_id
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check payment status with microservice
        try:
            from core.microservice_client import create_payment_service
            payment_service = create_payment_service()
            
            logger.info(f"🔍 Checking transaction status with microservice - Transaction ID: {transaction_id}")
            status_result = payment_service.client.get_transaction_status(transaction_id)
            
            logger.info(f"📊 Microservice status response: {status_result}")
            
            # Extract payment status
            payment_status = status_result.get('data', {}).get('status', 'unknown')
            
            # Determine if payment was successful
            is_successful = payment_status in ['completed', 'success', 'paid']
            
            response_data = {
                'status': 'success' if is_successful else 'pending',
                'payment_status': payment_status,
                'transaction_id': transaction_id,
                'checkout_session_id': checkout_session_id,
                'payment_method': checkout_session.payment_method,
                'amount': str(checkout_session.amount),
                'currency': checkout_session.currency,
                'message': f'Payment status: {payment_status}',
                'microservice_response': status_result
            }
            
            if is_successful:
                logger.info(f"✅ Payment verified via microservice - Status: {payment_status}")
                response_data['message'] = f'Payment completed successfully. Status: {payment_status}'
            else:
                logger.info(f"⏳ Payment still pending - Status: {payment_status}")
                response_data['message'] = f'Payment is still processing. Status: {payment_status}'
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"❌ Error checking payment status with microservice: {e}")
            return Response({
                'error': 'Failed to check payment status with payment gateway',
                'details': str(e),
                'transaction_id': transaction_id
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    except Exception as e:
        logger.error(f"❌ Payment status check failed: {e}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
