from rest_framework import serializers
from .models import Medicine, MedicineFormulation, InventoryBatch, Unit, UnitConversion, InventoryTransaction, FormulationUnitPrice, Category
from decimal import Decimal
from django.utils import timezone
from .services import InventoryService

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'color', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

class MedicineSerializer(serializers.ModelSerializer):
    categories = CategorySerializer(many=True, read_only=True)
    category_ids = serializers.PrimaryKeyRelatedField(
        many=True, 
        queryset=Category.objects.all(), 
        source='categories', 
        required=False,
        write_only=True
    )
    
    class Meta:
        model = Medicine
        fields = ['id', 'name', 'description', 'categories', 'category_ids']
        read_only_fields = ['id']

class MedicineFormulationSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source='medicine.name', read_only=True)
    
    class Meta:
        model = MedicineFormulation
        fields = [
            'id', 'medicine', 'medicine_name', 'strength', 'form', 'manufacturer',
            'price_per_pack', 'pack_size', 'base_unit', 'is_active', 'is_tax_inclusive',
            'tax_rate', 'is_prescription_required'
        ]
        read_only_fields = ['id']
    
    def validate_base_unit(self, value):
        """Validate that base_unit is provided and belongs to the same tenant"""
        if not value:
            raise serializers.ValidationError("Base unit is required for uniform inventory tracking.")
        
        # Check if the unit belongs to the same tenant as the user
        request = self.context.get('request')
        if request and hasattr(request, 'user') and hasattr(request.user, 'tenant'):
            if value.tenant != request.user.tenant:
                raise serializers.ValidationError("Base unit must belong to the same tenant.")
        
        return value
    
    def validate(self, data):
        """Additional validation for formulation creation"""
        # Ensure base_unit is always provided
        if not data.get('base_unit'):
            raise serializers.ValidationError({
                'base_unit': 'Base unit is required for uniform inventory tracking.'
            })
        
        return data

class FormulationUnitPriceSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source='unit.name', read_only=True)
    unit_symbol = serializers.CharField(source='unit.symbol', read_only=True)
    
    class Meta:
        model = FormulationUnitPrice
        fields = ['id', 'formulation', 'unit', 'unit_name', 'unit_symbol', 'sell_price', 'is_active', 'created_at', 'updated_at']

class POSFormulationSerializer(serializers.ModelSerializer):
    """Enhanced serializer for POS with stock information and unit prices"""
    medicine_name = serializers.CharField(source='medicine.name', read_only=True)
    medicine_description = serializers.CharField(source='medicine.description', read_only=True)
    medicine_categories = serializers.SerializerMethodField()
    total_stock = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()
    expiring_soon = serializers.SerializerMethodField()
    low_stock = serializers.SerializerMethodField()
    stock_batches = serializers.SerializerMethodField()
    unit_prices = serializers.SerializerMethodField()
    available_units = serializers.SerializerMethodField()
    unit_details = serializers.SerializerMethodField()  # New field for detailed unit info
    stock_per_unit = serializers.SerializerMethodField()  # Stock levels per unit
    base_unit_name = serializers.CharField(source='base_unit.name', read_only=True)
    base_unit_symbol = serializers.CharField(source='base_unit.symbol', read_only=True)
    
    class Meta:
        model = MedicineFormulation
        fields = [
            'id', 'medicine', 'medicine_name', 'medicine_description', 'medicine_categories',
            'strength', 'form', 'manufacturer', 'price_per_pack', 
            'pack_size', 'is_tax_inclusive', 'tax_rate', 
            'is_prescription_required', 'total_stock', 'available_stock',
            'expiring_soon', 'low_stock', 'stock_batches', 'unit_prices',
            'available_units', 'unit_details', 'stock_per_unit', 'base_unit', 'base_unit_name', 'base_unit_symbol'
        ]
    
    def get_total_stock(self, obj):
        """Get total stock across all stores for this formulation"""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return 0
        
        # Get user's accessible stores
        user_stores = request.user.stores.all()
        if not user_stores:
            return 0
        
        total = 0
        for store in user_stores:
            stock_summary = InventoryService.get_store_stock_summary(store.id, obj.id)
            if str(obj.id) in stock_summary:
                total += stock_summary[str(obj.id)]['total_quantity']
        return total
    
    def get_available_stock(self, obj):
        """Get available stock (excluding expiring within 7 days)"""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return 0
        
        # Check if we have a current store context
        current_store = getattr(request, 'current_store', None)
        
        if current_store:
            # Use only the current store
            cutoff_date = timezone.now().date() + timezone.timedelta(days=7)
            batches = InventoryBatch.objects.filter(
                store=current_store,
                formulation=obj,
                quantity__gt=0,
                expiry_date__gt=cutoff_date
            )
            return sum(batch.quantity for batch in batches)
        else:
            # Fallback to all user stores (for backward compatibility)
            user_stores = request.user.stores.all()
            if not user_stores:
                return 0
            
            available = 0
            cutoff_date = timezone.now().date() + timezone.timedelta(days=7)
            
            for store in user_stores:
                batches = InventoryBatch.objects.filter(
                    store=store,
                    formulation=obj,
                    quantity__gt=0,
                    expiry_date__gt=cutoff_date
                )
                available += sum(batch.quantity for batch in batches)
            
            return available
    
    def get_expiring_soon(self, obj):
        """Get stock expiring within 30 days"""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return 0
        
        user_stores = request.user.stores.all()
        if not user_stores:
            return 0
        
        expiring = 0
        cutoff_date = timezone.now().date() + timezone.timedelta(days=30)
        
        for store in user_stores:
            batches = InventoryBatch.objects.filter(
                store=store,
                formulation=obj,
                quantity__gt=0,
                expiry_date__lte=cutoff_date
            )
            expiring += sum(batch.quantity for batch in batches)
        
        return expiring
    
    def get_low_stock(self, obj):
        """Check if stock is low (less than 10 units)"""
        total_stock = self.get_total_stock(obj)
        return total_stock < 10
    
    def get_stock_batches(self, obj):
        """Get detailed batch information for this formulation"""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return []
        
        user_stores = request.user.stores.all()
        if not user_stores:
            return []
        
        batches_info = []
        for store in user_stores:
            store_batches = InventoryBatch.objects.filter(
                store=store,
                formulation=obj,
                quantity__gt=0
            ).select_related('store')
            
            for batch in store_batches:
                days_to_expiry = (batch.expiry_date - timezone.now().date()).days
                batches_info.append({
                    'batch_id': str(batch.id),
                    'batch_number': batch.batch_number,
                    'store_name': batch.store.name,
                    'quantity': batch.quantity,
                    'expiry_date': batch.expiry_date,
                    'days_to_expiry': days_to_expiry,
                    'is_expiring_soon': days_to_expiry <= 30
                })
        
        return batches_info
    
    def get_unit_prices(self, obj):
        """Get unit-specific prices for this formulation"""
        unit_prices = {}
        for unit_price in obj.unit_prices.filter(is_active=True):
            unit_prices[unit_price.unit.symbol] = str(unit_price.sell_price)
        return unit_prices
    
    def get_available_units(self, obj):
        """Get list of available units for this formulation"""
        return [unit_price.unit.symbol for unit_price in obj.unit_prices.filter(is_active=True)]
    
    def get_medicine_categories(self, obj):
        """Get categories for the medicine"""
        categories = []
        for category in obj.medicine.categories.filter(is_active=True):
            categories.append({
                'id': str(category.id),
                'name': category.name,
                'color': category.color
            })
        return categories
    
    def get_unit_details(self, obj):
        """Get detailed unit information including IDs for POS integration"""
        unit_details = []
        stock_per_unit = self.get_stock_per_unit(obj)
        
        for unit_price in obj.unit_prices.filter(is_active=True):
            unit_symbol = unit_price.unit.symbol
            stock_info = stock_per_unit.get(unit_symbol, {})
            
            unit_details.append({
                'unit_id': str(unit_price.unit.id),
                'unit_name': unit_price.unit.name,
                'unit_symbol': unit_price.unit.symbol,
                'sell_price': str(unit_price.sell_price),
                'is_active': unit_price.is_active,
                'available_stock': stock_info.get('quantity', 0),
                'is_low_stock': stock_info.get('is_low_stock', False),
                'is_out_of_stock': stock_info.get('is_out_of_stock', True)
            })
        return unit_details

    def get_stock_per_unit(self, obj):
        """Get stock levels calculated for each available unit"""
        request = self.context.get('request')
        if not request or not hasattr(request, 'user'):
            return {}
        
        # Get available stock in base units
        available_stock_base = self.get_available_stock(obj)
        
        stock_per_unit = {}
        
        for unit_price in obj.unit_prices.filter(is_active=True):
            unit_symbol = unit_price.unit.symbol
            
            # Smart conversion logic that leverages actual UnitConversion records
            stock_in_unit = self._calculate_stock_for_unit(obj, unit_price.unit, available_stock_base)
            
            stock_per_unit[unit_symbol] = {
                'quantity': stock_in_unit,
                'unit_name': unit_price.unit.name,
                'unit_symbol': unit_symbol,
                'sell_price': str(unit_price.sell_price),
                'is_low_stock': stock_in_unit < 10,
                'is_out_of_stock': stock_in_unit <= 0
            }
        
        return stock_per_unit
    
    def _calculate_stock_for_unit(self, formulation, target_unit, available_stock_base):
        """Smart calculation of stock for a specific unit based on conversion factors"""
        
        # If it's the base unit, return the base stock
        if target_unit == formulation.base_unit:
            return available_stock_base
        
        # Try to find direct conversion from base unit to target unit
        try:
            conversion = UnitConversion.objects.get(
                formulation=formulation,
                from_unit=formulation.base_unit,
                to_unit=target_unit
            )
            # Convert using the conversion factor
            # If factor > 1, it means 1 target unit = factor base units
            # Example: factor = 24 means 1 pack = 24 tablets
            # So we divide base stock by factor to get how many target units we can make
            return int(available_stock_base / conversion.factor)
        except UnitConversion.DoesNotExist:
            pass
        
        # Try to find reverse conversion from target unit to base unit
        try:
            conversion = UnitConversion.objects.get(
                formulation=formulation,
                from_unit=target_unit,
                to_unit=formulation.base_unit
            )
            # Convert using the reverse conversion factor
            # If factor > 1, it means 1 target unit = factor base units
            # Example: factor = 24 means 1 pack = 24 tablets
            # So we divide base stock by factor to get how many target units we can make
            return int(available_stock_base / conversion.factor)
        except UnitConversion.DoesNotExist:
            pass
        
        # If no conversion exists, use pack_size as fallback for common cases
        if hasattr(formulation, 'pack_size') and formulation.pack_size > 0:
            # This is a heuristic for common cases where pack_size represents
            # how many base units make up one pack/bottle/box
            if target_unit.symbol.upper() in ['PACK', 'BOTTLE', 'BOX']:
                return int(available_stock_base / formulation.pack_size)
            else:
                # For other units without conversion, assume 1:1 ratio
                return available_stock_base
        else:
            # No conversion or pack_size, assume 1:1 ratio
            return available_stock_base
            
            stock_per_unit[unit_symbol] = {
                'quantity': stock_in_unit,
                'unit_name': unit_price.unit.name,
                'unit_symbol': unit_symbol,
                'sell_price': str(unit_price.sell_price),
                'is_low_stock': stock_in_unit < 10,
                'is_out_of_stock': stock_in_unit <= 0
            }
        
        return stock_per_unit

class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ['id', 'name', 'symbol']
        read_only_fields = ['id']

class UnitConversionSerializer(serializers.ModelSerializer):
    from_unit_name = serializers.CharField(source='from_unit.name', read_only=True)
    to_unit_name = serializers.CharField(source='to_unit.name', read_only=True)
    
    class Meta:
        model = UnitConversion
        fields = ['id', 'formulation', 'from_unit', 'to_unit', 'factor', 'from_unit_name', 'to_unit_name']
        read_only_fields = ['id']

class InventoryBatchSerializer(serializers.ModelSerializer):
    formulation_name = serializers.CharField(source='formulation.medicine.name', read_only=True)
    formulation_details = serializers.CharField(
        source='formulation.strength', read_only=True
    )
    store_name = serializers.CharField(source='store.name', read_only=True)
    days_to_expiry = serializers.SerializerMethodField()
    
    class Meta:
        model = InventoryBatch
        fields = '__all__'
    
    def get_days_to_expiry(self, obj):
        from django.utils import timezone
        return (obj.expiry_date - timezone.now().date()).days

class InventoryTransactionSerializer(serializers.ModelSerializer):
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    formulation_name = serializers.CharField(source='batch.formulation.medicine.name', read_only=True)
    store_name = serializers.CharField(source='store.name', read_only=True)
    transaction_type = serializers.CharField(source='type.description', read_only=True)
    
    class Meta:
        model = InventoryTransaction
        fields = '__all__'

class StockTransferSerializer(serializers.Serializer):
    from_store_id = serializers.UUIDField()
    to_store_id = serializers.UUIDField()
    formulation_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255, required=False)
    
    def validate(self, data):
        if data['from_store_id'] == data['to_store_id']:
            raise serializers.ValidationError("Source and destination stores must be different")
        return data

class StockAdjustmentSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()
    new_quantity = serializers.IntegerField(min_value=0)
    reason = serializers.CharField(max_length=255)

# Initial Inventory Setup Serializers

class InitialMedicineSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        allow_empty=True
    )
    formulations = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )

class InitialFormulationSerializer(serializers.Serializer):
    strength = serializers.CharField(max_length=100)
    form = serializers.CharField(max_length=100)
    manufacturer = serializers.CharField(max_length=255)
    price_per_pack = serializers.DecimalField(max_digits=10, decimal_places=2)
    pack_size = serializers.IntegerField(min_value=1)
    is_tax_inclusive = serializers.BooleanField(default=True)
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.00'))
    is_prescription_required = serializers.BooleanField(default=False)
    base_unit = serializers.UUIDField(required=True)
    unit_prices = serializers.ListField(
        child=serializers.DictField(),
        required=False
    )
    initial_stock = serializers.ListField(
        child=serializers.DictField(),
        required=False
    )

class InitialStockSerializer(serializers.Serializer):
    store_id = serializers.UUIDField()
    batch_number = serializers.CharField(max_length=100)
    expiry_date = serializers.DateField()
    quantity = serializers.IntegerField(min_value=1)
    unit_cost = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    supplier_name = serializers.CharField(max_length=255, required=False)

class BulkInventoryImportSerializer(serializers.Serializer):
    medicines = serializers.ListField(
        child=InitialMedicineSerializer(),
        min_length=1
    )
    units = serializers.ListField(
        child=serializers.DictField(),
        required=False
    )
    skip_existing = serializers.BooleanField(default=False)
    
    def validate_medicines(self, value):
        """Validate that medicines have unique names"""
        names = [med['name'] for med in value]
        if len(names) != len(set(names)):
            raise serializers.ValidationError("Medicine names must be unique")
        return value

class InitialInventorySetupSerializer(serializers.Serializer):
    setup_type = serializers.ChoiceField(choices=[
        ('manual', 'Manual Entry'),
        ('bulk_import', 'Bulk Import'),
        ('template_download', 'Download Template')
    ])
    data = serializers.DictField(required=False)
    
    def validate(self, data):
        setup_type = data.get('setup_type')
        if setup_type in ['manual', 'bulk_import'] and not data.get('data'):
            raise serializers.ValidationError("Data is required for manual entry or bulk import")
        return data

class InventoryTemplateResponseSerializer(serializers.Serializer):
    template_url = serializers.URLField()
    sample_data = serializers.DictField()
    instructions = serializers.CharField()

class InitialInventorySummarySerializer(serializers.Serializer):
    total_medicines = serializers.IntegerField()
    total_formulations = serializers.IntegerField()
    total_stock_items = serializers.IntegerField()
    total_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    stores_updated = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()
    created_by = serializers.CharField()

class InventoryValidationSerializer(serializers.Serializer):
    medicine_name = serializers.CharField()
    formulation_strength = serializers.CharField()
    formulation_form = serializers.CharField()
    batch_number = serializers.CharField()
    store_name = serializers.CharField()
    quantity = serializers.IntegerField()
    expiry_date = serializers.DateField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    validation_errors = serializers.ListField(child=serializers.CharField(), required=False)
    is_valid = serializers.BooleanField()