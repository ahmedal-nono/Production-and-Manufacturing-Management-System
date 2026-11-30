from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import DecimalField, F, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from administration.permissions import RoleWritePermission
from workflow.models import ProductionOrder, ProductionOrderStage

from .models import (
    Material,
    OrderMaterial,
    StockBalance,
    StockMovement,
    Warehouse,
)
from .serializers import (
    MaterialSerializer,
    OrderMaterialSerializer,
    StockBalanceSerializer,
    StockMovementSerializer,
    WarehouseSerializer,
)

INVENTORY_ROLES = (
    'admin', 'production_manager', 'production_planner', 'supervisor')
MOVEMENT_ROLES = INVENTORY_ROLES + ('operator',)

QUANTITY_FIELD = DecimalField(max_digits=14, decimal_places=3)


def _decimal(value, field):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({field: 'Enter a valid number.'})


def materials_with_stock():
    """Materials annotated with their total on-hand quantity."""
    return Material.objects.annotate(
        on_hand_total=Coalesce(
            Sum('balances__quantity'), Value(Decimal('0')),
            output_field=QUANTITY_FIELD),
    )


class WarehouseViewSet(viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [RoleWritePermission]
    required_roles = INVENTORY_ROLES
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['is_active']
    search_fields = ['name', 'name_ar', 'code', 'location', 'location_ar']


class MaterialViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialSerializer
    permission_classes = [RoleWritePermission]
    required_roles = INVENTORY_ROLES
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['category', 'is_active']
    search_fields = ['name', 'name_ar', 'code']

    def get_queryset(self):
        return materials_with_stock().order_by('code', 'name')

    @action(detail=False, methods=['get'], url_path='low-stock')
    def low_stock(self, request):
        queryset = self.get_queryset().filter(
            reorder_point__gt=0,
            on_hand_total__lte=F('reorder_point'),
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class StockBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockBalance.objects.select_related(
        'material', 'warehouse').all()
    serializer_class = StockBalanceSerializer
    permission_classes = [RoleWritePermission]
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['material', 'warehouse']
    search_fields = ['material__name', 'material__name_ar', 'material__code',
                     'warehouse__name', 'warehouse__code']

    def get_queryset(self):
        totals = StockBalance.objects.filter(
            material=OuterRef('material')).values('material').annotate(
            total=Sum('quantity')).values('total')
        queryset = super().get_queryset().annotate(
            material_total=Coalesce(
                Subquery(totals, output_field=QUANTITY_FIELD),
                Value(Decimal('0')),
            ),
        )
        low_only = self.request.query_params.get('low_stock')
        if low_only and low_only.lower() in ('1', 'true', 'yes'):
            queryset = queryset.filter(
                material__reorder_point__gt=0,
                material_total__lte=F('material__reorder_point'),
            )
        return queryset


class StockMovementViewSet(viewsets.ModelViewSet):
    queryset = StockMovement.objects.select_related(
        'material', 'warehouse', 'production_order', 'work_order',
        'stage_execution', 'created_by',
    ).all()
    serializer_class = StockMovementSerializer
    permission_classes = [RoleWritePermission]
    required_roles = MOVEMENT_ROLES
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = [
        'material', 'warehouse', 'movement_type', 'production_order',
        'work_order', 'stage_execution',
    ]
    search_fields = ['reference', 'notes', 'notes_ar', 'material__name',
                     'material__code']

    def get_queryset(self):
        queryset = super().get_queryset()
        start = self.request.query_params.get('from')
        end = self.request.query_params.get('to')
        if start:
            queryset = queryset.filter(created_at__date__gte=start)
        if end:
            queryset = queryset.filter(created_at__date__lte=end)
        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except DjangoValidationError as error:
            if hasattr(error, 'message_dict'):
                raise ValidationError(error.message_dict)
            raise ValidationError({'detail': error.messages})


class OrderMaterialViewSet(viewsets.ModelViewSet):
    queryset = OrderMaterial.objects.select_related(
        'material', 'production_order').all()
    serializer_class = OrderMaterialSerializer
    permission_classes = [RoleWritePermission]
    required_roles = INVENTORY_ROLES
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_fields = ['production_order', 'material']
    search_fields = ['material__name', 'material__name_ar', 'material__code',
                     'production_order__order_name']

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('shortages') in ('1', 'true', 'yes'):
            queryset = queryset.filter(
                issued_quantity__lt=F('required_quantity'))
        return queryset

    def perform_create(self, serializer):
        requirement = serializer.save()
        OrderMaterial.sync_for(
            requirement.production_order_id, requirement.material_id)
        requirement.refresh_from_db()
        serializer.instance = requirement

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        order_id = request.data.get('production_order')
        if not order_id:
            raise ValidationError(
                {'production_order': 'Select a production order.'})
        order = get_object_or_404(ProductionOrder, pk=order_id)
        bom = order.product.bom
        if bom is None:
            raise ValidationError({
                'production_order':
                    'This order product has no BOM to explode.'})

        components = bom.components.select_related('material').filter(
            material__isnull=False)
        created = 0
        updated = 0
        for component in components:
            required = Decimal(component.quantity) * order.quantity
            _, was_created = OrderMaterial.objects.update_or_create(
                production_order=order,
                material=component.material,
                defaults={'required_quantity': required},
            )
            OrderMaterial.sync_for(order.pk, component.material_id)
            created += 1 if was_created else 0
            updated += 0 if was_created else 1

        requirements = self.get_queryset().filter(production_order=order)
        return Response({
            'created': created,
            'updated': updated,
            'requirements': self.get_serializer(
                requirements, many=True).data,
        })

    @action(detail=True, methods=['post'])
    def issue(self, request, pk=None):
        requirement = self.get_object()
        quantity = _decimal(request.data.get('quantity'), 'quantity')
        if quantity <= 0:
            raise ValidationError(
                {'quantity': 'Enter a quantity greater than zero.'})

        warehouse_id = request.data.get('warehouse')
        if not warehouse_id:
            raise ValidationError({'warehouse': 'Select a warehouse.'})
        warehouse = get_object_or_404(Warehouse, pk=warehouse_id)

        stage = None
        stage_id = request.data.get('stage_execution')
        if stage_id:
            stage = get_object_or_404(ProductionOrderStage, pk=stage_id)
            if stage.production_order_id != requirement.production_order_id:
                raise ValidationError({
                    'stage_execution':
                        'The stage does not belong to this order.'})

        try:
            StockMovement.objects.create(
                material=requirement.material,
                warehouse=warehouse,
                movement_type='issue',
                quantity=quantity,
                unit_cost=requirement.material.unit_cost,
                production_order=requirement.production_order,
                stage_execution=stage,
                reference=f'MO-{requirement.production_order.order_number}',
                notes=request.data.get('notes', '') or '',
                notes_ar=request.data.get('notes_ar', '') or '',
                created_by=request.user,
            )
        except DjangoValidationError as error:
            if hasattr(error, 'message_dict'):
                raise ValidationError(error.message_dict)
            raise ValidationError({'detail': error.messages})

        requirement.refresh_from_db()
        return Response(
            self.get_serializer(requirement).data,
            status=status.HTTP_201_CREATED,
        )


class InventorySummaryAPI(APIView):
    """Headline stock figures and the materials below their reorder point."""

    permission_classes = [RoleWritePermission]

    def get(self, request, *args, **kwargs):
        materials = list(materials_with_stock())
        low_stock = [
            material for material in materials
            if material.reorder_point > 0 and
            material.on_hand <= material.reorder_point
        ]
        stock_value = sum(
            (material.on_hand * material.unit_cost for material in materials),
            Decimal('0'),
        )
        open_requirements = OrderMaterial.objects.filter(
            issued_quantity__lt=F('required_quantity'))
        shortage_units = sum(
            (row.remaining_quantity for row in open_requirements),
            Decimal('0'),
        )

        return Response({
            'materials': len(materials),
            'warehouses': Warehouse.objects.filter(is_active=True).count(),
            'stock_value': str(stock_value.quantize(Decimal('0.01'))),
            'low_stock_count': len(low_stock),
            'open_requirements': open_requirements.count(),
            'shortage_units': str(shortage_units),
            'low_stock': MaterialSerializer(
                low_stock[:20], many=True).data,
            'as_of': timezone.now(),
        })
