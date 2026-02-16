from rest_framework import serializers
from .models import Sale, SaleItem, Return, ReturnItem, Payment, LedgerEntry, Discount, SaleDiscount
from inventory.models import MedicineFormulation, Unit, FormulationUnitPrice
from decimal import Decimal

class SaleSerializer(serializers.ModelSerializer):
    items_count = serializers.SerializerMethodField()
    store_name = serializers.CharField(source='store.name', read_only=True)
    user_name = serializers.CharField(source='user.name', read_only=True)
    payment_method_name = serializers.CharField(source='payment_method.display_name', read_only=True)
    
    class Meta:
        model = Sale
        fields = '__all__'
    
    def get_items_count(self, obj):
        return obj.items.count()

class SaleItemSerializer(serializers.ModelSerializer):
    formulation_name = serializers.CharField(source='formulation.medicine.name', read_only=True)
    formulation_strength = serializers.CharField(source='formulation.strength', read_only=True)
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    unit_symbol = serializers.CharField(source='unit.symbol', read_only=True)
    
    class Meta:
        model = SaleItem
        fields = '__all__'

class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Discount
        fields = '__all__'

class SaleDiscountSerializer(serializers.ModelSerializer):
    discount_name = serializers.CharField(source='discount.name', read_only=True)
    discount_type = serializers.CharField(source='discount.discount_type', read_only=True)
    
    class Meta:
        model = SaleDiscount
        fields = '__all__'

class ReturnSerializer(serializers.ModelSerializer):
    original_sale_id = serializers.CharField(source='original_sale.id', read_only=True)
    user_name = serializers.CharField(source='user.name', read_only=True)
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Return
        fields = '__all__'
    
    def get_items_count(self, obj):
        return obj.items.count()

class ReturnItemSerializer(serializers.ModelSerializer):
    original_item_formulation = serializers.CharField(source='original_sale_item.formulation.medicine.name', read_only=True)
    original_item_unit = serializers.CharField(source='original_sale_item.unit.name', read_only=True)
    
    class Meta:
        model = ReturnItem
        fields = '__all__'

class PaymentSerializer(serializers.ModelSerializer):
    payment_method_name = serializers.CharField(source='payment_method.display_name', read_only=True)
    received_by_name = serializers.CharField(source='received_by.name', read_only=True)
    payment_type_display = serializers.CharField(source='get_payment_type_display', read_only=True)
    
    class Meta:
        model = Payment
        fields = '__all__'

class LedgerEntrySerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source='store.name', read_only=True)
    
    class Meta:
        model = LedgerEntry
        fields = '__all__'

# Enhanced serializers for POS operations

class POSSaleItemSerializer(serializers.ModelSerializer):
    """Serializer for creating sale items with unit pricing"""
    formulation_id = serializers.UUIDField()
    unit_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)
    
    class Meta:
        model = SaleItem
        fields = ['formulation_id', 'unit_id', 'quantity']
    
    def validate(self, data):
        formulation_id = data.get('formulation_id')
        unit_id = data.get('unit_id')
        quantity = data.get('quantity')
        
        # Check if formulation exists
        try:
            formulation = MedicineFormulation.objects.get(id=formulation_id)
        except MedicineFormulation.DoesNotExist:
            raise serializers.ValidationError("Formulation not found")
        
        # Check if unit exists
        try:
            unit = Unit.objects.get(id=unit_id)
        except Unit.DoesNotExist:
            raise serializers.ValidationError("Unit not found")
        
        # Check if unit price exists for this formulation and unit
        try:
            unit_price = FormulationUnitPrice.objects.get(
                formulation=formulation,
                unit=unit,
                is_active=True
            )
        except FormulationUnitPrice.DoesNotExist:
            raise serializers.ValidationError(f"No price found for {formulation.medicine.name} in {unit.name}")
        
        # Add unit price to validated data
        data['unit_price'] = unit_price.sell_price
        data['total_price'] = unit_price.sell_price * quantity
        data['formulation'] = formulation
        data['unit'] = unit
        data['sold_unit'] = unit.symbol
        
        return data

class POSSaleSerializer(serializers.ModelSerializer):
    """Serializer for creating sales with unit pricing and discounts"""
    items = POSSaleItemSerializer(many=True)
    discount_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    transaction_code = serializers.CharField(max_length=100, required=False, allow_blank=True, 
                                           help_text="External transaction code for mobile payments (Mpesa, Opay, etc.)")
    
    class Meta:
        model = Sale
        fields = ['store', 'payment_method', 'amount_tendered', 'items', 'discount_ids', 'transaction_code']
    
    def validate(self, data):
        items = data.get('items', [])
        if not items:
            raise serializers.ValidationError("At least one item is required")
        
        # Calculate subtotal
        subtotal = sum(item['total_price'] for item in items)
        data['subtotal_amount'] = subtotal
        
        # Apply discounts if provided
        discount_ids = data.get('discount_ids', [])
        discount_amount = Decimal('0.00')
        
        if discount_ids:
            from .models import Discount
            for discount_id in discount_ids:
                try:
                    discount = Discount.objects.get(id=discount_id, is_active=True)
                    # Simple discount calculation - can be enhanced
                    if discount.discount_type == 'percentage':
                        discount_amount += (subtotal * discount.value / 100)
                    elif discount.discount_type == 'fixed':
                        discount_amount += discount.value
                except Discount.DoesNotExist:
                    raise serializers.ValidationError(f"Discount {discount_id} not found")
        
        data['discount_amount'] = min(discount_amount, subtotal)  # Don't discount more than subtotal
        data['total_amount'] = subtotal - data['discount_amount']
        
        return data
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        discount_ids = validated_data.pop('discount_ids', [])
        transaction_code = validated_data.pop('transaction_code', None)
        
        from django.db import transaction
        from inventory.services import InventoryService
        from .services import PaymentService
        
        try:
            with transaction.atomic():
                # Get user from request context
                user = self.context.get('request').user if self.context.get('request') else None
                if not user:
                    raise serializers.ValidationError("User is required")
                
                # Store calculated amounts before removing from validated_data
                total_amount = validated_data.get('total_amount')
                subtotal_amount = validated_data.get('subtotal_amount')
                discount_amount = validated_data.get('discount_amount')
                
                # Remove calculated fields from validated_data to avoid duplicates
                validated_data.pop('user', None)
                validated_data.pop('total_amount', None)
                validated_data.pop('subtotal_amount', None)
                validated_data.pop('discount_amount', None)
                
                # Create sale with user and calculated amounts
                sale = Sale.objects.create(
                    **validated_data, 
                    user=user,
                    total_amount=total_amount,
                    subtotal_amount=subtotal_amount,
                    discount_amount=discount_amount,
                    change=0
                )
                
                # Create sale items and update inventory
                for item_data in items_data:
                    SaleItem.objects.create(sale=sale, **item_data)
                    
                    # Convert quantity to base units and deduct from inventory
                    base_quantity = InventoryService.convert_to_base_units(
                        item_data['formulation'].id,
                        item_data['quantity'],
                        item_data['unit'].id
                    )
                    
                    # Deduct stock from the store
                    try:
                        InventoryService.deduct_stock(
                            store_id=sale.store.id,
                            formulation_id=item_data['formulation'].id,
                            quantity=base_quantity,
                            reference_id=str(sale.id),
                            reason="Sale"
                        )
                    except ValueError as e:
                        # If insufficient stock, rollback the entire transaction
                        raise serializers.ValidationError(f"Insufficient stock: {str(e)}")
                    except Exception as e:
                        # For other inventory errors, rollback the entire transaction
                        raise serializers.ValidationError(f"Inventory error: {str(e)}")
                
                # Apply discounts
                from .models import Discount, SaleDiscount
                for discount_id in discount_ids:
                    try:
                        discount = Discount.objects.get(id=discount_id, is_active=True)
                        discount_amount = Decimal('0.00')
                        
                        if discount.discount_type == 'percentage':
                            discount_amount = (sale.subtotal_amount * discount.value / 100)
                        elif discount.discount_type == 'fixed':
                            discount_amount = discount.value
                        
                        SaleDiscount.objects.create(
                            sale=sale,
                            discount=discount,
                            amount=discount_amount
                        )
                    except Discount.DoesNotExist:
                        pass
                
                # Create payment record with transaction code
                PaymentService.create_sale_payment(
                    sale=sale,
                    payment_method=sale.payment_method,
                    amount=sale.total_amount,
                    user=user,
                    transaction_code=transaction_code,
                    notes=f"Sale payment - {sale.id}"
                )
                
                return sale
                
        except serializers.ValidationError:
            # Re-raise validation errors
            raise
        except Exception as e:
            # For any other unexpected errors, rollback and raise a generic error
            raise serializers.ValidationError(f"Error creating sale: {str(e)}")