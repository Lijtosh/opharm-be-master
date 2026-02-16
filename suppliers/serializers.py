from rest_framework import serializers
from .models import Supplier, PurchaseOrder, PurchaseOrderItem
from django.db import models

class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ['id', 'name', 'contact', 'phone', 'email']
        read_only_fields = ['id']
    
    def create(self, validated_data):
        # Automatically set the tenant from the authenticated user
        request = self.context.get('request')
        if request and request.user and request.user.tenant:
            validated_data['tenant'] = request.user.tenant
        else:
            raise serializers.ValidationError("User must be authenticated and have a tenant")
        return super().create(validated_data)
    
    def validate(self, data):
        # Additional validation if needed
        return data

class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    formulation_name = serializers.CharField(source='formulation.medicine.name', read_only=True)
    formulation_details = serializers.CharField(
        source='formulation.strength', read_only=True
    )
    
    class Meta:
        model = PurchaseOrderItem
        fields = ['id', 'purchase_order', 'formulation', 'quantity', 'received_quantity', 'unit_cost', 'total_cost', 'expected_delivery', 'is_received', 'formulation_name', 'formulation_details']
        read_only_fields = ['id', 'formulation_name', 'formulation_details']
    
    def create(self, validated_data):
        # Ensure the purchase order belongs to the user's tenant
        request = self.context.get('request')
        if request and request.user and request.user.tenant:
            purchase_order = validated_data.get('purchase_order')
            if purchase_order and purchase_order.store.tenant != request.user.tenant:
                raise serializers.ValidationError("Purchase order must belong to your tenant")
        
        return super().create(validated_data)

class PurchaseOrderSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source='store.name', read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    total_amount = serializers.SerializerMethodField()
    item_count = serializers.SerializerMethodField()
    items = PurchaseOrderItemSerializer(many=True, read_only=True)
    
    class Meta:
        model = PurchaseOrder
        fields = ['id', 'order_number', 'supplier', 'status', 'created_at', 'store_name', 'supplier_name', 'total_amount', 'item_count', 'items']
        read_only_fields = ['id', 'order_number', 'created_at', 'store_name', 'supplier_name', 'total_amount', 'item_count', 'items']
    
    def get_total_amount(self, obj):
        return str(obj.items.aggregate(total=models.Sum('total_cost'))['total'] or 0)
    
    def get_item_count(self, obj):
        return obj.items.count()
    
    def validate(self, data):
        request = self.context.get('request')
        if not request or not request.user or not request.user.tenant:
            raise serializers.ValidationError("User must be authenticated and have a tenant")
        
        # Check if store context is available
        if not hasattr(request, 'current_store') or not request.current_store:
            raise serializers.ValidationError("Store context is required. Please set X-Store-Code header")
        
        return data
    
    def create(self, validated_data):
        request = self.context.get('request')
        
        # Automatically set the store from the context middleware
        validated_data['store'] = request.current_store
        
        # Validate supplier belongs to user's tenant
        supplier = validated_data.get('supplier')
        if supplier and supplier.tenant != request.user.tenant:
            raise serializers.ValidationError("Supplier must belong to your tenant")
        
        return super().create(validated_data) 