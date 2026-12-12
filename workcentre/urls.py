from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MachineEventIngestAPI, MachineEventViewSet, MachineMeAPI, MachineViewSet,
    MaintenanceViewSet, WorkCenterViewSet, WorkstationViewSet)

router = DefaultRouter()
router.register(r'workcenters', WorkCenterViewSet)
router.register(r'workstations', WorkstationViewSet)
router.register(r'maintenances', MaintenanceViewSet)
router.register(r'machines', MachineViewSet, basename='machine')
router.register(r'machine-events', MachineEventViewSet, basename='machine-event')

urlpatterns = [
    path('machine-events/ingest/', MachineEventIngestAPI.as_view(),
         name='machine-event-ingest'),
    path('machine/me/', MachineMeAPI.as_view(), name='machine-me'),
    path('', include(router.urls)),
]