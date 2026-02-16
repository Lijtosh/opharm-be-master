from rest_framework import viewsets, filters 
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from .models import Customer, CustomerPayment
from .serializers import CustomerSerializer, CustomerPaymentSerializer
from core.permissions import IsAdminOrStoreUser, StoreAccessMixin

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAdminOrStoreUser]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'phone', 'email']
    
    def get_queryset(self):
        """Filter customers by user's tenant"""
        user = self.request.user
        queryset = super().get_queryset()
        
        # Filter by tenant - both admin and regular users see all customers in their tenant
        # Also include customers without tenant for backward compatibility
        if hasattr(user, 'tenant') and user.tenant:
            queryset = queryset.filter(models.Q(tenant=user.tenant) | models.Q(tenant__isnull=True))
        
        return queryset
    
    def perform_create(self, serializer):
        """Automatically assign tenant when creating customer"""
        user = self.request.user
        if hasattr(user, 'tenant') and user.tenant:
            serializer.save(tenant=user.tenant)
        else:
            serializer.save()


class CustomerPaymentViewSet(StoreAccessMixin, viewsets.ModelViewSet):
    queryset = CustomerPayment.objects.all()
    serializer_class = CustomerPaymentSerializer
    permission_classes = [IsAdminOrStoreUser]
    filter_backends = [filters.SearchFilter]
    search_fields = ['customer__name', 'reference']
    
    def get_queryset(self):
        """Filter payments by user's accessible stores"""
        queryset = super().get_queryset()
        return self.filter_by_store_access(queryset)
    
    def perform_create(self, serializer):
        serializer.save(received_by=self.request.user)
