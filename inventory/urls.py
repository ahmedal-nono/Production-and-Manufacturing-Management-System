from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    InventorySummaryAPI,
    MaterialViewSet,
    OrderMaterialViewSet,
    StockBalanceViewSet,
    StockMovementViewSet,
    WarehouseViewSet,
)

router = DefaultRouter()
router.register(r'warehouses', WarehouseViewSet, basename='warehouse')
router.register(r'materials', MaterialViewSet, basename='material')
router.register(
    r'stock-balances', StockBalanceViewSet, basename='stock-balance')
router.register(
    r'stock-movements', StockMovementViewSet, basename='stock-movement')
router.register(
    r'requirements', OrderMaterialViewSet, basename='order-material')

urlpatterns = [
    path('summary/', InventorySummaryAPI.as_view(), name='inventory-summary'),
    path('', include(router.urls)),
]
