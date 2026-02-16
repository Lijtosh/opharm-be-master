import uuid
from django.db import models
from decimal import Decimal
from core.models import Tenant, Store, InventoryTransactionType
from users.models import User

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default="#3B82F6", help_text="Hex color code for UI display")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        unique_together = ['tenant', 'name']
        ordering = ['name']
    
    def __str__(self):
        return self.name

class Medicine(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    categories = models.ManyToManyField(Category, blank=True, related_name='medicines')
    
    def __str__(self):
        return self.name

class MedicineFormulation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    strength = models.CharField(max_length=100)
    form = models.CharField(max_length=100)
    manufacturer = models.CharField(max_length=255)
    price_per_pack = models.DecimalField(max_digits=10, decimal_places=2)
    pack_size = models.IntegerField()
    base_unit = models.ForeignKey('Unit', on_delete=models.CASCADE, related_name='base_formulations')
    is_active = models.BooleanField(default=True)
    is_tax_inclusive = models.BooleanField(default=True)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.00'))
    is_prescription_required = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.medicine.name} {self.strength} {self.form}"

class Unit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    symbol = models.CharField(max_length=10)
    
    def __str__(self):
        return f"{self.name} ({self.symbol})"

class UnitConversion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE)
    from_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='conversions_from')
    to_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='conversions_to')
    factor = models.DecimalField(max_digits=10, decimal_places=4)
    
    def __str__(self):
        return f"{self.from_unit} to {self.to_unit} (factor: {self.factor})"

class FormulationUnitPrice(models.Model):
    """Unit-specific pricing for formulations"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE, related_name='unit_prices')
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    sell_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['formulation', 'unit']
        verbose_name = "Formulation Unit Price"
        verbose_name_plural = "Formulation Unit Prices"
    
    def __str__(self):
        return f"{self.formulation.medicine.name} {self.formulation.strength} - {self.unit.name}: ${self.sell_price}"

class InventoryBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE)
    purchase_order_item = models.ForeignKey('suppliers.PurchaseOrderItem', on_delete=models.CASCADE, null=True)
    batch_number = models.CharField(max_length=100)
    expiry_date = models.DateField()
    quantity = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']  # Latest batches first
        verbose_name = "Inventory Batch"
        verbose_name_plural = "Inventory Batches"

    def __str__(self):
        return f"{self.batch_number} - {self.formulation.medicine.name} ({self.quantity})"

class InventoryTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    batch = models.ForeignKey(InventoryBatch, on_delete=models.CASCADE)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    type = models.ForeignKey(InventoryTransactionType, on_delete=models.CASCADE, to_field='code')
    quantity_delta = models.IntegerField()
    reference_id = models.CharField(max_length=100, blank=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']  # Latest transactions first
        verbose_name = "Inventory Transaction"
        verbose_name_plural = "Inventory Transactions"

    def __str__(self):
        return f"{self.type.description} - {self.batch.formulation.medicine.name} ({self.quantity_delta})"

class PriceChangeLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    old_price = models.DecimalField(max_digits=10, decimal_places=2)
    new_price = models.DecimalField(max_digits=10, decimal_places=2)
    changed_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.formulation} - ${self.old_price} to ${self.new_price}"