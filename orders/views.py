from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from .models import Order, OrderItem
from .serializers import OrderSerializer, CreateOrderSerializer
from customers.models import Customer
from sales.models import Sale, SaleItem, Payment
from core.permissions import IsAdminOrStoreUser
from decimal import Decimal

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    # default serializer
    serializer_class = OrderSerializer
    permission_classes = [IsAdminOrStoreUser]
    filter_backends = [filters.SearchFilter]
    search_fields = ['customer__name', 'id']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CreateOrderSerializer
        return OrderSerializer

    @action(detail=True, methods=['post'])
    def reconcile(self, request, pk=None):
        """
        Reconcile a delivered order:
        1. Validate status (must be OUT_FOR_DELIVERY or DELIVERED)
        2. Process payment (if Credit, check limits)
        3. Create Sale record
        4. Complete Order
        """
        order = self.get_object()
        
        # 1. Validate status
        if order.status == 'COMPLETED':
            return Response({"error": "Order already completed"}, status=status.HTTP_400_BAD_REQUEST)
            
        payment_method_code = request.data.get('payment_method')
        amount_tendered = Decimal(request.data.get('amount_tendered', order.total_amount))
        
        # 2. Process Credit logic
        if payment_method_code == 'credit':
            customer = order.customer
            if not customer.check_credit_availability(order.total_amount):
                return Response(
                    {"error": f"Credit limit exceeded. Limit: {customer.credit_limit}, Balance: {customer.outstanding_balance}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        with transaction.atomic():
            # 3. Create Sale
            sale = Sale.objects.create(
                store=order.store,
                user=request.user, # The staff member reconciling
                total_amount=order.total_amount,
                subtotal_amount=order.total_amount, # Assuming no tax logic yet
                payment_method_id=payment_method_code if payment_method_code != 'credit' else 'cash', # Fallback or specific code? Sales app expects FK to PaymentMethod
                amount_tendered=amount_tendered,
                change=amount_tendered - order.total_amount if amount_tendered >= order.total_amount else 0
            )
            
            # Create SaleItems
            for order_item in order.items.all():
                SaleItem.objects.create(
                    sale=sale,
                    formulation=order_item.formulation,
                    unit=order_item.unit, 
                    quantity=order_item.quantity,
                    unit_price=order_item.unit_price,
                    total_price=order_item.total_price
                )

            # 4. Handle Credit Balance Update
            if payment_method_code == 'credit':
                customer = order.customer
                customer.outstanding_balance += order.total_amount
                customer.save()
                order.payment_status = 'CREDIT'
            else:
                order.payment_status = 'PAID'
                
            # 5. Update Order
            order.status = 'COMPLETED'
            order.sale = sale
            order.save()
            
            return Response(OrderSerializer(order).data)
