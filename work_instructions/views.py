from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from administration.permissions import RoleWritePermission
from .models import JobCard, WorkInstruction, WorkOrder
from .serializers import (
    JobCardListSerializer,
    JobCardSerializer,
    WorkInstructionSerializer,
    WorkOrderSerializer,
)

WORKORDER_ROLES = (
    'admin', 'production_manager', 'production_planner', 'supervisor')
JOB_CARD_ROLES = ('admin', 'production_manager', 'supervisor', 'operator')


def _role(user):
    return user.role.name if getattr(user, 'role', None) else None


class WorkOrderViewSet(viewsets.ModelViewSet):
    queryset = WorkOrder.objects.select_related(
        'work_instruction', 'production_line', 'production_order',
        'assigned_supervisor', 'created_by',
    ).prefetch_related('job_cards').all()
    serializer_class = WorkOrderSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['status', 'priority', 'production_line',
                        'production_order']
    search_fields = ['number', 'name', 'name_ar']
    permission_classes = [RoleWritePermission]
    required_roles = WORKORDER_ROLES

    def get_queryset(self):
        queryset = super().get_queryset()
        po_id = self.request.query_params.get('production_order')
        if po_id:
            queryset = queryset.filter(production_order_id=po_id)
        return queryset

    @action(detail=True, methods=['post'])
    def release(self, request, pk=None):
        work_order = self.get_object()
        if work_order.status not in ('Pending', 'On Hold'):
            return Response(
                {'detail': 'Only a pending or held work order can be released.'},
                status=400,
            )
        if not work_order.production_line_id:
            return Response(
                {'detail': 'Assign a production line before releasing.'},
                status=400,
            )
        work_order.status = 'Released'
        work_order.released_at = timezone.now()
        work_order.save(update_fields=['status', 'released_at', 'updated_at'])
        return Response(self.get_serializer(work_order).data)

    @action(detail=True, methods=['post'])
    def generate_job_cards(self, request, pk=None):
        work_order = self.get_object()
        instruction = work_order.work_instruction
        order = work_order.production_order

        created = 0
        if order is not None:
            stages = list(
                order.stage_executions.select_related('stage')
                .order_by('sequence', 'id')
            )
            for index, execution in enumerate(stages, start=1):
                _, was_created = JobCard.objects.get_or_create(
                    work_order=work_order,
                    task_name=execution.stage_name,
                    defaults={
                        'sequence': index,
                        'task_name_ar': execution.stage_name_ar or '',
                        'required_tools': instruction.tools_required,
                        'required_tools_ar': instruction.tools_required_ar,
                        'required_materials': instruction.materials_required,
                        'required_materials_ar': (
                            instruction.materials_required_ar),
                        'status': 'Not Started',
                        'assigned_to': execution.assigned_work_center,
                        'planned_start': execution.planned_start,
                        'planned_end': execution.planned_end,
                    },
                )
                if was_created:
                    created += 1

        if created == 0 and not work_order.job_cards.exists():
            assigned_to = None
            if work_order.production_line_id:
                assigned_to = work_order.production_line.work_centers.first()
            steps = [
                step.strip()
                for step in (instruction.task_steps or '').split('\n')
                if step.strip()
            ]
            for index, task in enumerate(steps, start=1):
                _, was_created = JobCard.objects.get_or_create(
                    work_order=work_order,
                    task_name=task,
                    defaults={
                        'sequence': index,
                        'required_tools': instruction.tools_required,
                        'required_tools_ar': instruction.tools_required_ar,
                        'required_materials': instruction.materials_required,
                        'required_materials_ar': (
                            instruction.materials_required_ar),
                        'status': 'Not Started',
                        'assigned_to': assigned_to,
                    },
                )
                if was_created:
                    created += 1

        return Response({
            'message': 'Job cards generated successfully',
            'created': created,
            'total': JobCard.objects.filter(work_order=work_order).count(),
        })


class JobCardViewSet(viewsets.ModelViewSet):
    queryset = JobCard.objects.select_related(
        'work_order',
        'work_order__work_instruction',
        'work_order__production_line',
        'work_order__production_order',
        'assigned_to',
        'operator',
    ).all()
    serializer_class = JobCardSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['status', 'assigned_to', 'operator', 'work_order']
    search_fields = ['task_name', 'task_name_ar', 'work_order__name',
                     'work_order__name_ar', 'assigned_to__name',
                     'assigned_to__name_ar', 'operator__full_name']
    permission_classes = [RoleWritePermission]
    required_roles = JOB_CARD_ROLES

    def get_serializer_class(self):
        # The list only needs the fields the table shows; details stay full.
        if self.action == 'list':
            return JobCardListSerializer
        return JobCardSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        work_order_id = params.get('work_order_id')
        if work_order_id:
            queryset = queryset.filter(work_order_id=work_order_id)
        if params.get('mine') in ('1', 'true', 'yes'):
            user = self.request.user
            queryset = queryset.filter(
                models_q_operator_or_unassigned(user))
        # Filters applied by the job-card table in the UI.
        priority = params.get('priority')
        if priority:
            queryset = queryset.filter(work_order__priority=priority)
        line = params.get('production_line')
        if line:
            queryset = queryset.filter(work_order__production_line_id=line)
        due_from = params.get('due_from')
        if due_from:
            queryset = queryset.filter(work_order__due_date__date__gte=due_from)
        due_to = params.get('due_to')
        if due_to:
            queryset = queryset.filter(work_order__due_date__date__lte=due_to)
        return queryset

    def _check_operator_scope(self, card):
        user = self.request.user
        if _role(user) != 'operator':
            return
        if card.operator_id and card.operator_id != user.id:
            raise PermissionDenied(
                'This job card is assigned to another operator.')
        if 'operator' in self.request.data:
            try:
                requested = int(self.request.data.get('operator'))
            except (TypeError, ValueError):
                requested = None
            if requested and requested != user.id:
                raise PermissionDenied(
                    'Operators cannot assign work to other users.')

    def update(self, request, *args, **kwargs):
        self._check_operator_scope(self.get_object())
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        self._check_operator_scope(self.get_object())
        return super().partial_update(request, *args, **kwargs)

    def perform_update(self, serializer):
        user = self.request.user
        if _role(user) == 'operator':
            serializer.save(operator=user)
        else:
            serializer.save()

    def perform_create(self, serializer):
        request = self.request
        operator = serializer.validated_data.get('operator')
        if _role(request.user) == 'operator':
            serializer.save(operator=request.user)
        else:
            serializer.save()


class WorkInstructionViewSet(viewsets.ModelViewSet):
    queryset = WorkInstruction.objects.all()
    serializer_class = WorkInstructionSerializer
    permission_classes = [RoleWritePermission]
    required_roles = WORKORDER_ROLES


def models_q_operator_or_unassigned(user):
    from django.db.models import Q
    return Q(operator=user) | Q(operator__isnull=True)
