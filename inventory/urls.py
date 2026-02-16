from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MedicineViewSet, MedicineFormulationViewSet, InventoryBatchViewSet,
    UnitViewSet, UnitConversionViewSet, InventoryTransactionViewSet,
    InitialInventoryViewSet, ProductViewSet, FormulationUnitPriceViewSet,
    CategoryViewSet
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='categories')
router.register(r'medicines', MedicineViewSet,basename='medicines')
router.register(r'formulations', MedicineFormulationViewSet,basename='formulations')
router.register(r'unit-prices', FormulationUnitPriceViewSet,basename='unit-prices')
router.register(r'batches', InventoryBatchViewSet,basename='batches')
router.register(r'units', UnitViewSet,basename='units')
router.register(r'conversions', UnitConversionViewSet,basename='convertions')
router.register(r'transactions', InventoryTransactionViewSet,basename='transactions')

# Initial inventory setup routes
initial_inventory_router = DefaultRouter()
initial_inventory_router.register(r'initial', InitialInventoryViewSet, basename='initial-inventory')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(initial_inventory_router.urls)),
    path('products/', ProductViewSet.as_view({'get': 'list'}), name='products'),
]