from django.db.models import Prefetch
from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from administration.models import User
from administration.permissions import RoleWritePermission
from work_instructions.models import WorkOrder
from .models import Inspection, InspectionChecklist, ReworkRequest
from .serializers import (
    InspectionChecklistSerializer,
    InspectionListSerializer,
    InspectionSerializer,
    ReworkRequestSerializer,
    WorkOrderDetailSerializer,
    WorkOrderSerializer,
)

QUALITY_ROLES = (
    'admin',
    'quality_control_manager',
    'quality_control_inspector',
)
REWORK_ROLES = (
    'admin',
    'production_manager',
    'supervisor',
    'quality_control_manager',
    'quality_control_inspector',
    'operator',
)


class WorkOrderListView(generics.ListAPIView):
    queryset = WorkOrder.objects.select_related(
        'production_line').prefetch_related(
        Prefetch(
            'inspection_set',
            queryset=Inspection.objects.order_by('-updated_at'),
            to_attr='ordered_inspections',
        )
    )
    serializer_class = WorkOrderSerializer
    permission_classes = [IsAuthenticated]


class WorkOrderDetailView(generics.RetrieveAPIView):
    queryset = WorkOrder.objects.select_related(
        'production_line', 'production_order',
    ).prefetch_related(
        'job_cards',
        'job_cards__assigned_to',
        'job_cards__operator',
        'production_order__stage_executions',
    )
    serializer_class = WorkOrderDetailSerializer
    permission_classes = [IsAuthenticated]


class InspectionListCreateView(generics.ListCreateAPIView):
    # The list serializer does not embed checklist items, so no prefetch is
    # needed here; the detail view below keeps it for update responses.
    queryset = Inspection.objects.select_related(
        'work_order', 'work_order__production_line', 'stage_execution',
        'checkpoint', 'inspector', 'approved_by',
    ).all()
    serializer_class = InspectionSerializer
    permission_classes = [RoleWritePermission]
    required_roles = QUALITY_ROLES

    def get_serializer_class(self):
        # The list is read-only and does not need the nested checklist.
        if self.request.method == 'GET':
            return InspectionListSerializer
        return InspectionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        work_order = self.request.query_params.get('work_order')
        decision = self.request.query_params.get('decision')
        if work_order:
            queryset = queryset.filter(work_order_id=work_order)
        if decision:
            queryset = queryset.filter(final_decision=decision)
        return queryset


class InspectionDetailView(generics.RetrieveUpdateAPIView):
    queryset = Inspection.objects.select_related(
        'work_order', 'work_order__production_line', 'stage_execution',
        'checkpoint', 'inspector', 'approved_by',
    ).prefetch_related(
        Prefetch(
            'checklist_items',
            queryset=InspectionChecklist.objects.select_related(
                'job_card', 'job_card__assigned_to', 'job_card__operator'),
        ),
    )
    serializer_class = InspectionSerializer
    permission_classes = [RoleWritePermission]
    required_roles = QUALITY_ROLES

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.final_decision == 'rework' and not hasattr(
                instance, 'rework_request'):
            ReworkRequest.objects.create(
                inspection=instance,
                status='pending',
                quantity=instance.defect_quantity,
            )


class InspectionChecklistUpdateView(generics.UpdateAPIView):
    queryset = InspectionChecklist.objects.all()
    serializer_class = InspectionChecklistSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    permission_classes = [RoleWritePermission]
    required_roles = QUALITY_ROLES


class ReworkRequestListView(generics.ListAPIView):
    queryset = ReworkRequest.objects.select_related(
        'inspection', 'inspection__work_order', 'assigned_to',
        'completed_by',
    ).prefetch_related('inspection__checklist_items')
    serializer_class = ReworkRequestSerializer
    permission_classes = [IsAuthenticated]


class ReworkRequestUpdateView(generics.UpdateAPIView):
    queryset = ReworkRequest.objects.select_related(
        'inspection', 'inspection__work_order', 'assigned_to',
        'completed_by',
    ).prefetch_related('inspection__checklist_items')
    serializer_class = ReworkRequestSerializer
    permission_classes = [RoleWritePermission]
    required_roles = REWORK_ROLES


class AssigneeListView(APIView):
    """Lightweight user directory for operators, inspectors and assignees."""

    permission_classes = [IsAuthenticated]
    allowed_roles = (
        'admin', 'production_manager', 'production_planner', 'supervisor',
        'operator', 'quality_control_manager', 'quality_control_inspector',
    )

    def get(self, request):
        role = request.query_params.get('role')
        queryset = User.objects.filter(is_active=True).select_related('role')
        if role:
            queryset = queryset.filter(role__name=role)
        else:
            queryset = queryset.filter(role__name__in=self.allowed_roles)
        data = [
            {
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'role': user.role.name if user.role else None,
            }
            for user in queryset.order_by('full_name')
        ]
        return Response(data)
