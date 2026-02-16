import uuid
from django.db import models
from django.utils import timezone
from core.models import Tenant, Store
from inventory.models import MedicineFormulation

class Supplier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=255)
    contact = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        # Tenant will be set by the serializer in API context
        super().save(*args, **kwargs)

class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('Draft', 'Draft'),
        ('Ordered', 'Ordered'),
        ('Received', 'Received'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    order_number = models.CharField(max_length=50, unique=True, null=True, blank=True)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Draft')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            # Generate order number: PO-YYYYMMDD-XXXX
            today = timezone.now().date()
            date_prefix = today.strftime('%Y%m%d')
            
            # Get the count of orders created today for this store
            today_orders = PurchaseOrder.objects.filter(
                store=self.store,
                created_at__date=today
            ).count()
            
            # Format: PO-20241201-0001, PO-20241201-0002, etc.
            self.order_number = f"PO-{date_prefix}-{(today_orders + 1):04d}"
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.order_number} - {self.supplier.name}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Purchase Order"
        verbose_name_plural = "Purchase Orders"

class PurchaseOrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='items')
    formulation = models.ForeignKey(MedicineFormulation, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    received_quantity = models.IntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    expected_delivery = models.DateField()
    is_received = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.formulation} - {self.quantity} units - ${self.total_cost}"
    
    def save(self, *args, **kwargs):
        # Update is_received status based on received_quantity
        self.is_received = self.received_quantity >= self.quantity
        super().save(*args, **kwargs)