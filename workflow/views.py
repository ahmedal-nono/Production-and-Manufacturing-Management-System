from django.db.models import Count
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from administration.permissions import RoleWritePermission
from .models import (
    BOM,
    DowntimeEvent,
    InspectionCheckpoint,
    Product,
    ProductionLine,
    ProductionLog,
    ProductionOrder,
    ProductionOrderStage,
    Rescheduling,
    Shift,
    Stage,
    Workflow,
)
from .serializers import (
    BOMSerializer,
    DowntimeEventSerializer,
    InspectionCheckpointSerializer,
    ProductSerializer,
    ProductionLineSerializer,
    ProductionLogSerializer,
    ProductionOrderSerializer,
    ProductionOrderStageSerializer,
    ReschedulingSerializer,
    ShiftSerializer,
    StageSerializer,
    WorkflowSerializer,
)

PRODUCTION_ROLES = ('admin', 'production_manager', 'production_planner')
EXECUTION_ROLES = (
    'admin', 'production_manager', 'production_planner', 'supervisor')
SHOP_FLOOR_ROLES = (
    'admin', 'production_manager', 'production_planner', 'supervisor',
    'operator')


class InspectionCheckpointViewSet(viewsets.ModelViewSet):
    queryset = InspectionCheckpoint.objects.all()
    serializer_class = InspectionCheckpointSerializer
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class BOMViewSet(viewsets.ModelViewSet):
    queryset = BOM.objects.prefetch_related('components').all()
    serializer_class = BOMSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    search_fields = ['name', 'name_ar', 'product_code', 'version']
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class WorkflowViewSet(viewsets.ModelViewSet):
    queryset = Workflow.objects.select_related(
        'assigned_work_center', 'product'
    ).prefetch_related(
        'stages',
        'stages__inspection_checkpoints',
        'stages__assigned_work_center',
    ).all()
    serializer_class = WorkflowSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    search_fields = ['name', 'name_ar', 'description', 'description_ar']
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('bom', 'workflow').prefetch_related(
        'workflow__stages',
        'workflow__stages__inspection_checkpoints',
        'bom__components',
    ).all()
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['category', 'bom__status']
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class StageViewSet(viewsets.ModelViewSet):
    queryset = Stage.objects.select_related(
        'assigned_work_center', 'workflow'
    ).prefetch_related('inspection_checkpoints').all()
    serializer_class = StageSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    search_fields = ['name', 'name_ar', 'assigned_work_center__name']
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class ProductionLineViewSet(viewsets.ModelViewSet):
    queryset = ProductionLine.objects.prefetch_related('work_centers').all()
    serializer_class = ProductionLineSerializer
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class ShiftViewSet(viewsets.ModelViewSet):
    queryset = Shift.objects.all()
    serializer_class = ShiftSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ['is_active']
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class ProductionOrderViewSet(viewsets.ModelViewSet):
    queryset = ProductionOrder.objects.select_related(
        'product', 'production_line', 'created_by'
    ).prefetch_related(
        'work_orders',
        'stage_executions',
    ).annotate(
        work_orders_total=Count('work_orders', distinct=True),
    ).all()
    serializer_class = ProductionOrderSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['status', 'priority', 'production_line']
    search_fields = ['order_number', 'order_name', 'order_name_ar']
    permission_classes = [RoleWritePermission]
    required_roles = EXECUTION_ROLES

    @action(detail=True, methods=['post'])
    def sync_stages(self, request, pk=None):
        order = self.get_object()
        created = order.sync_stage_executions(reset_planned=True)
        order.recalculate_execution()
        return Response({
            'created': len(created),
            'total': order.stage_executions.count(),
            'status': order.status,
            'progress_percent': order.progress_percent,
        })

    @action(detail=True, methods=['post'])
    def hold(self, request, pk=None):
        order = self.get_object()
        if order.status in ('Completed', 'Cancelled'):
            return Response(
                {'detail': 'A closed order cannot be held.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        order.status = 'On Hold'
        order.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        order = self.get_object()
        if order.status != 'On Hold':
            return Response(
                {'detail': 'Only an order on hold can be resumed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        order.status = 'In Progress' if order.stage_executions.exists() \
            else 'Pending'
        order.save(update_fields=['status', 'updated_at'])
        order.recalculate_execution()
        return Response(self.get_serializer(order).data)


class ProductionOrderStageViewSet(viewsets.ModelViewSet):
    queryset = ProductionOrderStage.objects.select_related(
        'production_order', 'stage', 'assigned_work_center'
    ).all()
    serializer_class = ProductionOrderStageSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ['production_order', 'status', 'assigned_work_center']
    permission_classes = [RoleWritePermission]
    required_roles = EXECUTION_ROLES

    def get_queryset(self):
        queryset = super().get_queryset()
        order_id = self.request.query_params.get('production_order')
        if order_id:
            queryset = queryset.filter(production_order_id=order_id)
        return queryset


class ReschedulingViewSet(viewsets.ModelViewSet):
    queryset = Rescheduling.objects.select_related('production_order').all()
    serializer_class = ReschedulingSerializer
    permission_classes = [RoleWritePermission]
    required_roles = PRODUCTION_ROLES


class ProductionLogViewSet(viewsets.ModelViewSet):
    queryset = ProductionLog.objects.select_related(
        'shift',
        'production_line',
        'production_order',
        'work_order',
        'stage_execution',
        'operator',
        'created_by',
    ).all()
    serializer_class = ProductionLogSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = [
        'date', 'shift', 'production_line', 'production_order', 'work_order']
    search_fields = ['notes', 'notes_ar']
    permission_classes = [RoleWritePermission]
    required_roles = SHOP_FLOOR_ROLES

    def get_queryset(self):
        queryset = super().get_queryset()
        start = self.request.query_params.get('from')
        end = self.request.query_params.get('to')
        if start:
            queryset = queryset.filter(date__gte=start)
        if end:
            queryset = queryset.filter(date__lte=end)
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        operator = serializer.validated_data.get('operator')
        is_operator = bool(user.role and user.role.name == 'operator')
        if is_operator and operator and operator.pk != user.pk:
            raise ValidationError({
                'operator': 'Operators can only log their own output.'})
        serializer.save(operator=operator or user)


class DowntimeEventViewSet(viewsets.ModelViewSet):
    queryset = DowntimeEvent.objects.select_related(
        'production_line',
        'production_order',
        'work_order',
        'stage_execution',
        'created_by',
    ).all()
    serializer_class = DowntimeEventSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = [
        'production_line', 'production_order', 'work_order', 'reason']
    search_fields = ['notes', 'notes_ar']
    permission_classes = [RoleWritePermission]
    required_roles = SHOP_FLOOR_ROLES

    def perform_create(self, serializer):
        started = serializer.validated_data.get('started_at')
        ended = serializer.validated_data.get('ended_at')
        if ended is None:
            serializer.save(started_at=started or timezone.now())
        else:
            serializer.save()
