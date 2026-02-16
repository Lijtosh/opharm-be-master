from rest_framework import serializers
from .models import Alert

class AlertSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source='store.name', read_only=True)
    type_description = serializers.CharField(source='type.description', read_only=True)
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    formulation_name = serializers.CharField(source='batch.formulation.medicine.name', read_only=True)
    severity = serializers.SerializerMethodField()
    message = serializers.SerializerMethodField()
    
    class Meta:
        model = Alert
        fields = '__all__'
    
    def get_severity(self, obj):
        """Determine alert severity based on type"""
        severity_mapping = {
            'LOW_STOCK': 'warning',
            'EXPIRY_WARNING': 'warning',
            'OUT_OF_STOCK': 'critical',
            'PRICE_CHANGE': 'info'
        }
        return severity_mapping.get(obj.type.code, 'info')
    
    def get_message(self, obj):
        """Generate human-readable message based on alert type"""
        messages = {
            'LOW_STOCK': f'Stock level for {obj.batch.formulation.medicine.name} is below minimum threshold',
            'EXPIRY_WARNING': f'{obj.batch.formulation.medicine.name} batch {obj.batch.batch_number} expires soon',
            'OUT_OF_STOCK': f'{obj.batch.formulation.medicine.name} is out of stock',
            'PRICE_CHANGE': f'Price change detected for {obj.batch.formulation.medicine.name}'
        }
        return messages.get(obj.type.code, 'System alert') 