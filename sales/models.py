import uuid
from django.db import models
from core.models import Store, PaymentMethod
from users.models import User
from inventory.models import MedicineFormulation, Unit
from decimal import Decimal

class Sale(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, to_field='code')
    amount_tendered = models.DecimalField(max_digits=10, decimal_places=2)
    change = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Sale {self.id} - ${self.total_amount} ({self.store.name})"

class SaleItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE)
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    # New fields for enhanced unit tracking
    sold_unit = models.CharField(max_length=50, blank=True)  # e.g., "tablet", "pack"
    base_quantity = models.IntegerField(null=True, blank=True)  # Quantity in base units for inventory
    
    def __str__(self):
        return f"{self.formulation} - {self.quantity} {self.unit} - ${self.total_price}"

class Discount(models.Model):
    """Discount system for sales"""
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
        ('buy_x_get_y', 'Buy X Get Y'),
        ('bulk', 'Bulk Discount'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    value = models.DecimalField(max_digits=10, decimal_places=2)  # Percentage or fixed amount
    minimum_quantity = models.IntegerField(default=1)
    maximum_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.get_discount_type_display()})"

class SaleDiscount(models.Model):
    """Discounts applied to sales"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='discounts')
    discount = models.ForeignKey(Discount, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # Actual discount amount applied
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.discount.name} - ${self.amount}"

class Return(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    original_sale = models.ForeignKey(Sale, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    total_refund = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Return {self.id} - ${self.total_refund} (Sale: {self.original_sale.id})"

class ReturnItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    return_record = models.ForeignKey(Return, on_delete=models.CASCADE, related_name='items')
    original_sale_item = models.ForeignKey(SaleItem, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    
    def __str__(self):
        return f"Return Item {self.id} - {self.quantity} of {self.original_sale_item.formulation}"

# New: Payment model to track payments for sales and returns
class Payment(models.Model):
    PAYMENT_TYPE_CHOICES = [
        ('sale', 'Sale'),
        ('return', 'Return'),
        ('adjustment', 'Adjustment'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, null=True, blank=True, related_name='payments')
    return_record = models.ForeignKey(Return, on_delete=models.CASCADE, null=True, blank=True, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, to_field='code')
    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    transaction_code = models.CharField(max_length=100, blank=True, null=True, help_text="Transaction code for mobile payments (Mpesa, Opay, etc.)")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_payment_type_display()} - {self.amount} ({self.payment_method})"

# New: Ledger model for per-store financial tracking
class LedgerEntry(models.Model):
    ENTRY_TYPE_CHOICES = [
        ('credit', 'Credit'),
        ('debit', 'Debit'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    date = models.DateTimeField(auto_now_add=True)
    entry_type = models.CharField(max_length=10, choices=ENTRY_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    description = models.CharField(max_length=255, blank=True)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"{self.date.date()} {self.get_entry_type_display()} {self.amount} ({self.store.name})"