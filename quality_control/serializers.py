from django.utils import timezone
from rest_framework import serializers

from work_instructions.models import JobCard, WorkOrder
from .models import Inspection, InspectionChecklist, ReworkRequest


QUALITY_DECISION_ROLES = (
    'admin', 'quality_control_manager', 'quality_control_inspector')


def _role(user):
    return user.role.name if getattr(user, 'role', None) else None


class JobCardSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(
        source='assigned_to.name', read_only=True)
    operator_name = serializers.CharField(
        source='operator.full_name', read_only=True)

    class Meta:
        model = JobCard
        fields = [
            'id', 'task_name', 'task_name_ar', 'status', 'assigned_to',
            'assigned_to_name', 'operator', 'operator_name', 'actual_start',
            'actual_end', 'quantity_completed', 'quantity_scrapped',
        ]


class WorkOrderSerializer(serializers.ModelSerializer):
    production_line_name = serializers.SerializerMethodField()
    production_line_name_ar = serializers.SerializerMethodField()
    latest_decision = serializers.SerializerMethodField()

    class Meta:
        model = WorkOrder
        fields = [
            'id', 'number', 'name', 'name_ar', 'quantity_required',
            'quantity_completed', 'quantity_scrapped', 'due_date', 'priority',
            'status', 'production_line', 'production_line_name',
            'production_line_name_ar', 'latest_decision',
        ]

    def get_production_line_name(self, obj):
        return obj.production_line.line_name if obj.production_line else None

    def get_production_line_name_ar(self, obj):
        return obj.production_line.line_name_ar if obj.production_line else None

    def get_latest_decision(self, obj):
        inspections = getattr(obj, 'ordered_inspections', None)
        if inspections is not None:
            return inspections[0].final_decision if inspections else None
        inspection = obj.inspection_set.order_by('-updated_at').first()
        return inspection.final_decision if inspection else None


class WorkOrderDetailSerializer(serializers.ModelSerializer):
    production_line_name = serializers.SerializerMethodField()
    production_line_name_ar = serializers.SerializerMethodField()
    job_cards = JobCardSerializer(many=True, read_only=True)
    stage_executions = serializers.SerializerMethodField()

    class Meta:
        model = WorkOrder
        fields = [
            'id', 'number', 'name', 'name_ar', 'quantity_required',
            'quantity_completed', 'quantity_scrapped', 'due_date', 'priority',
            'status', 'production_line', 'production_line_name',
            'production_line_name_ar', 'job_cards', 'stage_executions',
        ]

    def get_production_line_name(self, obj):
        return obj.production_line.line_name if obj.production_line else None

    def get_production_line_name_ar(self, obj):
        return obj.production_line.line_name_ar if obj.production_line else None

    def get_stage_executions(self, obj):
        if not obj.production_order_id:
            return []
        return [
            {
                'id': stage.id,
                'stage_name': stage.stage_name,
                'stage_name_ar': stage.stage_name_ar,
                'status': stage.status,
                'sequence': stage.sequence,
                'quantity_out': stage.quantity_out,
                'quantity_scrapped': stage.quantity_scrapped,
            }
            for stage in obj.production_order.stage_executions.all()
        ]


class InspectionChecklistSerializer(serializers.ModelSerializer):
    job_card = JobCardSerializer(read_only=True)

    class Meta:
        model = InspectionChecklist
        fields = [
            'id', 'inspection', 'job_card', 'state', 'measured_value',
            'note', 'note_ar', 'photo',
        ]
        read_only_fields = ['id', 'inspection']
        extra_kwargs = {'photo': {'required': False}}


class InspectionSerializer(serializers.ModelSerializer):
    checklist_items = InspectionChecklistSerializer(many=True, read_only=True)
    work_order_name = serializers.CharField(
        source='work_order.name', read_only=True)
    work_order_name_ar = serializers.CharField(
        source='work_order.name_ar', read_only=True)
    work_order_number = serializers.CharField(
        source='work_order.number', read_only=True)
    stage_name = serializers.CharField(
        source='stage_execution.stage_name', read_only=True)
    checkpoint_name = serializers.CharField(
        source='checkpoint.checkpoint_name', read_only=True)
    inspector_name = serializers.CharField(
        source='inspector.full_name', read_only=True)
    approved_by_name = serializers.CharField(
        source='approved_by.full_name', read_only=True)
    production_line_name_ar = serializers.SerializerMethodField()

    class Meta:
        model = Inspection
        fields = [
            'id', 'work_order', 'work_order_name', 'work_order_name_ar',
            'work_order_number', 'stage_execution', 'stage_name',
            'checkpoint', 'checkpoint_name', 'defect_type', 'defect_type_ar',
            'severity', 'affected_component', 'affected_component_ar',
            'description', 'description_ar', 'inspected_quantity',
            'sample_size', 'defect_quantity', 'lot_number', 'ncr_number',
            'final_decision', 'source', 'machine', 'countersign_required',
            'inspector', 'inspector_name', 'approved_by',
            'approved_by_name', 'approved_at', 'created_at', 'updated_at',
            'production_line_name_ar', 'checklist_items',
        ]
        read_only_fields = [
            'ncr_number', 'source', 'machine', 'countersign_required',
            'inspector', 'approved_by', 'approved_at',
            'created_at', 'updated_at',
        ]

    def get_production_line_name_ar(self, obj):
        line = getattr(obj.work_order, 'production_line', None)
        return line.line_name_ar if line else None

    def validate(self, attrs):
        instance = self.instance
        decision = attrs.get(
            'final_decision',
            getattr(instance, 'final_decision', 'pending'),
        )
        sample = attrs.get(
            'sample_size', getattr(instance, 'sample_size', 0) or 0)
        inspected = attrs.get(
            'inspected_quantity',
            getattr(instance, 'inspected_quantity', 0) or 0,
        )
        defective = attrs.get(
            'defect_quantity',
            getattr(instance, 'defect_quantity', 0) or 0,
        )

        if sample and inspected and sample > inspected:
            raise serializers.ValidationError({
                'sample_size': 'The sample cannot exceed the inspected '
                               'quantity.',
            })
        if inspected and defective > inspected:
            raise serializers.ValidationError({
                'defect_quantity': 'Defective units cannot exceed the '
                                   'inspected quantity.',
            })

        if decision in ('approve', 'reject'):
            user = self.context.get('request').user \
                if self.context.get('request') else None
            if user is not None and _role(user) not in QUALITY_DECISION_ROLES:
                raise serializers.ValidationError({
                    'final_decision': 'Only quality staff can decide an '
                                      'inspection.',
                })

        if instance is None and decision == 'approve':
            raise serializers.ValidationError({
                'final_decision': 'Open the inspection first, complete its '
                                  'checklist, then record the approval.',
            })

        if decision == 'approve' and instance is not None:
            pending = instance.checklist_items.filter(state__isnull=True)
            if pending.exists():
                raise serializers.ValidationError({
                    'final_decision': 'Complete every checklist item before '
                                      'approving.',
                })
            if not instance.inspected_quantity and not inspected:
                raise serializers.ValidationError({
                    'inspected_quantity': 'Record the inspected quantity '
                                          'before approving.',
                })

        # A machine may create a quality record, never approve it: a quality
        # manager (or an admin) must countersign machine-sourced approvals.
        if (instance is not None and instance.source == 'machine'
                and instance.countersign_required):
            final = attrs.get('final_decision', instance.final_decision)
            if final == 'approve':
                user = self.context.get('request').user
                role = getattr(getattr(user, 'role', None), 'name', None)
                if not (getattr(user, 'is_superuser', False)
                        or role in ('admin', 'quality_control_manager')):
                    raise serializers.ValidationError({
                        'final_decision': 'A machine-sourced inspection needs '
                                          'a quality manager countersign.',
                    })
        return attrs

    def _apply_decision_metadata(self, inspection):
        user = self.context.get('request').user \
            if self.context.get('request') else None
        if inspection.final_decision == 'approve':
            # `Inspection.save()` already stamps `approved_at`; the approver is
            # recorded here because the model has no request context.
            if inspection.approved_at is None:
                inspection.approved_at = timezone.now()
            if inspection.approved_by_id is None and user is not None \
                    and user.is_authenticated:
                inspection.approved_by = user
        if inspection.final_decision == 'pending':
            inspection.approved_at = None
            inspection.approved_by = None

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data.setdefault('inspector', request.user)
        inspection = super().create(validated_data)
        job_cards = JobCard.objects.filter(
            work_order=inspection.work_order)
        InspectionChecklist.objects.bulk_create([
            InspectionChecklist(inspection=inspection, job_card=job_card)
            for job_card in job_cards
        ])
        self._apply_decision_metadata(inspection)
        inspection.save(update_fields=['approved_by', 'approved_at'])
        if inspection.final_decision == 'rework':
            ReworkRequest.objects.get_or_create(
                inspection=inspection,
                defaults={
                    'status': 'pending',
                    'quantity': inspection.defect_quantity,
                },
            )
        return inspection

    def update(self, instance, validated_data):
        inspection = super().update(instance, validated_data)
        self._apply_decision_metadata(inspection)
        inspection.save(update_fields=['approved_by', 'approved_at'])
        if inspection.final_decision == 'rework':
            ReworkRequest.objects.get_or_create(
                inspection=inspection,
                defaults={
                    'status': 'pending',
                    'quantity': inspection.defect_quantity,
                },
            )
        return inspection


class InspectionListSerializer(serializers.ModelSerializer):
    """Light payload for GET /api/inspections/ (no nested checklist items)."""

    work_order_number = serializers.CharField(
        source='work_order.number', read_only=True)
    stage_name = serializers.CharField(
        source='stage_execution.stage_name', read_only=True)
    checkpoint_name = serializers.CharField(
        source='checkpoint.checkpoint_name', read_only=True)
    inspector_name = serializers.CharField(
        source='inspector.full_name', read_only=True)
    production_line_name_ar = serializers.SerializerMethodField()

    class Meta:
        model = Inspection
        fields = [
            'id', 'work_order', 'work_order_number', 'stage_execution',
            'stage_name', 'checkpoint', 'checkpoint_name', 'defect_type',
            'defect_type_ar', 'severity', 'inspected_quantity', 'sample_size',
            'defect_quantity', 'lot_number', 'ncr_number', 'final_decision',
            'inspector', 'inspector_name', 'approved_at',
            'production_line_name_ar', 'created_at', 'updated_at',
        ]

    def get_production_line_name_ar(self, obj):
        line = getattr(obj.work_order, 'production_line', None)
        return line.line_name_ar if line else None


class ReworkRequestSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(
        source='inspection.work_order.name', read_only=True)
    product_name_ar = serializers.CharField(
        source='inspection.work_order.name_ar', read_only=True)
    workorder_id = serializers.IntegerField(
        source='inspection.work_order.id', read_only=True)
    work_order_number = serializers.CharField(
        source='inspection.work_order.number', read_only=True)
    defect_type = serializers.CharField(
        source='inspection.defect_type', read_only=True)
    defect_type_ar = serializers.CharField(
        source='inspection.defect_type_ar', read_only=True)
    severity = serializers.CharField(
        source='inspection.severity', read_only=True)
    affected_component = serializers.CharField(
        source='inspection.affected_component', read_only=True)
    affected_component_ar = serializers.CharField(
        source='inspection.affected_component_ar', read_only=True)
    description = serializers.CharField(
        source='inspection.description', read_only=True)
    description_ar = serializers.CharField(
        source='inspection.description_ar', read_only=True)
    assigned_to_name = serializers.CharField(
        source='assigned_to.full_name', read_only=True)
    completed_by_name = serializers.CharField(
        source='completed_by.full_name', read_only=True)
    photos = serializers.SerializerMethodField()

    def get_photos(self, obj):
        return [item.photo.url
                for item in obj.inspection.checklist_items.all()
                if item.photo]

    class Meta:
        model = ReworkRequest
        fields = [
            'id', 'status', 'product_name', 'product_name_ar',
            'workorder_id', 'work_order_number', 'defect_type',
            'defect_type_ar', 'severity', 'affected_component',
            'affected_component_ar', 'description', 'description_ar',
            'assigned_to', 'assigned_to_name', 'due_date', 'quantity',
            'completed_by', 'completed_by_name', 'completed_at',
            'notes', 'notes_ar', 'photos', 'created_at', 'updated_at',
        ]
        read_only_fields = ['completed_by', 'completed_at', 'created_at',
                            'updated_at']

    def validate(self, attrs):
        instance = self.instance
        user = self.context.get('request').user \
            if self.context.get('request') else None
        role = _role(user) if user is not None else None

        if instance is not None and 'assigned_to' in attrs and \
                role not in ('admin', 'quality_control_manager',
                             'quality_control_inspector',
                             'production_manager'):
            raise serializers.ValidationError({
                'assigned_to': 'Only supervisors or quality staff can '
                               'assign rework.',
            })

        status_value = attrs.get(
            'status', getattr(instance, 'status', 'pending'))
        if instance is not None and role == 'operator':
            if instance.assigned_to_id and instance.assigned_to_id != user.id:
                raise serializers.ValidationError({
                    'status': 'This rework is assigned to another operator.',
                })
            if status_value == 'completed':
                attrs['completed_by'] = user
        if status_value in ('completed', 'approved') and instance is not None:
            attrs['completed_at'] = timezone.now()
        return attrs
