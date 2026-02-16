from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from decimal import Decimal
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiExample
)
from .serializers import (
    MedicineSerializer,
    MedicineFormulationSerializer,
    POSFormulationSerializer,
    FormulationUnitPriceSerializer,
    InventoryBatchSerializer,
    StockTransferSerializer,
    StockAdjustmentSerializer,
    UnitSerializer,
    UnitConversionSerializer,
    InventoryTransactionSerializer,
    InitialInventorySetupSerializer,
    BulkInventoryImportSerializer,
    CategorySerializer
)
from .models import (
    Medicine,
    MedicineFormulation,
    InventoryBatch,
    Unit,
    UnitConversion,
    InventoryTransaction,
    FormulationUnitPrice,
    Category
)
from .schemas import *
from django.db import models
# Store context is now handled via middleware and request.current_store


@extend_schema(
    tags=['Categories'],
    description="ViewSet for managing medicine categories. Provides CRUD operations for category management."
)
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_queryset(self):
        """Filter categories by current user's tenant"""
        if self.request.user and hasattr(self.request.user, 'tenant'):
            queryset = Category.objects.filter(tenant=self.request.user.tenant)
            
            # Filter by search term
            search = self.request.query_params.get('search', None)
            if search:
                queryset = queryset.filter(name__icontains=search)
            
            # Filter by active status
            is_active = self.request.query_params.get('is_active', None)
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() == 'true')
            
            return queryset
        return Category.objects.none()

    def perform_create(self, serializer):
        """Automatically set tenant when creating a category"""
        serializer.save(tenant=self.request.user.tenant)

    @extend_schema(
        description="List all categories in the tenant",
        responses={200: CATEGORY_LIST_RESPONSE},
        parameters=[CATEGORY_SEARCH_PARAMETER, CATEGORY_ACTIVE_PARAMETER],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new category",
        request=CategorySerializer,
        responses={201: CATEGORY_CREATE_RESPONSE},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Retrieve a specific category",
        responses={200: CATEGORY_CREATE_RESPONSE},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        description="Update a category",
        request=CategorySerializer,
        responses={200: CATEGORY_CREATE_RESPONSE},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        description="Partially update a category",
        request=CategorySerializer,
        responses={200: CATEGORY_CREATE_RESPONSE},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        description="Delete a category",
        responses={204: OpenApiResponse(description="Category deleted successfully")},
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


@extend_schema(
    tags=['Medicines'],
    description="ViewSet for managing medicines. Provides CRUD operations for medicine management."
)
class MedicineViewSet(viewsets.ModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer

    def get_queryset(self):
        """Filter medicines by current user's tenant"""
        if self.request.user and hasattr(self.request.user, 'tenant'):
            queryset = Medicine.objects.filter(tenant=self.request.user.tenant)
            
            # Filter by search term
            search = self.request.query_params.get('search', None)
            if search:
                queryset = queryset.filter(name__icontains=search)
            
            # Filter by category
            category = self.request.query_params.get('category', None)
            if category:
                queryset = queryset.filter(categories__id=category)
            
            return queryset.distinct()
        return Medicine.objects.none()

    def perform_create(self, serializer):
        """Automatically set tenant when creating a medicine"""
        serializer.save(tenant=self.request.user.tenant)

    @extend_schema(
        description="List all medicines in the tenant",
        responses={200: MEDICINE_LIST_RESPONSE},
        parameters=[MEDICINE_SEARCH_PARAMETER, MEDICINE_CATEGORY_PARAMETER],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new medicine",
        request=MedicineSerializer,
        responses={
            201: OpenApiResponse(
                description="Medicine created successfully",
                response=MedicineSerializer,
                examples=[
                    OpenApiExample(
                        name="Medicine Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "Ibuprofen",
                            "description": "Anti-inflammatory medication",
                            "formulations": []
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get medicine details with formulations",
        responses={
            200: OpenApiResponse(
                description="Medicine details retrieved successfully",
                response=MedicineSerializer,
                examples=[
                    OpenApiExample(
                        name="Medicine Details Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "Paracetamol",
                            "description": "Pain reliever and fever reducer",
                            "formulations": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440001",
                                    "strength": "500mg",
                                    "form": "Tablet",
                                    "manufacturer": "ABC Pharmaceuticals",
                                    "price_per_pack": "5.99",
                                    "pack_size": 20
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Medicine not found")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


@extend_schema(
    tags=['Medicine Formulations'],
    description="ViewSet for managing medicine formulations. Provides CRUD operations for formulation management."
)
class MedicineFormulationViewSet(viewsets.ModelViewSet):
    queryset = MedicineFormulation.objects.all()
    serializer_class = MedicineFormulationSerializer

    def get_queryset(self):
        """Filter formulations by current user's tenant"""
        if self.request.user and hasattr(self.request.user, 'tenant'):
            return MedicineFormulation.objects.filter(
                medicine__tenant=self.request.user.tenant
            )
        return MedicineFormulation.objects.none()

    @extend_schema(
        description="List all formulations in the tenant",
        responses={
            200: OpenApiResponse(
                description="List of formulations retrieved successfully",
                response=MedicineFormulationSerializer,
                examples=[
                    OpenApiExample(
                        name="Formulation List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "medicine": "550e8400-e29b-41d4-a716-446655440001",
                                "medicine_name": "Paracetamol",
                                "strength": "500mg",
                                "form": "Tablet",
                                "manufacturer": "ABC Pharmaceuticals",
                                "price_per_pack": "5.99",
                                "pack_size": 20,
                                "is_tax_inclusive": True,
                                "tax_rate": "0.08",
                                "is_prescription_required": False
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        },
        parameters=[FORMULATION_MEDICINE_PARAMETER],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new formulation",
        request=MedicineFormulationSerializer,
        responses={
            201: OpenApiResponse(
                description="Formulation created successfully",
                response=MedicineFormulationSerializer,
                examples=[
                    OpenApiExample(
                        name="Formulation Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "medicine": "550e8400-e29b-41d4-a716-446655440001",
                            "medicine_name": "Paracetamol",
                            "strength": "500mg",
                            "form": "Tablet",
                            "manufacturer": "ABC Pharmaceuticals",
                            "price_per_pack": "5.99",
                            "pack_size": 20
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get formulations with stock information for POS",
        responses={
            200: OpenApiResponse(
                description="Formulations with stock information retrieved successfully",
                response=POSFormulationSerializer,
                examples=[
                    OpenApiExample(
                        name="POS Formulation Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "medicine": "550e8400-e29b-41d4-a716-446655440001",
                                "medicine_name": "Paracetamol",
                                "medicine_description": "Pain reliever and fever reducer",
                                "strength": "500mg",
                                "form": "TABLET",
                                "manufacturer": "ABC Pharmaceuticals",
                                "price_per_pack": "5.99",
                                "pack_size": 20,
                                "is_tax_inclusive": True,
                                "tax_rate": "0.08",
                                "is_prescription_required": False,
                                "total_stock": 150,
                                "available_stock": 120,
                                "expiring_soon": 30,
                                "low_stock": False,
                                "unit_prices": {
                                    "tab": "0.25",
                                    "pack": "4.50"
                                },
                                "available_units": ["tab", "pack"],
                                "unit_details": [
                                    {
                                        "unit_id": "510fd794-cd9c-4004-bf3c-5027762c6b8d",
                                        "unit_name": "Tablet",
                                        "unit_symbol": "tab",
                                        "sell_price": "0.25",
                                        "is_active": True
                                    },
                                    {
                                        "unit_id": "f0bc6610-2671-4a0b-8fd4-7ba8666b8c32",
                                        "unit_name": "Pack",
                                        "unit_symbol": "pack",
                                        "sell_price": "4.50",
                                        "is_active": True
                                    }
                                ],
                                "base_unit_name": "Tablet",
                                "base_unit_symbol": "tab"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        },
        parameters=[FORMULATION_MEDICINE_PARAMETER],
    )
    @action(detail=False, methods=['get'])
    def pos_list(self, request):
        """Get formulations with stock information for POS use"""
        queryset = self.get_queryset()
        
        # Apply filters if provided
        medicine_id = request.query_params.get('medicine')
        if medicine_id:
            queryset = queryset.filter(medicine_id=medicine_id)
        
        # Use POS serializer for enhanced stock information
        serializer = POSFormulationSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)


@extend_schema(
    tags=['Formulation Unit Prices'],
    description="ViewSet for managing unit-specific pricing for formulations."
)
class FormulationUnitPriceViewSet(viewsets.ModelViewSet):
    queryset = FormulationUnitPrice.objects.all()
    serializer_class = FormulationUnitPriceSerializer

    @extend_schema(
        description="List all unit prices for a formulation",
        responses={
            200: OpenApiResponse(
                description="Unit prices retrieved successfully",
                response=FormulationUnitPriceSerializer,
                examples=[
                    OpenApiExample(
                        name="Unit Prices Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "formulation": "550e8400-e29b-41d4-a716-446655440001",
                                "unit": "550e8400-e29b-41d4-a716-446655440002",
                                "unit_name": "Tablet",
                                "unit_symbol": "tab",
                                "sell_price": "0.25",
                                "is_active": True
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
        description="Create a new unit price for a formulation",
        request=FormulationUnitPriceSerializer,
        responses={
            201: OpenApiResponse(
                description="Unit price created successfully",
                response=FormulationUnitPriceSerializer
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get unit prices for a specific formulation",
        responses={
            200: OpenApiResponse(
                description="Unit prices for formulation retrieved successfully",
                response=FormulationUnitPriceSerializer
            )
        }
    )
    @action(detail=False, methods=['get'])
    def by_formulation(self, request):
        """Get unit prices for a specific formulation"""
        formulation_id = request.query_params.get('formulation')
        if not formulation_id:
            return Response(
                {"error": "formulation parameter is required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(formulation_id=formulation_id)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


@extend_schema(
    tags=['Inventory Batches'],
    description="ViewSet for managing inventory batches. Provides CRUD operations for batch management."
)
class InventoryBatchViewSet(viewsets.ModelViewSet):
    queryset = InventoryBatch.objects.all()
    serializer_class = InventoryBatchSerializer

    def get_queryset(self):
        """Get inventory batches for current store"""
        queryset = super().get_queryset()
        
        # Get current store context from request
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return InventoryBatch.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        description="List all inventory batches for current store",
        responses={
            200: OpenApiResponse(
                description="List of inventory batches retrieved successfully",
                response=InventoryBatchSerializer,
                examples=[
                    OpenApiExample(
                        name="Batch List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "formulation": "550e8400-e29b-41d4-a716-446655440001",
                                "formulation_name": "Paracetamol",
                                "formulation_details": "500mg Tablet",
                                "store": "550e8400-e29b-41d4-a716-446655440002",
                                "store_name": "Main Store",
                                "batch_number": "BATCH001",
                                "expiry_date": "2025-12-31",
                                "quantity": 100,
                                "days_to_expiry": 365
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
        },
        parameters=[BATCH_FORMULATION_PARAMETER],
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
        description="Create a new inventory batch",
        request=InventoryBatchSerializer,
        responses={
            201: OpenApiResponse(
                description="Inventory batch created successfully",
                response=InventoryBatchSerializer,
                examples=[
                    OpenApiExample(
                        name="Batch Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "formulation": "550e8400-e29b-41d4-a716-446655440001",
                            "formulation_name": "Paracetamol 500mg Tablet",
                            "store": "550e8400-e29b-41d4-a716-446655440002",
                            "store_name": "Main Store",
                            "batch_number": "BATCH001",
                            "expiry_date": "2025-12-31",
                            "quantity": 100,
                            "days_to_expiry": 365
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Transfer stock between stores",
        request=StockTransferSerializer,
        responses={
            200: OpenApiResponse(
                description="Stock transfer completed successfully",
                examples=[
                    OpenApiExample(
                        name="Transfer Success Example",
                        value={
                            "message": "Stock transfer completed successfully",
                            "transfer_id": "550e8400-e29b-41d4-a716-446655440000",
                            "from_store": "Main Store",
                            "to_store": "Branch Store",
                            "items_transferred": 5
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid transfer data")
        }
    )
    @action(detail=False, methods=['post'])
    def transfer_stock(self, request):
        """Transfer stock between stores"""
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        serializer = StockTransferSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        data = serializer.validated_data
        
        try:
            # Import the service here to avoid circular imports
            from .services import InventoryService
            
            # Perform the stock transfer
            transfer_result = InventoryService.transfer_stock(
                from_store_id=data['from_store_id'],
                to_store_id=data['to_store_id'],
                formulation_id=data['formulation_id'],
                quantity=data['quantity'],
                user_id=request.user.id,
                reason=data.get('reason', 'Store Transfer')
            )
            
            return Response({
                'message': 'Stock transfer completed successfully',
                'transfer_id': str(transfer_result['transfer_id']),
                'from_store': transfer_result['from_store_name'],
                'to_store': transfer_result['to_store_name'],
                'items_transferred': data['quantity'],
                'formulation': transfer_result['formulation_name']
            })
            
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=400)
        except Exception as e:
            return Response({
                'error': 'An error occurred during stock transfer',
                'details': str(e)
            }, status=500)

    @extend_schema(
        description="Deduct stock using FEFO (First Expired, First Out) logic",
        request=serializers.Serializer,
        responses={
            200: OpenApiResponse(
                description="Stock deduction completed successfully",
                examples=[
                    OpenApiExample(
                        name="Deduction Success Example",
                        value={
                            "message": "Stock deduction completed successfully",
                            "deduction_id": "550e8400-e29b-41d4-a716-446655440014",
                            "formulation": "Paracetamol 500mg Tablet",
                            "quantity_deducted": 5,
                            "remaining_stock": 95,
                            "batches_used": [
                                {
                                    "batch_number": "BATCH001",
                                    "quantity_deducted": 5,
                                    "remaining_quantity": 95
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data or insufficient stock")
        }
    )
    @action(detail=False, methods=['post'])
    def deduct_stock(self, request):
        """Deduct stock using FEFO logic"""
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        # Validate required fields
        formulation_id = request.data.get('formulation')
        quantity = request.data.get('quantity')
        reference_id = request.data.get('reference_id')
        reason = request.data.get('reason', 'Customer sale')
        
        if not all([formulation_id, quantity, reference_id]):
            return Response({
                'error': 'formulation, quantity, and reference_id are required'
            }, status=400)
        
        try:
            # Import the service here to avoid circular imports
            from .services import InventoryService
            
            # Check if sufficient stock is available
            if not InventoryService.check_stock_availability(
                current_store.id, formulation_id, quantity
            ):
                # Get available stock for better error message
                total_stock = sum(
                    batch.quantity for batch in 
                    InventoryBatch.objects.filter(
                        store=current_store,
                        formulation_id=formulation_id,
                        quantity__gt=0
                    )
                )
                return Response({
                    'error': 'Insufficient stock',
                    'message': f'Only {total_stock} units available, requested {quantity}',
                    'available_stock': total_stock,
                    'requested_quantity': quantity,
                    'shortfall': quantity - total_stock
                }, status=400)
            
            # Perform the stock deduction
            deduction_result = InventoryService.deduct_stock(
                store_id=current_store.id,
                formulation_id=formulation_id,
                quantity=quantity,
                reference_id=reference_id,
                reason=reason
            )
            
            return Response({
                'message': 'Stock deduction completed successfully',
                'deduction_id': str(deduction_result['deduction_id']),
                'formulation': deduction_result['formulation_name'],
                'quantity_deducted': quantity,
                'remaining_stock': deduction_result['remaining_stock'],
                'batches_used': deduction_result['batches_used']
            })
            
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=400)
        except Exception as e:
            return Response({
                'error': 'An error occurred during stock deduction',
                'details': str(e)
            }, status=500)

    @extend_schema(
        description="Adjust stock quantity for a batch",
        request=StockAdjustmentSerializer,
        responses={
            200: OpenApiResponse(
                description="Stock adjustment completed successfully",
                examples=[
                    OpenApiExample(
                        name="Adjustment Success Example",
                        value={
                            "message": "Stock adjustment completed successfully",
                            "adjustment_id": "550e8400-e29b-41d4-a716-446655440000",
                            "batch": "BATCH001",
                            "quantity_adjusted": 10,
                            "new_quantity": 90
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid adjustment data")
        }
    )
    @action(detail=False, methods=['post'])
    def adjust_stock(self, request):
        """Adjust stock quantity for a batch"""
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please set a store context first.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        serializer = StockAdjustmentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        
        data = serializer.validated_data
        
        try:
            # Import the service here to avoid circular imports
            from .services import InventoryService
            
            # Get the batch to verify it exists and belongs to current store
            batch = InventoryBatch.objects.get(
                id=data['batch_id'],
                store=current_store
            )
            
            # Perform the stock adjustment
            adjustment_result = InventoryService.adjust_stock(
                store_id=current_store.id,
                batch_id=data['batch_id'],
                new_quantity=data['new_quantity'],
                user_id=request.user.id,
                reason=data['reason']
            )
            
            return Response({
                'message': 'Stock adjustment completed successfully',
                'adjustment_id': str(adjustment_result['adjustment_id']),
                'batch': batch.batch_number,
                'quantity_adjusted': adjustment_result['quantity_adjusted'],
                'new_quantity': data['new_quantity'],
                'formulation': adjustment_result['formulation_name']
            })
            
        except InventoryBatch.DoesNotExist:
            return Response({
                'error': 'Batch not found or does not belong to current store'
            }, status=404)
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=400)
        except Exception as e:
            print(e)
            return Response({
                'error': 'An error occurred during stock adjustment',
                'details': str(e)
            }, status=500)


@extend_schema(
    tags=['Units'],
    description="ViewSet for managing units. Provides CRUD operations for unit management."
)
class UnitViewSet(viewsets.ModelViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer

    def get_queryset(self):
        """Filter units by current user's tenant"""
        if self.request.user and hasattr(self.request.user, 'tenant'):
            return Unit.objects.filter(tenant=self.request.user.tenant)
        return Unit.objects.none()

    def perform_create(self, serializer):
        """Automatically set tenant when creating a unit"""
        serializer.save(tenant=self.request.user.tenant)

    @extend_schema(
        description="List all units",
        responses={
            200: OpenApiResponse(
                description="List of units retrieved successfully",
                response=UnitSerializer,
                examples=[
                    OpenApiExample(
                        name="Unit List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Tablet",
                                "symbol": "tab"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new unit",
        request=UnitSerializer,
        responses={
            201: OpenApiResponse(
                description="Unit created successfully",
                response=UnitSerializer,
                examples=[
                    OpenApiExample(
                        name="Unit Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "Tablet",
                            "symbol": "tab"
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data provided")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


@extend_schema(
    tags=['Unit Conversions'],
    description="ViewSet for managing unit conversions. Provides CRUD operations for conversion management."
)
class UnitConversionViewSet(viewsets.ModelViewSet):
    queryset = UnitConversion.objects.all()
    serializer_class = UnitConversionSerializer

    def get_queryset(self):
        """Filter unit conversions by current user's tenant"""
        if self.request.user and hasattr(self.request.user, 'tenant'):
            return UnitConversion.objects.filter(
                formulation__medicine__tenant=self.request.user.tenant
            )
        return UnitConversion.objects.none()

    @extend_schema(
        description="List all unit conversions",
        responses={
            200: OpenApiResponse(
                description="List of unit conversions retrieved successfully",
                response=UnitConversionSerializer,
                examples=[
                    OpenApiExample(
                        name="Conversion List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "formulation": "550e8400-e29b-41d4-a716-446655440001",
                                "from_unit": "550e8400-e29b-41d4-a716-446655440002",
                                "to_unit": "550e8400-e29b-41d4-a716-446655440003",
                                "factor": 10.0,
                                "from_unit_name": "Bottle",
                                "to_unit_name": "Tablet"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        },
        parameters=[CONVERSION_FROM_UNIT_PARAMETER, CONVERSION_TO_UNIT_PARAMETER],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(
    tags=['Inventory Transactions'],
    description="ViewSet for managing inventory transactions. Provides read-only access to transaction history."
)
class InventoryTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InventoryTransaction.objects.all()
    serializer_class = InventoryTransactionSerializer

    def get_queryset(self):
        """Get inventory transactions for current store"""
        queryset = super().get_queryset()
        
        # Get current store context
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return InventoryTransaction.objects.none()
        
        return queryset.filter(store=current_store)

    @extend_schema(
        description="List all inventory transactions for current store",
        responses={
            200: OpenApiResponse(
                description="List of inventory transactions retrieved successfully",
                response=InventoryTransactionSerializer,
                examples=[
                    OpenApiExample(
                        name="Transaction List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "transaction_type": "SALE",
                                "formulation": "550e8400-e29b-41d4-a716-446655440001",
                                "batch": "550e8400-e29b-41d4-a716-446655440002",
                                "quantity": -5,
                                "store": "550e8400-e29b-41d4-a716-446655440003",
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
        },
        parameters=[TRANSACTION_TYPE_PARAMETER],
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
    tags=['Products'],
    description="ViewSet for POS products with stock information. Provides product data optimized for Point of Sale operations."
)
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MedicineFormulation.objects.all()
    serializer_class = POSFormulationSerializer

    def get_queryset(self):
        """Get formulations that have stock in current store"""
        queryset = super().get_queryset()
        
        # Get current store context from request
        current_store = getattr(self.request, 'current_store', None)
        if not current_store:
            return MedicineFormulation.objects.none()
        
        # Filter formulations that have stock in current store
        formulations_with_stock = InventoryBatch.objects.filter(
            store=current_store,
            quantity__gt=0
        ).values_list('formulation_id', flat=True).distinct()
        
        return queryset.filter(id__in=formulations_with_stock)

    @extend_schema(
        description="List all products with stock information for POS",
        responses={
            200: OpenApiResponse(
                description="Products with stock information retrieved successfully",
                response=POSFormulationSerializer,
                examples=[
                    OpenApiExample(
                        name="POS Products Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "medicine": "550e8400-e29b-41d4-a716-446655440001",
                                "medicine_name": "Acetaminophen",
                                "medicine_description": "Pain reliever and fever reducer",
                                "strength": "500mg",
                                "form": "TABLET",
                                "manufacturer": "HealthFirst Pharma",
                                "price_per_pack": "4.50",
                                "pack_size": 24,
                                "is_tax_inclusive": True,
                                "tax_rate": "0.08",
                                "is_prescription_required": False,
                                "total_stock": 150,
                                "available_stock": 120,
                                "expiring_soon": 30,
                                "low_stock": False,
                                "unit_prices": {
                                    "tab": "0.25",
                                    "pack": "4.50"
                                },
                                "available_units": ["tab", "pack"],
                                "unit_details": [
                                    {
                                        "unit_id": "510fd794-cd9c-4004-bf3c-5027762c6b8d",
                                        "unit_name": "Tablet",
                                        "unit_symbol": "tab",
                                        "sell_price": "0.25",
                                        "is_active": True
                                    },
                                    {
                                        "unit_id": "f0bc6610-2671-4a0b-8fd4-7ba8666b8c32",
                                        "unit_name": "Pack",
                                        "unit_symbol": "pack",
                                        "sell_price": "4.50",
                                        "is_active": True
                                    }
                                ],
                                "base_unit_name": "Tablet",
                                "base_unit_symbol": "tab"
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
        },
        parameters=[
            OpenApiParameter(
                name='medicine',
                type=str,
                location=OpenApiParameter.QUERY,
                description="Filter products by medicine ID"
            ),
            OpenApiParameter(
                name='search',
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search products by medicine name or formulation details"
            ),
            OpenApiParameter(
                name='in_stock',
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Filter to show only products with available stock"
            ),
            OpenApiParameter(
                name='low_stock',
                type=bool,
                location=OpenApiParameter.QUERY,
                description="Filter to show only low stock products"
            )
        ],
    )
    def list(self, request, *args, **kwargs):
        """Get products with stock information for POS use"""
        # Check if user has set a store context
        current_store = getattr(request, 'current_store', None)
        if not current_store:
            return Response({
                'error': 'No store context set. Please include X-Store-Code header.',
                'code': 'NO_STORE_CONTEXT'
            }, status=400)
        
        queryset = self.get_queryset()
        
        # Apply filters
        medicine_id = request.query_params.get('medicine')
        if medicine_id:
            queryset = queryset.filter(medicine_id=medicine_id)
        
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                models.Q(medicine__name__icontains=search) |
                models.Q(strength__icontains=search) |
                models.Q(form__icontains=search) |
                models.Q(manufacturer__icontains=search)
            )
        
        # Use POS serializer with current store context
        context = {'request': request, 'current_store': current_store}
        serializer = self.get_serializer(queryset, many=True, context=context)
        data = serializer.data
        
        # Apply additional filters after serialization
        in_stock = request.query_params.get('in_stock')
        if in_stock and in_stock.lower() == 'true':
            data = [item for item in data if item.get('available_stock', 0) > 0]
        
        low_stock = request.query_params.get('low_stock')
        if low_stock and low_stock.lower() == 'true':
            data = [item for item in data if item.get('low_stock', False)]
        
        return Response(data)


@extend_schema(
    tags=['Initial Inventory Setup'],
    description="ViewSet for initial inventory setup and bulk operations."
)
class InitialInventoryViewSet(viewsets.ViewSet):

    @extend_schema(
        description="Set up initial inventory for the pharmacy",
        request=InitialInventorySetupSerializer,
        responses={
            201: OpenApiResponse(
                description="Bulk import completed successfully",
                examples=[
                    OpenApiExample(
                        name="Bulk Import Success Example",
                        value={
                            "message": "Bulk import completed successfully",
                            "items_imported": 50,
                            "items_skipped": 2,
                            "errors": []
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data or validation errors")
        }
    )
    @action(detail=False, methods=['post'])
    def setup(self, request):
        # Implementation for initial inventory setup
        return Response({'message': 'Initial inventory setup completed'})

    @extend_schema(
        description="Validate inventory data before import",
        request=BulkInventoryImportSerializer,
        responses={
            200: OpenApiResponse(
                description="Data validation completed",
                examples=[
                    OpenApiExample(
                        name="Validation Success Example",
                        value={
                            "valid": True,
                            "errors": [],
                            "warnings": ["Some items have missing expiry dates"]
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data format")
        }
    )
    @action(detail=False, methods=['post'])
    def validate(self, request):
        # Implementation for data validation
        return Response({'message': 'Data validation completed'})

    @extend_schema(
        description="Get inventory template for bulk import",
        responses={
            200: OpenApiResponse(
                description="Template generated successfully",
                examples=[
                    OpenApiExample(
                        name="Template Example",
                        value={
                            "template_url": "https://api.example.com/templates/inventory_import.xlsx",
                            "template_format": "Excel",
                            "columns": ["Medicine Name", "Strength", "Form", "Quantity", "Expiry Date"]
                        },
                        response_only=True
                    )
                ]
            )
        },
    )
    @action(detail=False, methods=['get'])
    def template(self, request):
        # Implementation for template generation
        return Response({'message': 'Template generated'})

    @extend_schema(
        description="Get current inventory summary",
        responses={
            200: OpenApiResponse(
                description="Inventory summary retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Summary Example",
                        value={
                            "total_medicines": 150,
                            "total_formulations": 300,
                            "total_batches": 500,
                            "low_stock_items": 5,
                            "expiring_soon": 10
                        },
                        response_only=True
                    )
                ]
            )
        },
    )
    @action(detail=False, methods=['get'])
    def summary(self, request):
        # Implementation for inventory summary
        return Response({'message': 'Inventory summary retrieved'})

    @extend_schema(
        description="Bulk import inventory data",
        request=BulkInventoryImportSerializer,
        responses={
            201: OpenApiResponse(
                description="Bulk import completed successfully",
                examples=[
                    OpenApiExample(
                        name="Bulk Import Success Example",
                        value={
                            "message": "Bulk import completed successfully",
                            "items_imported": 50,
                            "items_skipped": 2,
                            "errors": []
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid data or validation errors")
        }
    )
    @action(detail=False, methods=['post'])
    def bulk_import(self, request):
        """Bulk import medicines, categories, and inventory data"""
        serializer = BulkInventoryImportSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        tenant = request.user.tenant
        
        try:
            with transaction.atomic():
                items_imported = 0
                items_skipped = 0
                errors = []
                
                # Import units first
                units_created = {}
                for unit_data in data.get('units', []):
                    try:
                        unit, created = Unit.objects.get_or_create(
                            tenant=tenant,
                            name=unit_data['name'],
                            defaults={
                                'symbol': unit_data.get('symbol', unit_data['name'][:3].upper())
                            }
                        )
                        units_created[unit.name] = unit
                        if created:
                            items_imported += 1
                    except Exception as e:
                        errors.append(f"Unit {unit_data.get('name', 'Unknown')}: {str(e)}")
                
                # Import medicines and formulations
                for medicine_data in data['medicines']:
                    try:
                        # Create or get medicine
                        medicine, created = Medicine.objects.get_or_create(
                            tenant=tenant,
                            name=medicine_data['name'],
                            defaults={'description': medicine_data.get('description', '')}
                        )
                        
                        # Handle categories
                        if 'category_ids' in medicine_data and medicine_data['category_ids']:
                            categories = Category.objects.filter(
                                id__in=medicine_data['category_ids'],
                                tenant=tenant
                            )
                            medicine.categories.set(categories)
                        
                        if created:
                            items_imported += 1
                        
                        # Create formulations
                        for formulation_data in medicine_data['formulations']:
                            try:
                                formulation, form_created = MedicineFormulation.objects.get_or_create(
                                    medicine=medicine,
                                    strength=formulation_data['strength'],
                                    form=formulation_data['form'],
                                    defaults={
                                        'manufacturer': formulation_data['manufacturer'],
                                        'price_per_pack': formulation_data['price_per_pack'],
                                        'pack_size': formulation_data['pack_size'],
                                        'is_tax_inclusive': formulation_data.get('is_tax_inclusive', True),
                                        'tax_rate': formulation_data.get('tax_rate', Decimal('0.00')),
                                        'is_prescription_required': formulation_data.get('is_prescription_required', False)
                                    }
                                )
                                
                                if form_created:
                                    items_imported += 1
                                
                                # Handle base unit
                                if 'base_unit' in formulation_data and formulation_data['base_unit']:
                                    base_unit = units_created.get(formulation_data['base_unit'])
                                    if base_unit:
                                        formulation.base_unit = base_unit
                                        formulation.save()
                                
                                # Handle unit prices
                                for unit_price_data in formulation_data.get('unit_prices', []):
                                    unit = units_created.get(unit_price_data['unit'])
                                    if unit:
                                        FormulationUnitPrice.objects.get_or_create(
                                            formulation=formulation,
                                            unit=unit,
                                            defaults={'sell_price': unit_price_data['sell_price']}
                                        )
                                
                                # Handle initial stock
                                for stock_data in formulation_data.get('initial_stock', []):
                                    try:
                                        store = Store.objects.get(
                                            id=stock_data['store_id'],
                                            tenant=tenant
                                        )
                                        
                                        batch = InventoryBatch.objects.create(
                                            store=store,
                                            formulation=formulation,
                                            batch_number=stock_data['batch_number'],
                                            expiry_date=stock_data['expiry_date'],
                                            quantity=stock_data['quantity']
                                        )
                                        items_imported += 1
                                    except Store.DoesNotExist:
                                        errors.append(f"Store {stock_data['store_id']} not found for {medicine.name}")
                                    except Exception as e:
                                        errors.append(f"Stock creation failed for {medicine.name}: {str(e)}")
                                
                            except Exception as e:
                                errors.append(f"Formulation creation failed for {medicine.name}: {str(e)}")
                                items_skipped += 1
                    
                    except Exception as e:
                        errors.append(f"Medicine creation failed for {medicine_data.get('name', 'Unknown')}: {str(e)}")
                        items_skipped += 1
                
                return Response({
                    'message': 'Bulk import completed successfully',
                    'items_imported': items_imported,
                    'items_skipped': items_skipped,
                    'errors': errors
                }, status=status.HTTP_201_CREATED)
                
        except Exception as e:
            return Response({
                'message': 'Bulk import failed',
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
