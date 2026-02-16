import uuid
from django.db import models
from core.models import Store, AlertType
from inventory.models import InventoryBatch

class Alert(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    type = models.ForeignKey(AlertType, on_delete=models.CASCADE, to_field='code')
    batch = models.ForeignKey(InventoryBatch, on_delete=models.CASCADE)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.type} - {self.batch.formulation.medicine.name} ({'Resolved' if self.resolved else 'Active'})"