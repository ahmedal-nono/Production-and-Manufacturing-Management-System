from django.db.models import Count, Max, Q
from rest_framework import viewsets
from rest_framework.viewsets import ModelViewSet
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
# from administration import permissions
from .models import (
    Machine, MachineEvent, MachineLevelChange, Maintenance, WorkCenter,
    Workstation)
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from .serializers import (
    MachineEventIngestSerializer, MachineEventListSerializer,
    MachineLevelChangeSerializer, MachineListSerializer, MachineSerializer,
    MaintenanceSerializer, WorkCenterSerializer, WorkstationSerializer)
from .services import (
    MachineEventRejected, bind_stages, ingest_event, machine_fleet_summary,
    machine_state, set_machine_level)
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from .models import Workstation
from .serializers import WorkstationSerializer
from administration.permissions import IsMachineOrAdmin, RoleWritePermission

WORKCENTRE_ROLES = ('admin', 'production_manager')

class WorkCenterViewSet(viewsets.ModelViewSet):
    queryset = WorkCenter.objects.all()
    serializer_class = WorkCenterSerializer
    permission_classes = [RoleWritePermission]
    required_roles = WORKCENTRE_ROLES
    
    




class WorkstationViewSet(viewsets.ViewSet):  # Using ViewSet instead of ModelViewSet
    queryset = Workstation.objects.all()  # Make sure this is defined
    permission_classes = [RoleWritePermission]
    required_roles = WORKCENTRE_ROLES
    
    def list(self, request):
        # Custom list logic
        work_center = request.query_params.get('work_center', None)
        
        if work_center:
            queryset = Workstation.objects.select_related(
                'work_center').filter(work_center=work_center)
        else:
            queryset = Workstation.objects.select_related('work_center').all()
            
        serializer = WorkstationSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def retrieve(self, request, pk=None):
        # Custom retrieve logic
        try:
            workstation = Workstation.objects.select_related(
                'work_center').get(pk=pk)
            serializer = WorkstationSerializer(workstation)
            return Response(serializer.data)
        except Workstation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
    
    def create(self, request):
        # Custom create logic
        serializer = WorkstationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, pk=None):
        # Custom update logic
        try:
            workstation = Workstation.objects.get(pk=pk)
        except Workstation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
            
        serializer = WorkstationSerializer(workstation, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def partial_update(self, request, pk=None):
        try:
            workstation = Workstation.objects.get(pk=pk)
        except Workstation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = WorkstationSerializer(
            workstation, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, pk=None):
        # Custom delete logic
        try:
            workstation = Workstation.objects.get(pk=pk)
            workstation.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Workstation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
    
    # You can also add custom actions
    @action(detail=True, methods=['get'])
    def custom_action(self, request, pk=None):
        try:
            Workstation.objects.get(pk=pk)
        except Workstation.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        # Your custom logic here
        return Response({'message': 'Custom action performed'})
# class WorkstationViewSet(viewsets.ModelViewSet):
#     queryset = Workstation.objects.all()
#     serializer_class = WorkstationSerializer
#     filter_backends = [DjangoFilterBackend]  # Enable filtering
#     filterset_fields = ['work_center']  # Allow filtering by work_center
#     permission_classes = [AllowAny]


# class WorkstationViewSet(viewsets.ModelViewSet):
#     queryset = Workstation.objects.all()
#     serializer_class = WorkstationSerializer
#     filter_backends = [DjangoFilterBackend]
#     filterset_fields = ['work_center']
#     permission_classes = [AllowAny]

#     # Customize the queryset based on request parameters or user
#     def get_queryset(self):
#         queryset = super().get_queryset()
        
#         # Example: Add additional filtering
#         status = self.request.query_params.get('status', None)
#         if status:
#             queryset = queryset.filter(status=status)
            
#         # Example: Order by a specific field
#         queryset = queryset.order_by('name')
        
#         return queryset

#     # Customize create method
#     def create(self, request, *args, **kwargs):
#         # You can modify the request data before creation
#         request.data['created_by'] = request.user.id if request.user.is_authenticated else None
        
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         self.perform_create(serializer)
        
#         # Custom response after creation
#         headers = self.get_success_headers(serializer.data)
#         return Response(
#             {
#                 'status': 'success',
#                 'data': serializer.data,
#                 'message': 'Workstation created successfully'
#             },
#             status=status.HTTP_201_CREATED,
#             headers=headers
#         )

#     # Customize update method
#     def update(self, request, *args, **kwargs):
#         partial = kwargs.pop('partial', False)
#         instance = self.get_object()
        
#         # Add custom validation or modification here
#         if instance.is_locked and not request.user.is_superuser:
#             return Response(
#                 {'error': 'This workstation is locked and cannot be modified'},
#                 status=status.HTTP_403_FORBIDDEN
#             )
        
#         serializer = self.get_serializer(instance, data=request.data, partial=partial)
#         serializer.is_valid(raise_exception=True)
#         self.perform_update(serializer)

#         return Response(
#             {
#                 'status': 'success',
#                 'data': serializer.data,
#                 'message': 'Workstation updated successfully'
#             }
#         )

#     # Add custom actions
#     @action(detail=True, methods=['post'])
#     def activate(self, request, pk=None):
#         workstation = self.get_object()
#         workstation.is_active = True
#         workstation.save()
#         return Response({'status': 'activated'})

#     @action(detail=True, methods=['post'])
#     def deactivate(self, request, pk=None):
#         workstation = self.get_object()
#         workstation.is_active = False
#         workstation.save()
#         return Response({'status': 'deactivated'})

#     @action(detail=False, methods=['get'])
#     def summary(self, request):
#         # Custom endpoint for summary statistics
#         total = self.get_queryset().count()
#         active = self.get_queryset().filter(is_active=True).count()
#         return Response({
#             'total_workstations': total,
#             'active_workstations': active,
#             'inactive_workstations': total - active
#         })

#     # You can override perform_create/perform_update for additional logic
#     def perform_create(self, serializer):
#         # Additional actions before saving
#         serializer.save()

#     def perform_destroy(self, instance):
#         # Custom delete logic
#         if instance.is_protected:
#             raise ValidationError("This workstation is protected and cannot be deleted")
#         instance.delete()
class MaintenanceViewSet(viewsets.ModelViewSet):
    queryset = Maintenance.objects.select_related('workstation').all()
    serializer_class = MaintenanceSerializer
    permission_classes = [RoleWritePermission]
    required_roles = WORKCENTRE_ROLES


MACHINE_WRITE_ROLES = ('production_manager',)


class MachineViewSet(viewsets.ModelViewSet):
    """Machine registry: CRUD plus level changes, history and state.

    Reads are open to every authenticated user; writes and level changes are
    limited to production managers and admins (RoleWritePermission lets the
    admin role through automatically).
    """

    queryset = Machine.objects.select_related(
        'work_center', 'service_user').annotate(
        level_changes_count=Count('level_changes', distinct=True),
        last_heartbeat_at=Max(
            'events__occurred_at', filter=Q(events__event_type='heartbeat')),
        open_downtime_count=Count(
            'downtime_events',
            filter=Q(downtime_events__ended_at__isnull=True),
            distinct=True),
    ).all()
    permission_classes = [RoleWritePermission]
    required_roles = MACHINE_WRITE_ROLES
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['work_center', 'category', 'automation_level',
                        'protocol', 'is_active']
    search_fields = ['code', 'name', 'name_ar', 'work_center__name']

    def get_serializer_class(self):
        if self.action == 'list':
            return MachineListSerializer
        return MachineSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def set_level(self, request, pk=None):
        machine = self.get_object()
        level = request.data.get('level')
        reason = (request.data.get('reason') or '').strip()
        if level not in dict(Machine.LEVEL_CHOICES):
            return Response(
                {'level': ['Use one of L0, L1, L2, L3, L4.']},
                status=status.HTTP_400_BAD_REQUEST)
        change = set_machine_level(machine, level, request.user, reason)
        if change is None:
            return Response({'detail': 'The level did not change.'})
        return Response(MachineLevelChangeSerializer(change).data)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        machine = self.get_object()
        rows = machine.level_changes.select_related('changed_by').all()
        return Response(MachineLevelChangeSerializer(rows, many=True).data)

    @action(detail=True, methods=['get'])
    def state(self, request, pk=None):
        return Response(machine_state(self.get_object()))

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Fleet counters for the live board."""
        return Response(machine_fleet_summary())

    @action(detail=True, methods=['post'])
    def bind_stages(self, request, pk=None):
        machine = self.get_object()
        raw = request.data.get('stage_ids') or []
        try:
            stage_ids = [int(value) for value in raw]
        except (TypeError, ValueError):
            return Response(
                {'stage_ids': ['Use a list of stage ids.']},
                status=status.HTTP_400_BAD_REQUEST)
        stages = bind_stages(machine, stage_ids, request.user)
        return Response({
            'stages': [
                {'id': stage.id, 'name': stage.name,
                 'workflow': stage.workflow.name}
                for stage in stages
            ],
        })


class MachineEventViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only machine event log (no writes through the API)."""

    queryset = MachineEvent.objects.select_related(
        'machine', 'stage_execution').all()
    serializer_class = MachineEventListSerializer
    permission_classes = [RoleWritePermission]
    required_roles = ('production_manager',)
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ['machine', 'event_type', 'status']


class MachineEventIngestAPI(APIView):
    """POST /api/workcentre/machine-events/ingest/ - one event per call.

    Authenticated with a per-machine API token (DRF authtoken) or a JWT for
    administrators. Returns 201 processed, 202 recorded but rejected, 200 for
    a duplicate ``event_id`` and 400 for an invalid payload.
    """

    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsMachineOrAdmin]

    def post(self, request):
        machine = getattr(request.user, 'machine', None)
        if machine is None:
            role = getattr(request.user, 'role', None)
            is_admin = request.user.is_superuser or (
                role is not None and role.name == 'admin')
            if is_admin:
                code = request.data.get('machine')
                machine = (Machine.objects.filter(code=code).first()
                           if code else None)
        if machine is None:
            return Response(
                {'detail': 'No machine is linked to this account.'},
                status=status.HTTP_400_BAD_REQUEST)

        serializer = MachineEventIngestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            event, created = ingest_event(machine, serializer.validated_data)
        except MachineEventRejected as rejection:
            return Response(
                {'status': 'rejected', 'reason': rejection.reason,
                 'detail': rejection.detail},
                status=status.HTTP_400_BAD_REQUEST)

        body = {
            'id': event.id,
            'event_id': event.event_id,
            'status': event.status,
            'reject_reason': event.reject_reason,
            'duplicate': not created,
        }
        if not created:
            return Response(body, status=status.HTTP_200_OK)
        if event.status == 'rejected':
            return Response(body, status=status.HTTP_202_ACCEPTED)
        return Response(body, status=status.HTTP_201_CREATED)


class MachineMeAPI(APIView):
    """GET /api/workcentre/machine/me/ - machine linked to this token."""

    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsMachineOrAdmin]

    def get(self, request):
        machine = getattr(request.user, 'machine', None)
        if machine is None:
            return Response(
                {'detail': 'No machine is linked to this account.'},
                status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'machine': MachineListSerializer(machine).data,
            'state': machine_state(machine),
        })