from rest_framework import serializers
from .models import Order, OrderItem
from customers.serializers import CustomerSerializer
from decimal import Decimal

class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'formulation', 'unit', 'quantity', 'unit_price', 'total_price']
        read_only_fields = ['total_price']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_details = CustomerSerializer(source='customer', read_only=True)
    
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['total_amount', 'amount_paid', 'status', 'created_at', 'updated_at', 'delivery_person']

class CreateOrderSerializer(serializers.ModelSerializer):
    items = serializers.ListField(child=serializers.DictField(), write_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'customer', 'store', 'delivery_address', 'delivery_notes', 'scheduled_date', 'items', 'payment_status', 'total_amount']
        read_only_fields = ['id', 'total_amount']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        order = Order.objects.create(**validated_data)
        
        total_amount = Decimal('0.00')
        for item_data in items_data:
            # item_data should contain formulation_id, unit_id, quantity, unit_price
            quantity = item_data.get('quantity')
            unit_price = Decimal(str(item_data.get('unit_price')))
            
            item = OrderItem.objects.create(
                order=order,
                formulation_id=item_data.get('formulation_id'),
                unit_id=item_data.get('unit_id'),
                quantity=quantity,
                unit_price=unit_price,
                total_price=quantity * unit_price
            )
            total_amount += item.total_price
            
        order.total_amount = total_amount
        order.save()
        return order
