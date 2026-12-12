import math

from django.utils import timezone
from rest_framework import serializers

from workcentre.models import WorkCenter
from .models import (
    BOM,
    Product,
    Workflow,
    Stage,
    InspectionCheckpoint,
    Component,
    ProductionLine,
    ProductionOrder,
    ProductionOrderStage,
    ProductionLog,
    DowntimeEvent,
    Rescheduling,
    Shift,
)


class InspectionCheckpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionCheckpoint
        fields = [
            'id',
            'checkpoint_name',
            'checkpoint_name_ar',
            'inspection_criteria',
            'inspection_criteria_ar',
            'tools_equipment_required',
            'tools_equipment_required_ar',
        ]


class StageSerializer(serializers.ModelSerializer):
    inspection_checkpoints = serializers.PrimaryKeyRelatedField(
        queryset=InspectionCheckpoint.objects.all(),
        many=True,
        required=False,
    )
    workflow = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Stage
        fields = [
            'id',
            'name',
            'name_ar',
            'description',
            'description_ar',
            'assigned_work_center',
            'work_order',
            'duration',
            'inspection_checkpoints',
            'workflow',
        ]

    def create(self, validated_data):
        checkpoints = validated_data.pop('inspection_checkpoints', [])
        stage = Stage.objects.create(**validated_data)
        if checkpoints:
            stage.inspection_checkpoints.set(checkpoints)
        return stage


class WorkflowSerializer(serializers.ModelSerializer):
    stages = StageSerializer(many=True, required=False)
    assigned_work_center = serializers.PrimaryKeyRelatedField(
        queryset=WorkCenter.objects.all(),
        required=False,
        allow_null=True,
    )
    product = serializers.PrimaryKeyRelatedField(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source='product',
        write_only=True,
    )

    class Meta:
        model = Workflow
        fields = [
            'id',
            'name',
            'name_ar',
            'description',
            'description_ar',
            'product',
            'product_id',
            'assigned_work_center',
            'stages',
        ]

    def create(self, validated_data):
        stages_data = validated_data.pop('stages', [])
        workflow = Workflow.objects.create(**validated_data)
        for stage_data in stages_data:
            checkpoints = stage_data.pop('inspection_checkpoints', [])
            stage = Stage.objects.create(workflow=workflow, **stage_data)
            stage.inspection_checkpoints.set(checkpoints)
        return workflow

    def update(self, instance, validated_data):
        stages_data = validated_data.pop('stages', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if stages_data is not None:
            instance.stages.all().delete()
            for stage_data in stages_data:
                checkpoints = stage_data.pop('inspection_checkpoints', [])
                stage = Stage.objects.create(workflow=instance, **stage_data)
                stage.inspection_checkpoints.set(checkpoints)
        return instance


class ComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Component
        fields = [
            'id',
            'name',
            'name_ar',
            'part_number',
            'quantity',
            'unit',
            'unit_cost',
            'material',
        ]


class BOMSerializer(serializers.ModelSerializer):
    components = ComponentSerializer(many=True)

    class Meta:
        model = BOM
        fields = [
            'id',
            'name',
            'name_ar',
            'product_code',
            'version',
            'status',
            'last_updated',
            'components',
        ]

    def create(self, validated_data):
        comps = validated_data.pop('components', [])
        bom = BOM.objects.create(**validated_data)
        for comp_data in comps:
            Component.objects.create(bom=bom, **comp_data)
        return bom

    def update(self, instance, validated_data):
        comps = validated_data.pop('components', [])
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        instance.components.all().delete()
        for comp_data in comps:
            Component.objects.create(bom=instance, **comp_data)
        return instance


class ProductSerializer(serializers.ModelSerializer):
    bom = BOMSerializer(read_only=True)
    workflow = WorkflowSerializer(read_only=True)
    bom_id = serializers.PrimaryKeyRelatedField(
        queryset=BOM.objects.all(),
        source='bom',
        write_only=True,
        required=False,
        allow_null=True,
    )
    workflow_id = serializers.PrimaryKeyRelatedField(
        queryset=Workflow.objects.all(),
        source='workflow',
        write_only=True,
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'name_ar',
            'sku',
            'category',
            'specifications',
            'specifications_ar',
            'bom',
            'workflow',
            'bom_id',
            'workflow_id',
        ]


class ProductionLineSerializer(serializers.ModelSerializer):
    work_centers = serializers.PrimaryKeyRelatedField(
        queryset=WorkCenter.objects.all(),
        many=True,
    )

    class Meta:
        model = ProductionLine
        fields = [
            'id',
            'line_name',
            'line_name_ar',
            'capacity_limit',
            'oee_target',
            'units_per_hour',
            'status',
            'maintenance_schedule',
            'maintenance_schedule_ar',
            'preferred_shift',
            'preferred_shift_ar',
            'work_centers',
        ]

    def create(self, validated_data):
        wcs = validated_data.pop('work_centers', [])
        line = ProductionLine.objects.create(**validated_data)
        line.work_centers.set(wcs)
        return line

    def update(self, instance, validated_data):
        wcs = validated_data.pop('work_centers', None)
        instance = super().update(instance, validated_data)
        if wcs is not None:
            instance.work_centers.set(wcs)
        return instance


class ShiftSerializer(serializers.ModelSerializer):
    duration_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Shift
        fields = [
            'id',
            'name',
            'name_ar',
            'start_time',
            'end_time',
            'is_active',
            'sequence',
            'duration_minutes',
        ]


class ProductionOrderStageSerializer(serializers.ModelSerializer):
    stage_name = serializers.CharField(read_only=True)
    stage_name_ar = serializers.CharField(read_only=True)
    assigned_work_center_name = serializers.CharField(
        source='assigned_work_center.name', read_only=True)
    assigned_work_center_name_ar = serializers.CharField(
        source='assigned_work_center.name_ar', read_only=True)
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = ProductionOrderStage
        fields = [
            'id',
            'production_order',
            'stage',
            'stage_name',
            'stage_name_ar',
            'sequence',
            'status',
            'planned_start',
            'planned_end',
            'actual_start',
            'actual_end',
            'quantity_in',
            'quantity_out',
            'quantity_scrapped',
            'quantity_reworked',
            'assigned_work_center',
            'assigned_work_center_name',
            'assigned_work_center_name_ar',
            'machine',
            'approval_required',
            'approved_by',
            'approved_at',
            'approved_quantity',
            'notes',
            'notes_ar',
            'progress_percent',
        ]
        read_only_fields = [
            'production_order', 'stage', 'sequence', 'machine',
            'approval_required', 'approved_by', 'approved_at',
            'approved_quantity',
        ]

    def get_progress_percent(self, obj):
        if obj.status == 'Completed':
            return 100
        if obj.status == 'Awaiting Approval':
            return 95
        if obj.status == 'In Progress':
            return 50
        return 0

    def validate(self, attrs):
        instance = self.instance
        status = attrs.get('status', getattr(instance, 'status', 'Pending'))
        if instance and instance.status == 'Cancelled' and status != 'Cancelled':
            raise serializers.ValidationError(
                {'status': 'A cancelled stage cannot be reopened.'})
        return attrs

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        instance.production_order.recalculate_execution()
        return instance

    def create(self, validated_data):
        instance = super().create(validated_data)
        instance.production_order.recalculate_execution()
        return instance


class ProductionOrderSerializer(serializers.ModelSerializer):
    work_orders = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    work_orders_count = serializers.SerializerMethodField()
    completed_work_orders = serializers.SerializerMethodField()
    stage_executions = ProductionOrderStageSerializer(many=True, read_only=True)
    progress_percent = serializers.IntegerField(read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_name_ar = serializers.CharField(
        source='product.name_ar', read_only=True)
    production_line_name = serializers.CharField(
        source='production_line.line_name', read_only=True)
    production_line_name_ar = serializers.CharField(
        source='production_line.line_name_ar', read_only=True)
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True)

    def get_work_orders_count(self, obj):
        annotated = getattr(obj, 'work_orders_total', None)
        if annotated is not None:
            return annotated
        return obj.work_orders.count()

    def get_completed_work_orders(self, obj):
        annotated = getattr(obj, 'work_orders_completed', None)
        if annotated is not None:
            return annotated
        return obj.work_orders.filter(status='Completed').count()

    class Meta:
        model = ProductionOrder
        fields = [
            'id',
            'order_number',
            'order_name',
            'order_name_ar',
            'priority',
            'product',
            'product_name',
            'product_name_ar',
            'quantity',
            'start_date',
            'end_date',
            'actual_start',
            'actual_end',
            'quantity_produced',
            'quantity_scrapped',
            'quantity_reworked',
            'production_line',
            'production_line_name',
            'production_line_name_ar',
            'status',
            'notes',
            'notes_ar',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
            'work_orders',
            'work_orders_count',
            'completed_work_orders',
            'stage_executions',
            'progress_percent',
        ]
        read_only_fields = [
            'order_number', 'actual_start', 'actual_end',
            'quantity_produced', 'quantity_scrapped', 'quantity_reworked',
            'created_by', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        instance = self.instance
        line = attrs.get(
            'production_line',
            getattr(instance, 'production_line', None),
        )
        start = attrs.get('start_date', getattr(instance, 'start_date', None))
        end = attrs.get('end_date', getattr(instance, 'end_date', None))
        quantity = attrs.get(
            'quantity', getattr(instance, 'quantity', 0) or 0)

        if start and end and end <= start:
            raise serializers.ValidationError(
                {'end_date': 'The end date must be after the start date.'})

        if line and start and end:
            overlapping = ProductionOrder.objects.filter(
                production_line=line,
                start_date__lt=end,
                end_date__gt=start,
            ).exclude(status__in=['Completed', 'Cancelled'])
            if instance is not None:
                overlapping = overlapping.exclude(pk=instance.pk)
            if overlapping.exists():
                raise serializers.ValidationError({
                    'production_line': (
                        'This line already has an active order in the '
                        'selected period.'
                    )
                })

            days = max(
                1, math.ceil((end - start).total_seconds() / 86400))
            if line.capacity_limit and quantity > line.capacity_limit * days:
                raise serializers.ValidationError({
                    'quantity': (
                        f'The line can produce at most '
                        f'{line.capacity_limit * days} units in this period.'
                    )
                })

        if instance and instance.status in ('Completed', 'Cancelled'):
            new_status = attrs.get('status', instance.status)
            if new_status != instance.status:
                raise serializers.ValidationError({
                    'status': 'A closed order cannot change status.'})
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        order = super().create(validated_data)
        order.sync_stage_executions()
        order.recalculate_execution()
        return order

    def update(self, instance, validated_data):
        old_start = instance.start_date
        old_end = instance.end_date
        order = super().update(instance, validated_data)
        if order.start_date != old_start or order.end_date != old_end:
            order.shift_schedule(old_start, old_end)
            order.sync_stage_executions(reset_planned=True)
        order.recalculate_execution()
        return order


class ProductionOrderListSerializer(ProductionOrderSerializer):
    """Light payload for GET /api/production-orders/.

    Drops the nested stage executions and work-order id array (the table only
    shows the counters and the progress bar); the detail view keeps them.
    """

    class Meta(ProductionOrderSerializer.Meta):
        fields = [field for field in ProductionOrderSerializer.Meta.fields
                  if field not in ('work_orders', 'stage_executions')]


class ReschedulingSerializer(serializers.ModelSerializer):
    production_order = serializers.PrimaryKeyRelatedField(
        queryset=ProductionOrder.objects.all())
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True)

    class Meta:
        model = Rescheduling
        fields = [
            'id',
            'production_order',
            'new_start_time',
            'new_end_time',
            'reason_for_rescheduling',
            'reason_for_rescheduling_ar',
            'notes',
            'notes_ar',
            'created_by',
            'created_by_name',
            'created_at',
        ]
        read_only_fields = ['created_by', 'created_at']

    def validate(self, attrs):
        start = attrs.get('new_start_time')
        end = attrs.get('new_end_time')
        if start and end and end <= start:
            raise serializers.ValidationError({
                'new_end_time': 'The end time must be after the start time.',
            })
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user

        order = validated_data['production_order']
        start = validated_data['new_start_time']
        end = validated_data['new_end_time']

        # Move the order through the same capacity/overlap rules the order
        # screen enforces, then carry the new end date to the open work orders
        # so both boards stay in sync.
        order_serializer = ProductionOrderSerializer(
            order,
            data={'start_date': start, 'end_date': end},
            partial=True,
            context=self.context,
        )
        order_serializer.is_valid(raise_exception=True)
        order_serializer.save()

        order.work_orders.exclude(
            status__in=['Completed', 'Cancelled'],
        ).update(due_date=end)
        return super().create(validated_data)


class ProductionLogSerializer(serializers.ModelSerializer):
    shift_name = serializers.CharField(source='shift.name', read_only=True)
    shift_name_ar = serializers.CharField(
        source='shift.name_ar', read_only=True)
    production_line_name = serializers.CharField(
        source='production_line.line_name', read_only=True)
    production_line_name_ar = serializers.CharField(
        source='production_line.line_name_ar', read_only=True)
    production_order_name = serializers.CharField(
        source='production_order.order_name', read_only=True)
    production_order_number = serializers.CharField(
        source='production_order.order_number', read_only=True)
    work_order_number = serializers.CharField(
        source='work_order.number', read_only=True)
    stage_name = serializers.CharField(
        source='stage_execution.stage_name', read_only=True)
    operator_name = serializers.CharField(
        source='operator.full_name', read_only=True)
    quantity_total = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProductionLog
        fields = [
            'id',
            'date',
            'shift',
            'shift_name',
            'shift_name_ar',
            'production_line',
            'production_line_name',
            'production_line_name_ar',
            'production_order',
            'production_order_name',
            'production_order_number',
            'work_order',
            'work_order_number',
            'stage_execution',
            'stage_name',
            'operator',
            'operator_name',
            'quantity_good',
            'quantity_scrapped',
            'quantity_reworked',
            'quantity_total',
            'notes',
            'notes_ar',
            'created_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']

    def validate(self, attrs):
        instance = self.instance
        order = attrs.get(
            'production_order',
            getattr(instance, 'production_order', None),
        )
        work_order = attrs.get(
            'work_order', getattr(instance, 'work_order', None))
        stage = attrs.get(
            'stage_execution', getattr(instance, 'stage_execution', None))

        if work_order and work_order.production_order_id:
            if order and work_order.production_order_id != order.pk:
                raise serializers.ValidationError({
                    'work_order': 'This work order belongs to another order.'})
            if not order:
                attrs['production_order'] = work_order.production_order

        if stage and order and stage.production_order_id != order.pk:
            raise serializers.ValidationError({
                'stage_execution': 'This stage belongs to another order.'})

        if not attrs.get('quantity_good') and not attrs.get(
                'quantity_scrapped') and not attrs.get('quantity_reworked'):
            if instance is None or not any([
                instance.quantity_good,
                instance.quantity_scrapped,
                instance.quantity_reworked,
            ]):
                raise serializers.ValidationError({
                    'quantity_good': 'Record at least one quantity.'})
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data.setdefault('created_by', request.user)
            validated_data.setdefault('operator', request.user)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        return super().update(instance, validated_data)


class DowntimeEventSerializer(serializers.ModelSerializer):
    production_line_name = serializers.CharField(
        source='production_line.line_name', read_only=True)
    production_line_name_ar = serializers.CharField(
        source='production_line.line_name_ar', read_only=True)
    production_order_number = serializers.CharField(
        source='production_order.order_number', read_only=True)
    work_order_number = serializers.CharField(
        source='work_order.number', read_only=True)
    reason_label = serializers.CharField(
        source='get_reason_display', read_only=True)
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True)
    duration_hours = serializers.FloatField(read_only=True)

    class Meta:
        model = DowntimeEvent
        fields = [
            'id',
            'production_line',
            'production_line_name',
            'production_line_name_ar',
            'production_order',
            'production_order_number',
            'work_order',
            'work_order_number',
            'stage_execution',
            'started_at',
            'ended_at',
            'duration_minutes',
            'duration_hours',
            'reason',
            'reason_label',
            'notes',
            'notes_ar',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'duration_minutes', 'created_by', 'created_at', 'updated_at']

    def validate(self, attrs):
        started = attrs.get(
            'started_at', getattr(self.instance, 'started_at', None))
        ended = attrs.get(
            'ended_at', getattr(self.instance, 'ended_at', None))
        if started and ended and ended <= started:
            raise serializers.ValidationError(
                {'ended_at': 'The end time must be after the start time.'})
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)
