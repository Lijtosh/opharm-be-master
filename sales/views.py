from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.decorators import action
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiResponse
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Sale, SaleItem, Return, ReturnItem, Payment, LedgerEntry, Discount, SaleDiscount
from .serializers import (
    SaleSerializer, SaleItemSerializer, ReturnSerializer, ReturnItemSerializer,
    PaymentSerializer, LedgerEntrySerializer, DiscountSerializer, SaleDiscountSerializer,
    POSSaleSerializer
)
from .services import SalesService, PaymentService, LedgerService
from core.permissions import IsAdminOrStoreUser, StoreAccessMixin
from core.store_context import StoreContext
from core.models import PaymentMethod
from .schemas import *


@extend_schema(
    tags=['Sales'],
    description="ViewSet for managing sales. Provides CRUD operations for sale management."
)
class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer

    def get_queryset(self):
        """Get sales for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return Sale.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        description="List all sales for current store",
        responses={
            200: OpenApiResponse(
                description="List of sales retrieved successfully",
                response=SaleSerializer,
                examples=[
                    OpenApiExample(
                        name="Sale List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "store": "550e8400-e29b-41d4-a716-446655440001",
                                "store_name": "Main Store",
                                "user": "550e8400-e29b-41d4-a716-446655440002",
                                "user_name": "John Doe",
                                "total_amount": "25.50",
                                "subtotal_amount": "30.00",
                                "discount_amount": "4.50",
                                "payment_method": "CASH",
                                "payment_method_name": "Cash",
                                "amount_tendered": "30.00",
                                "change": "4.50",
                                "items_count": 3,
                                "created_at": "2024-01-15T10:30:00Z"
                            }
                        ],
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(
                description="No store context set",
                examples=[
                    OpenApiExample(
                        name="No Store Context Error",
                        value={
                            "error": "No store context set. Please set a store context first.",
                            "code": "NO_STORE_CONTEXT"
                        }
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new sale with unit pricing and discounts",
        request=POSSaleSerializer,
        responses={
            201: OpenApiResponse(
                description="Sale created successfully",
                response=SaleSerializer
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        """Create a new sale with enhanced unit pricing and discount support"""
        serializer = POSSaleSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            sale = serializer.save(user=request.user)
            return Response(SaleSerializer(sale).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=['Sale Items'],
    description="ViewSet for managing sale items. Provides read-only access to sale item details."
)
class SaleItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SaleItem.objects.all()
    serializer_class = SaleItemSerializer

    @extend_schema(
        description="List all sale items",
        responses={
            200: OpenApiResponse(
                description="List of sale items retrieved successfully",
                response=SaleItemSerializer
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(
    tags=['Discounts'],
    description="ViewSet for managing discounts. Provides CRUD operations for discount management."
)
class DiscountViewSet(viewsets.ModelViewSet):
    queryset = Discount.objects.all()
    serializer_class = DiscountSerializer

    @extend_schema(
        description="List all discounts",
        responses={
            200: OpenApiResponse(
                description="List of discounts retrieved successfully",
                response=DiscountSerializer,
                examples=[
                    OpenApiExample(
                        name="Discount List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Bulk Purchase Discount",
                                "description": "10% off for purchases over $50",
                                "discount_type": "percentage",
                                "value": "10.00",
                                "minimum_quantity": 1,
                                "maximum_discount": "25.00",
                                "is_active": True,
                                "valid_from": "2024-01-01T00:00:00Z",
                                "valid_until": "2024-12-31T23:59:59Z"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Get active discounts",
        responses={
            200: OpenApiResponse(
                description="Active discounts retrieved successfully",
                response=DiscountSerializer
            )
        }
    )
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active discounts"""
        queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


@extend_schema(
    tags=['Sale Discounts'],
    description="ViewSet for managing discounts applied to sales. Provides read-only access to sale discount details."
)
class SaleDiscountViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SaleDiscount.objects.all()
    serializer_class = SaleDiscountSerializer

    @extend_schema(
        description="List all sale discounts",
        responses={
            200: OpenApiResponse(
                description="List of sale discounts retrieved successfully",
                response=SaleDiscountSerializer
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(
    tags=['Returns'],
    description="ViewSet for managing returns. Provides CRUD operations for return management."
)
class ReturnViewSet(viewsets.ModelViewSet):
    queryset = Return.objects.all()
    serializer_class = ReturnSerializer

    def get_queryset(self):
        """Get returns for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return Return.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        description="List all returns for current store",
        responses={
            200: OpenApiResponse(
                description="List of returns retrieved successfully",
                response=ReturnSerializer
            ),
            400: OpenApiResponse(
                description="No store context set",
                examples=[
                    OpenApiExample(
                        name="No Store Context Error",
                        value={
                            "error": "No store context set. Please set a store context first.",
                            "code": "NO_STORE_CONTEXT"
                        }
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        return super().list(request, *args, **kwargs)


@extend_schema(
    tags=['Return Items'],
    description="ViewSet for managing return items. Provides read-only access to return item details."
)
class ReturnItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ReturnItem.objects.all()
    serializer_class = ReturnItemSerializer

    @extend_schema(
        description="List all return items",
        responses={
            200: OpenApiResponse(
                description="List of return items retrieved successfully",
                response=ReturnItemSerializer
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(
    tags=['Payment Methods'],
    description="ViewSet for managing payment methods. Provides read-only access to available payment methods."
)
class PaymentMethodViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PaymentMethod.objects.filter(is_active=True)
    serializer_class = None  # We'll override get_serializer_class
    
    def get_serializer_class(self):
        """Return a simple serializer for payment methods"""
        from rest_framework import serializers
        
        class PaymentMethodListSerializer(serializers.Serializer):
            code = serializers.CharField()
            display_name = serializers.CharField()
            is_active = serializers.BooleanField()
        
        return PaymentMethodListSerializer
    
    @extend_schema(
        description="List all active payment methods",
        responses={
            200: OpenApiResponse(
                description="List of payment methods retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Payment Methods Example",
                        value=[
                            {
                                "code": "cash",
                                "display_name": "Cash"
                            },
                            {
                                "code": "mpesa",
                                "display_name": "Mpesa"
                            },
                            {
                                "code": "o-till",
                                "display_name": "OTill"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        payment_methods = self.get_queryset()
        data = [
            {
                'code': pm.code,
                'display_name': pm.display_name,
                'is_active': pm.is_active
            }
            for pm in payment_methods
        ]
        return Response(data)


@extend_schema(
    tags=['Payments'],
    description="ViewSet for managing payments. Provides CRUD operations for payment management."
)
class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    def get_queryset(self):
        """Get payments for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return Payment.objects.none()
        
        return queryset.filter(sale__store=current_store)

    @extend_schema(
        description="List all payments for current store",
        responses={
            200: OpenApiResponse(
                description="List of payments retrieved successfully",
                response=PaymentSerializer
            ),
            400: OpenApiResponse(
                description="No store context set",
                examples=[
                    OpenApiExample(
                        name="No Store Context Error",
                        value={
                            "error": "No store context set. Please set a store context first.",
                            "code": "NO_STORE_CONTEXT"
                        }
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Get payment summary for current store",
        responses={
            200: OpenApiResponse(
                description="Payment summary retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Payment Summary Example",
                        value={
                            "total_payments": 150,
                            "total_amount": "12500.00",
                            "by_payment_type": {
                                "Sale": {"count": 120, "amount": "10000.00"},
                                "Return": {"count": 30, "amount": "2500.00"}
                            },
                            "by_payment_method": {
                                "Cash": {"count": 80, "amount": "6000.00"},
                                "Mpesa": {"count": 50, "amount": "4500.00"},
                                "OTill": {"count": 20, "amount": "2000.00"}
                            }
                        },
                        response_only=True
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get payment summary for current store"""
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        # Get date range from query parameters
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid date_from format. Use YYYY-MM-DD'}, status=400)
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid date_to format. Use YYYY-MM-DD'}, status=400)
        
        summary = PaymentService.get_payment_summary(current_store, date_from, date_to)
        return Response(summary)


@extend_schema(
    tags=['Ledger'],
    description="ViewSet for managing ledger entries. Provides read-only access to financial ledger."
)
class LedgerEntryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LedgerEntry.objects.all()
    serializer_class = LedgerEntrySerializer

    def get_queryset(self):
        """Get ledger entries for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return LedgerEntry.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        description="List all ledger entries for current store",
        responses={
            200: OpenApiResponse(
                description="List of ledger entries retrieved successfully",
                response=LedgerEntrySerializer
            ),
            400: OpenApiResponse(
                description="No store context set",
                examples=[
                    OpenApiExample(
                        name="No Store Context Error",
                        value={
                            "error": "No store context set. Please set a store context first.",
                            "code": "NO_STORE_CONTEXT"
                        }
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Get current store balance",
        responses={
            200: OpenApiResponse(
                description="Store balance retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Balance Example",
                        value={
                            "store_id": "uuid-store-id",
                            "store_name": "Main Store",
                            "current_balance": "12500.00",
                            "last_updated": "2024-01-15T10:30:00Z"
                        },
                        response_only=True
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def balance(self, request):
        """Get current store balance"""
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        balance = LedgerService.get_store_balance(current_store)
        last_entry = LedgerEntry.objects.filter(store=current_store).order_by('-date').first()
        
        return Response({
            'store_id': str(current_store.id),
            'store_name': current_store.name,
            'current_balance': str(balance),
            'last_updated': last_entry.date if last_entry else None
        })

    @extend_schema(
        description="Get ledger summary for current store",
        responses={
            200: OpenApiResponse(
                description="Ledger summary retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Ledger Summary Example",
                        value={
                            "total_entries": 150,
                            "total_credits": "15000.00",
                            "total_debits": "2500.00",
                            "current_balance": "12500.00",
                            "entries": [
                                {
                                    "id": "uuid-entry-id",
                                    "date": "2024-01-15T10:30:00Z",
                                    "entry_type": "credit",
                                    "amount": "100.00",
                                    "description": "Sale payment - uuid-sale-id",
                                    "balance_after": "12600.00",
                                    "payment_reference": "PAY123"
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            )
        }
    )
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get ledger summary for current store"""
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        # Get date range from query parameters
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid date_from format. Use YYYY-MM-DD'}, status=400)
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid date_to format. Use YYYY-MM-DD'}, status=400)
        
        summary = LedgerService.get_ledger_summary(current_store, date_from, date_to)
        return Response(summary)
