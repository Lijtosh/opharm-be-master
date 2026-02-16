from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SaleViewSet, SaleItemViewSet, ReturnViewSet, ReturnItemViewSet,
    PaymentViewSet, LedgerEntryViewSet, DiscountViewSet, SaleDiscountViewSet,
    PaymentMethodViewSet
)

router = DefaultRouter()
router.register(r'sales', SaleViewSet, basename='sales')
router.register(r'sale-items', SaleItemViewSet, basename='sale-items')
router.register(r'returns', ReturnViewSet, basename='returns')
router.register(r'return-items', ReturnItemViewSet, basename='return-items')
router.register(r'payments', PaymentViewSet, basename='payments')
router.register(r'payment-methods', PaymentMethodViewSet, basename='payment-methods')
router.register(r'ledger', LedgerEntryViewSet, basename='ledger')
router.register(r'discounts', DiscountViewSet, basename='discounts')
router.register(r'sale-discounts', SaleDiscountViewSet, basename='sale-discounts')

urlpatterns = [
    path('', include(router.urls)),
]