from django.contrib import admin
from .models import (
    Medicine, MedicineFormulation, InventoryBatch, Unit, 
    UnitConversion, InventoryTransaction, FormulationUnitPrice, Category
)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'tenant', 'is_active', 'created_at']
    list_filter = ['is_active', 'tenant', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['name']

@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ['name', 'tenant', 'description']
    list_filter = ['tenant', 'categories']
    search_fields = ['name', 'description']
    readonly_fields = ['id']
    filter_horizontal = ['categories']

@admin.register(MedicineFormulation)
class MedicineFormulationAdmin(admin.ModelAdmin):
    list_display = ['medicine', 'strength', 'form', 'manufacturer', 'price_per_pack', 'is_active']
    list_filter = ['is_active', 'is_tax_inclusive', 'is_prescription_required', 'medicine__tenant']
    search_fields = ['medicine__name', 'strength', 'form', 'manufacturer']
    readonly_fields = ['id']

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ['name', 'symbol', 'tenant']
    list_filter = ['tenant']
    search_fields = ['name', 'symbol']
    readonly_fields = ['id']

@admin.register(UnitConversion)
class UnitConversionAdmin(admin.ModelAdmin):
    list_display = ['formulation', 'from_unit', 'to_unit', 'factor']
    list_filter = ['from_unit', 'to_unit']
    search_fields = ['formulation__medicine__name']
    readonly_fields = ['id']

@admin.register(FormulationUnitPrice)
class FormulationUnitPriceAdmin(admin.ModelAdmin):
    list_display = ['formulation', 'unit', 'sell_price', 'is_active']
    list_filter = ['is_active', 'unit', 'formulation__medicine__tenant']
    search_fields = ['formulation__medicine__name', 'unit__name']
    readonly_fields = ['id', 'created_at', 'updated_at']

@admin.register(InventoryBatch)
class InventoryBatchAdmin(admin.ModelAdmin):
    list_display = ['batch_number', 'formulation', 'store', 'quantity', 'expiry_date']
    list_filter = ['store', 'expiry_date', 'formulation__medicine__tenant']
    search_fields = ['batch_number', 'formulation__medicine__name']
    readonly_fields = ['id', 'created_at']

@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ['batch', 'store', 'type', 'quantity_delta', 'created_at']
    list_filter = ['type', 'store', 'created_at']
    search_fields = ['batch__formulation__medicine__name', 'batch__batch_number']
    readonly_fields = ['id', 'created_at']
