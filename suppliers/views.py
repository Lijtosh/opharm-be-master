from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiResponse
from django.utils import timezone
from datetime import date
from .models import Supplier, PurchaseOrder, PurchaseOrderItem
from .serializers import (
    SupplierSerializer, PurchaseOrderSerializer, PurchaseOrderItemSerializer
)
from inventory.models import InventoryBatch, InventoryTransaction
from core.models import InventoryTransactionType


@extend_schema(
    tags=['Suppliers'],
    description="ViewSet for managing suppliers. Provides CRUD operations for supplier management."
)
class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    
    def get_queryset(self):
        # Filter suppliers by the authenticated user's tenant
        if self.request.user and self.request.user.tenant:
            return Supplier.objects.filter(tenant=self.request.user.tenant)
        return Supplier.objects.none()
    
    def get_serializer_context(self):
        # Pass the request context to the serializer
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @extend_schema(
        description="List all suppliers",
        responses={
            200: OpenApiResponse(
                description="List of suppliers retrieved successfully",
                response=SupplierSerializer,
                examples=[
                    OpenApiExample(
                        name="Suppliers List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "ABC Pharmaceuticals",
                                "contact_person": "John Smith",
                                "email": "contact@abcpharma.com",
                                "phone": "+1234567890",
                                "address": "123 Pharma St, City, State",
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
        description="Create a new supplier",
        request=SupplierSerializer,
        responses={
            201: OpenApiResponse(
                description="Supplier created successfully",
                response=SupplierSerializer,
                examples=[
                    OpenApiExample(
                        name="Supplier Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "XYZ Medical Supplies",
                            "contact_person": "Jane Doe",
                            "email": "contact@xyzmedical.com",
                            "phone": "+1987654321",
                            "address": "456 Medical Ave, City, State",
                            "is_active": True
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid supplier data")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get supplier details",
        responses={
            200: OpenApiResponse(
                description="Supplier details retrieved successfully",
                response=SupplierSerializer,
                examples=[
                    OpenApiExample(
                        name="Supplier Details Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "ABC Pharmaceuticals",
                            "contact_person": "John Smith",
                            "email": "contact@abcpharma.com",
                            "phone": "+1234567890",
                            "address": "123 Pharma St, City, State",
                            "is_active": True
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Supplier not found")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


@extend_schema(
    tags=['Purchase Orders'],
    description="ViewSet for managing purchase orders. Provides CRUD operations for purchase order management."
)
class PurchaseOrderViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseOrderSerializer
    
    def get_queryset(self):
        # Filter purchase orders by the authenticated user's tenant and current store context
        if self.request.user and self.request.user.tenant:
            queryset = PurchaseOrder.objects.filter(store__tenant=self.request.user.tenant)
            
            # If store context is set, filter by current store
            if hasattr(self.request, 'current_store') and self.request.current_store:
                queryset = queryset.filter(store=self.request.current_store)
            
            # Order by creation date (newest first)
            return queryset.order_by('-created_at')
        return PurchaseOrder.objects.none()
    
    def get_serializer_context(self):
        # Pass the request context to the serializer
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @extend_schema(
        description="List all purchase orders",
        responses={
            200: OpenApiResponse(
                description="List of purchase orders retrieved successfully",
                response=PurchaseOrderSerializer,
                examples=[
                    OpenApiExample(
                        name="Purchase Orders List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "order_number": "PO001",
                                "supplier": "550e8400-e29b-41d4-a716-446655440001",
                                "supplier_name": "ABC Pharmaceuticals",
                                "status": "Draft",
                                "total_amount": "1250.75",
                                "item_count": 5,
                                "created_at": "2024-01-15T10:30:00Z",
                                "expected_delivery": "2024-01-25T10:30:00Z"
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
        description="Create a new purchase order",
        request=PurchaseOrderSerializer,
        responses={
            201: OpenApiResponse(
                description="Purchase order created successfully",
                response=PurchaseOrderSerializer,
                examples=[
                    OpenApiExample(
                        name="Purchase Order Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "order_number": "PO001",
                            "supplier": "550e8400-e29b-41d4-a716-446655440001",
                            "supplier_name": "ABC Pharmaceuticals",
                            "status": "PENDING",
                            "total_amount": "1250.75",
                            "item_count": 5,
                            "created_at": "2024-01-15T10:30:00Z",
                            "expected_delivery": "2024-01-25T10:30:00Z"
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid purchase order data")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get purchase order details",
        responses={
            200: OpenApiResponse(
                description="Purchase order details retrieved successfully",
                response=PurchaseOrderSerializer,
                examples=[
                    OpenApiExample(
                        name="Purchase Order Details Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "order_number": "PO001",
                            "supplier": "550e8400-e29b-41d4-a716-446655440001",
                            "supplier_name": "ABC Pharmaceuticals",
                            "status": "Draft",
                            "total_amount": "1250.75",
                            "item_count": 5,
                            "created_at": "2024-01-15T10:30:00Z",
                            "expected_delivery": "2024-01-25T10:30:00Z",
                            "items": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440002",
                                    "formulation": "550e8400-e29b-41d4-a716-446655440003",
                                    "formulation_name": "Paracetamol 500mg",
                                    "quantity": 100,
                                    "unit_price": "5.99",
                                    "total_price": "599.00"
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Purchase order not found")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        description="Get purchase history for a supplier",
        responses={
            200: OpenApiResponse(
                description="Purchase history retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Purchase History Example",
                        value={
                            "supplier_id": "550e8400-e29b-41d4-a716-446655440000",
                            "supplier_name": "ABC Pharmaceuticals",
                            "total_orders": 25,
                            "total_spent": "12500.75",
                            "average_order_value": "500.03",
                            "last_order_date": "2024-01-15T10:30:00Z",
                            "orders": [
                                {
                                    "order_number": "PO001",
                                    "total_amount": "1250.75",
                                    "status": "Received",
                                    "created_at": "2024-01-15T10:30:00Z"
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Supplier not found")
        }
    )
    @action(detail=False, methods=['get'])
    def purchase_history(self, request):
        supplier_id = request.query_params.get('supplier_id')
        if not supplier_id:
            return Response(
                {'error': 'supplier_id parameter required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            supplier = Supplier.objects.get(id=supplier_id)
            orders = PurchaseOrder.objects.filter(supplier=supplier)
            
            total_orders = orders.count()
            total_spent = sum(order.total_amount for order in orders)
            average_order_value = total_spent / total_orders if total_orders > 0 else 0
            last_order = orders.order_by('-created_at').first()

            return Response({
                'supplier_id': str(supplier.id),
                'supplier_name': supplier.name,
                'total_orders': total_orders,
                'total_spent': f"{total_spent:.2f}",
                'average_order_value': f"{average_order_value:.2f}",
                'last_order_date': last_order.created_at.isoformat() if last_order else None,
                'orders': [
                    {
                        'order_number': po.order_number,
                        'total_amount': f"{po.total_amount:.2f}",
                        'status': po.status,
                        'created_at': po.created_at.isoformat()
                    }
                    for po in orders[:10]  # Limit to last 10 orders
                ]
            })
        except Supplier.DoesNotExist:
            return Response(
                {'error': 'Supplier not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    @extend_schema(
        description="Update purchase order status",
        responses={
            200: OpenApiResponse(
                description="Purchase order status updated successfully",
                response=PurchaseOrderSerializer,
                examples=[
                    OpenApiExample(
                        name="Status Update Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "order_number": "PO001",
                            "status": "Ordered",
                            "updated_at": "2024-01-15T10:30:00Z"
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid status"),
            404: OpenApiResponse(description="Not Found - Purchase order not found")
        }
    )
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        purchase_order = self.get_object()
        new_status = request.data.get('status')
        
        valid_statuses = ['Draft', 'Ordered', 'Received']
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        purchase_order.status = new_status
        purchase_order.save()
        
        serializer = self.get_serializer(purchase_order)
        return Response(serializer.data)

    @extend_schema(
        description="Get reception status for a purchase order",
        responses={
            200: OpenApiResponse(
                description="Reception status retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="Reception Status Example",
                        value={
                            "purchase_order_id": "550e8400-e29b-41d4-a716-446655440000",
                            "order_number": "PO001",
                            "status": "Ordered",
                            "total_items": 3,
                            "fully_received_items": 1,
                            "partially_received_items": 1,
                            "pending_items": 1,
                            "items": [
                                {
                                    "item_id": "550e8400-e29b-41d4-a716-446655440001",
                                    "formulation_name": "Paracetamol 500mg",
                                    "ordered_quantity": 100,
                                    "received_quantity": 100,
                                    "remaining_quantity": 0,
                                    "reception_status": "Fully Received"
                                },
                                {
                                    "item_id": "550e8400-e29b-41d4-a716-446655440002",
                                    "formulation_name": "Ibuprofen 400mg",
                                    "ordered_quantity": 200,
                                    "received_quantity": 150,
                                    "remaining_quantity": 50,
                                    "reception_status": "Partially Received"
                                },
                                {
                                    "item_id": "550e8400-e29b-41d4-a716-446655440003",
                                    "formulation_name": "Aspirin 100mg",
                                    "ordered_quantity": 50,
                                    "received_quantity": 0,
                                    "remaining_quantity": 50,
                                    "reception_status": "Pending"
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Purchase order not found")
        }
    )
    @action(detail=True, methods=['get'])
    def reception_status(self, request, pk=None):
        purchase_order = self.get_object()
        items = purchase_order.items.all()
        
        reception_data = []
        fully_received_count = 0
        partially_received_count = 0
        pending_count = 0
        
        for item in items:
            received_qty = getattr(item, 'received_quantity', 0)
            remaining_qty = item.quantity - received_qty
            
            if received_qty >= item.quantity:
                reception_status = "Fully Received"
                fully_received_count += 1
            elif received_qty > 0:
                reception_status = "Partially Received"
                partially_received_count += 1
            else:
                reception_status = "Pending"
                pending_count += 1
            
            reception_data.append({
                'item_id': str(item.id),
                'formulation_name': item.formulation.medicine.name,
                'ordered_quantity': item.quantity,
                'received_quantity': received_qty,
                'remaining_quantity': remaining_qty,
                'reception_status': reception_status
            })
        
        return Response({
            'purchase_order_id': str(purchase_order.id),
            'order_number': getattr(purchase_order, 'order_number', 'N/A'),
            'status': purchase_order.status,
            'total_items': items.count(),
            'fully_received_items': fully_received_count,
            'partially_received_items': partially_received_count,
            'pending_items': pending_count,
            'items': reception_data
        })

    @extend_schema(
        description="Receive items for a purchase order",
        responses={
            200: OpenApiResponse(
                description="Items received successfully",
                examples=[
                    OpenApiExample(
                        name="Receive Items Example",
                        value={
                            "message": "Items received successfully",
                            "purchase_order_id": "550e8400-e29b-41d4-a716-446655440000",
                            "order_number": "PO-20241201-0001",
                            "items_received": 3,
                            "total_quantity": 250,
                            "purchase_order_status": "Ordered",
                            "inventory_updated": True,
                            "fully_received_items": [
                                {
                                    "item_id": "550e8400-e29b-41d4-a716-446655440001",
                                    "formulation_name": "Paracetamol 500mg",
                                    "ordered": 100,
                                    "received": 100,
                                    "status": "Fully Received"
                                }
                            ],
                            "partial_receptions": [
                                {
                                    "item_id": "550e8400-e29b-41d4-a716-446655440002",
                                    "formulation_name": "Ibuprofen 400mg",
                                    "ordered": 200,
                                    "received": 150,
                                    "remaining": 50,
                                    "status": "Partially Received"
                                }
                            ],
                            "summary": {
                                "total_items_in_order": 3,
                                "fully_received_count": 1,
                                "partially_received_count": 1,
                                "pending_items_count": 1
                            }
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid receive data"),
            404: OpenApiResponse(description="Not Found - Purchase order not found")
        }
    )
    @action(detail=True, methods=['post'])
    def receive_items(self, request, pk=None):
        purchase_order = self.get_object()
        received_items = request.data.get('items', [])
        
        if not received_items:
            return Response(
                {'error': 'No items provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        total_quantity = 0
        items_received = 0
        partial_receptions = []
        fully_received_items = []
        
        for item_data in received_items:
            item_id = item_data.get('item_id')
            received_quantity = item_data.get('quantity', 0)
            
            try:
                po_item = PurchaseOrderItem.objects.get(
                    id=item_id,
                    purchase_order=purchase_order
                )
                
                # Store previous received quantity for comparison
                previous_received = getattr(po_item, 'received_quantity', 0)
                
                # Calculate new quantity to add to inventory
                new_quantity = received_quantity - previous_received
                
                # Update received quantity
                po_item.received_quantity = received_quantity
                po_item.save()
                
                total_quantity += received_quantity
                items_received += 1
                
                # Create inventory batch and transaction if new quantity > 0
                if new_quantity > 0:
                    # Generate batch number
                    batch_number = f"PO-{purchase_order.order_number}-{po_item.formulation.medicine.name[:3].upper()}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
                    
                    # Create inventory batch
                    inventory_batch = InventoryBatch.objects.create(
                        store=purchase_order.store,
                        formulation=po_item.formulation,
                        purchase_order_item=po_item,
                        batch_number=batch_number,
                        expiry_date=po_item.expected_delivery,  # Use expected delivery as expiry date
                        quantity=new_quantity
                    )
                    
                    # Get purchase transaction type
                    purchase_type, _ = InventoryTransactionType.objects.get_or_create(
                        code='PURCHASE',
                        defaults={'description': 'Stock purchase'}
                    )
                    
                    # Create inventory transaction
                    InventoryTransaction.objects.create(
                        batch=inventory_batch,
                        store=purchase_order.store,
                        type=purchase_type,
                        quantity_delta=new_quantity,
                        reference_id=str(purchase_order.id),
                        reason=f"Purchase order reception: {purchase_order.order_number}"
                    )
                
                # Track partial vs full receptions
                if received_quantity > 0:
                    if received_quantity >= po_item.quantity:
                        fully_received_items.append({
                            'item_id': str(item_id),
                            'formulation_name': po_item.formulation.medicine.name,
                            'ordered': po_item.quantity,
                            'received': received_quantity,
                            'status': 'Fully Received'
                        })
                    else:
                        partial_receptions.append({
                            'item_id': str(item_id),
                            'formulation_name': po_item.formulation.medicine.name,
                            'ordered': po_item.quantity,
                            'received': received_quantity,
                            'remaining': po_item.quantity - received_quantity,
                            'status': 'Partially Received'
                        })
                        
            except PurchaseOrderItem.DoesNotExist:
                continue
        
        # Check if all items are received
        all_items = purchase_order.items.all()
        all_received = all(
            getattr(item, 'received_quantity', 0) >= item.quantity
            for item in all_items
        )
        
        # Update purchase order status
        if all_received:
            purchase_order.status = 'Received'
        elif any(getattr(item, 'received_quantity', 0) > 0 for item in all_items):
            purchase_order.status = 'Ordered'  # Keep as Ordered if partially received
        purchase_order.save()
        
        return Response({
            'message': 'Items received successfully',
            'purchase_order_id': str(purchase_order.id),
            'order_number': purchase_order.order_number,
            'items_received': items_received,
            'total_quantity': total_quantity,
            'purchase_order_status': purchase_order.status,
            'inventory_updated': True,
            'fully_received_items': fully_received_items,
            'partial_receptions': partial_receptions,
            'summary': {
                'total_items_in_order': all_items.count(),
                'fully_received_count': len(fully_received_items),
                'partially_received_count': len(partial_receptions),
                'pending_items_count': all_items.count() - len(fully_received_items) - len(partial_receptions)
            }
        })


@extend_schema(
    tags=['Purchase Order Items'],
    description="ViewSet for managing purchase order items. Provides CRUD operations for purchase order item management."
)
class PurchaseOrderItemViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseOrderItemSerializer
    
    def get_queryset(self):
        # Filter purchase order items by the authenticated user's tenant and current store context
        if self.request.user and self.request.user.tenant:
            queryset = PurchaseOrderItem.objects.filter(purchase_order__store__tenant=self.request.user.tenant)
            
            # If store context is set, filter by current store
            if hasattr(self.request, 'current_store') and self.request.current_store:
                queryset = queryset.filter(purchase_order__store=self.request.current_store)
            
            return queryset
        return PurchaseOrderItem.objects.none()
    
    def get_serializer_context(self):
        # Pass the request context to the serializer
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @extend_schema(
        description="List all purchase order items",
        responses={
            200: OpenApiResponse(
                description="List of purchase order items retrieved successfully",
                response=PurchaseOrderItemSerializer,
                examples=[
                    OpenApiExample(
                        name="Purchase Order Items List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "purchase_order": "550e8400-e29b-41d4-a716-446655440001",
                                "order_number": "PO001",
                                "formulation": "550e8400-e29b-41d4-a716-446655440002",
                                "formulation_name": "Paracetamol 500mg",
                                "quantity": 100,
                                "received_quantity": 0,
                                "unit_price": "5.99",
                                "total_price": "599.00"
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
        description="Create a new purchase order item",
        request=PurchaseOrderItemSerializer,
        responses={
            201: OpenApiResponse(
                description="Purchase order item created successfully",
                response=PurchaseOrderItemSerializer,
                examples=[
                    OpenApiExample(
                        name="Purchase Order Item Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "purchase_order": "550e8400-e29b-41d4-a716-446655440001",
                            "order_number": "PO001",
                            "formulation": "550e8400-e29b-41d4-a716-446655440002",
                            "formulation_name": "Paracetamol 500mg",
                            "quantity": 100,
                            "received_quantity": 0,
                            "unit_price": "5.99",
                            "total_price": "599.00"
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid purchase order item data")
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
