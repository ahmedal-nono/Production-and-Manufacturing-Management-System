# workflow/urls.py
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BOMViewSet,
    DowntimeEventViewSet,
    InspectionCheckpointViewSet,
    ProductViewSet,
    ProductionLineViewSet,
    ProductionLogViewSet,
    ProductionOrderStageViewSet,
    ProductionOrderViewSet,
    ReschedulingViewSet,
    ShiftViewSet,
    StageViewSet,
    WorkflowViewSet,
)

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')
router.register(r'workflows', WorkflowViewSet, basename='workflow')
router.register(r'boms', BOMViewSet, basename='bom')
router.register(r'stages', StageViewSet, basename='stage')
router.register(
    r'inspection-checkpoints', InspectionCheckpointViewSet,
    basename='inspection-checkpoint')
router.register(r'production-lines', ProductionLineViewSet)
router.register(r'shifts', ShiftViewSet, basename='shift')
router.register(r'production-orders', ProductionOrderViewSet)
router.register(
    r'production-order-stages', ProductionOrderStageViewSet,
    basename='production-order-stage')
router.register(
    r'production-logs', ProductionLogViewSet, basename='production-log')
router.register(
    r'downtime-events', DowntimeEventViewSet, basename='downtime-event')
router.register(r'rescheduling', ReschedulingViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
