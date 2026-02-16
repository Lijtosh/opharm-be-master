from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SupplierViewSet, PurchaseOrderViewSet, PurchaseOrderItemViewSet

router = DefaultRouter()
router.register(r'suppliers', SupplierViewSet,basename='suppliers')
router.register(r'purchase-orders', PurchaseOrderViewSet,basename='orders')
router.register(r'purchase-order-items', PurchaseOrderItemViewSet,basename='order-items')

urlpatterns = [
    path('', include(router.urls)),
] 