import datetime as dt

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from administration.permissions import RoleWritePermission, StageApprovalPermission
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
    ProductionOrderListSerializer,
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
CAPACITY_RANGE_DAYS = 90


def _parse_capacity_range(request, default_days=7):
    """Read ``from``/``to`` (YYYY-MM-DD) with a bounded default window."""
    today = timezone.localdate()
    start = today
    end = today + dt.timedelta(days=default_days - 1)
    raw_start = request.query_params.get('from')
    raw_end = request.query_params.get('to')
    if raw_start:
        try:
            start = dt.date.fromisoformat(raw_start)
        except ValueError:
            raise ValidationError(
                {'from': 'Use the YYYY-MM-DD format.'})
    if raw_end:
        try:
            end = dt.date.fromisoformat(raw_end)
        except ValueError:
            raise ValidationError({'to': 'Use the YYYY-MM-DD format.'})
    if end < start:
        raise ValidationError(
            {'to': 'The end date must be on or after the start date.'})
    if (end - start).days + 1 > CAPACITY_RANGE_DAYS:
        raise ValidationError(
            {'to': f'Request at most {CAPACITY_RANGE_DAYS} days.'})
    return start, end


def _shift_window(day, shift):
    """Aware start/end for ``shift`` on ``day``; overnight shifts wrap."""
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(dt.datetime.combine(day, shift.start_time), tz)
    end = timezone.make_aware(dt.datetime.combine(day, shift.end_time), tz)
    if end <= start:
        end += dt.timedelta(days=1)
    return start, end


def _overlap_minutes(start, end, other_start, other_end):
    latest = max(start, other_start)
    earliest = min(end, other_end)
    if earliest <= latest:
        return 0.0
    return (earliest - latest).total_seconds() / 60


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

    @action(detail=True, methods=['get'])
    def capacity(self, request, pk=None):
        """Shift load for a line: open stage windows vs. active shift minutes."""
        line = self.get_object()
        start_day, end_day = _parse_capacity_range(request)
        tz = timezone.get_current_timezone()
        range_start = timezone.make_aware(
            dt.datetime.combine(start_day, dt.time.min), tz)
        range_end = timezone.make_aware(
            dt.datetime.combine(end_day + dt.timedelta(days=1), dt.time.min),
            tz,
        )

        shifts = list(Shift.objects.filter(is_active=True))
        stages = list(
            ProductionOrderStage.objects.filter(
                production_order__production_line=line,
                status__in=('Pending', 'In Progress', 'On Hold'),
                planned_start__isnull=False,
                planned_end__isnull=False,
                planned_end__gt=range_start,
                planned_start__lt=range_end,
            ).select_related('production_order')
        )

        units_per_hour = line.units_per_hour or 0
        shift_count = len(shifts) or 1
        fallback_shift_units = (
            round(line.capacity_limit / shift_count)
            if line.capacity_limit else 0
        )

        days = []
        total_available = 0.0
        total_planned = 0.0
        overloaded_shifts = 0

        day = start_day
        while day <= end_day:
            shift_rows = []
            for shift in shifts:
                window_start, window_end = _shift_window(day, shift)
                planned_minutes = 0.0
                stage_hits = 0
                for stage in stages:
                    overlap = _overlap_minutes(
                        window_start,
                        window_end,
                        stage.planned_start,
                        stage.planned_end,
                    )
                    if overlap:
                        planned_minutes += overlap
                        stage_hits += 1

                available = shift.duration_minutes
                capacity_units = (
                    round(units_per_hour * available / 60)
                    if units_per_hour else fallback_shift_units
                )
                if units_per_hour:
                    planned_units = round(
                        units_per_hour * planned_minutes / 60)
                elif available:
                    planned_units = round(
                        capacity_units * planned_minutes / available)
                else:
                    planned_units = 0
                load_percent = (
                    round(planned_minutes * 100 / available, 1)
                    if available else 0
                )
                overloaded = load_percent > 100
                if overloaded:
                    overloaded_shifts += 1

                shift_rows.append({
                    'shift': shift.id,
                    'name': shift.name,
                    'name_ar': shift.name_ar,
                    'start_time': shift.start_time,
                    'end_time': shift.end_time,
                    'duration_minutes': available,
                    'planned_minutes': round(planned_minutes, 1),
                    'capacity_units': capacity_units,
                    'planned_units': planned_units,
                    'load_percent': load_percent,
                    'overloaded': overloaded,
                    'stage_count': stage_hits,
                })
                total_available += available
                total_planned += planned_minutes

            day_available = sum(
                row['duration_minutes'] for row in shift_rows)
            day_planned = sum(row['planned_minutes'] for row in shift_rows)
            days.append({
                'date': day.isoformat(),
                'available_minutes': day_available,
                'planned_minutes': round(day_planned, 1),
                'load_percent': (
                    round(day_planned * 100 / day_available, 1)
                    if day_available else 0
                ),
                'overloaded': any(row['overloaded'] for row in shift_rows),
                'shifts': shift_rows,
            })
            day += dt.timedelta(days=1)

        return Response({
            'production_line': line.id,
            'production_line_name': line.line_name,
            'production_line_name_ar': line.line_name_ar,
            'units_per_hour': units_per_hour,
            'capacity_limit': line.capacity_limit,
            'from': start_day,
            'to': end_day,
            'shifts': [
                {
                    'id': shift.id,
                    'name': shift.name,
                    'name_ar': shift.name_ar,
                    'start_time': shift.start_time,
                    'end_time': shift.end_time,
                    'duration_minutes': shift.duration_minutes,
                }
                for shift in shifts
            ],
            'days': days,
            'summary': {
                'available_minutes': round(total_available, 1),
                'planned_minutes': round(total_planned, 1),
                'available_hours': round(total_available / 60, 1),
                'planned_hours': round(total_planned / 60, 1),
                'load_percent': (
                    round(total_planned * 100 / total_available, 1)
                    if total_available else 0
                ),
                'overloaded_shifts': overloaded_shifts,
            },
        })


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
        'stage_executions__assigned_work_center',
    ).annotate(
        work_orders_total=Count('work_orders', distinct=True),
        work_orders_completed=Count(
            'work_orders',
            filter=Q(work_orders__status='Completed'),
            distinct=True,
        ),
    ).all()
    serializer_class = ProductionOrderSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['status', 'priority', 'production_line']
    search_fields = ['order_number', 'order_name', 'order_name_ar']
    permission_classes = [RoleWritePermission]
    required_roles = EXECUTION_ROLES

    def get_serializer_class(self):
        # The list drops the nested rows; the detail keeps the full payload.
        if self.action == 'list':
            return ProductionOrderListSerializer
        return ProductionOrderSerializer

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

    @action(detail=True, methods=['post'],
            permission_classes=[StageApprovalPermission])
    def approve(self, request, pk=None):
        """Supervisor approval of a stage waiting for it (L3 completion)."""
        stage = self.get_object()
        if stage.status != 'Awaiting Approval':
            return Response(
                {'detail': 'Only a stage awaiting approval can be approved.'},
                status=status.HTTP_400_BAD_REQUEST)
        if stage.inspections.filter(
                source='machine', final_decision='pending').exists():
            return Response(
                {'detail': 'A machine quality inspection is waiting for a '
                           'countersign.'},
                status=status.HTTP_400_BAD_REQUEST)
        if not stage.approve(request.user):
            return Response(
                {'detail': 'Nothing changed.'},
                status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(stage).data)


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
