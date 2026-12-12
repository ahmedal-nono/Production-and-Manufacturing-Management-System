from django.utils import timezone
from rest_framework import serializers

from administration.models import User
from workcentre.models import WorkCenter
from workflow.models import ProductionLine, ProductionOrder, ProductionOrderStage
from .models import JobCard, WorkInstruction, WorkOrder


class WorkInstructionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkInstruction
        fields = [
            'id', 'title', 'title_ar', 'task_steps', 'task_steps_ar',
            'tools_required', 'tools_required_ar', 'materials_required',
            'materials_required_ar', 'step_description',
            'step_description_ar', 'status',
        ]


class WorkOrderSummarySerializer(serializers.ModelSerializer):
    """Compact work order embedded in job card responses."""

    production_line_name = serializers.CharField(
        source='production_line.line_name', read_only=True)
    production_line_name_ar = serializers.CharField(
        source='production_line.line_name_ar', read_only=True)

    class Meta:
        model = WorkOrder
        fields = [
            'id', 'number', 'name', 'name_ar', 'quantity_required',
            'quantity_completed', 'quantity_scrapped', 'due_date', 'priority',
            'status', 'work_instruction', 'production_line',
            'production_line_name', 'production_line_name_ar',
            'production_order', 'assigned_supervisor',
        ]


class WorkOrderSerializer(serializers.ModelSerializer):
    work_instruction = serializers.PrimaryKeyRelatedField(
        queryset=WorkInstruction.objects.all())
    production_line = serializers.PrimaryKeyRelatedField(
        queryset=ProductionLine.objects.all(), required=False, allow_null=True)
    production_order = serializers.PrimaryKeyRelatedField(
        queryset=ProductionOrder.objects.all(),
        required=False,
        allow_null=True,
    )
    assigned_supervisor = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), required=False, allow_null=True)
    assigned_supervisor_name = serializers.CharField(
        source='assigned_supervisor.full_name', read_only=True)
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True)
    progress_percent = serializers.IntegerField(read_only=True)
    job_cards_count = serializers.SerializerMethodField()
    completed_job_cards = serializers.SerializerMethodField()

    class Meta:
        model = WorkOrder
        fields = [
            'id', 'number', 'name', 'name_ar', 'quantity_required',
            'quantity_completed', 'quantity_scrapped', 'quantity_reworked',
            'due_date', 'priority', 'status', 'work_instruction',
            'production_line', 'production_order', 'assigned_supervisor',
            'assigned_supervisor_name', 'notes', 'notes_ar', 'released_at',
            'started_at', 'completed_at', 'created_by', 'created_by_name',
            'created_at', 'updated_at', 'progress_percent',
            'job_cards_count', 'completed_job_cards',
        ]
        read_only_fields = [
            'number', 'quantity_completed', 'quantity_scrapped',
            'quantity_reworked', 'released_at', 'started_at', 'completed_at',
            'created_by', 'created_at', 'updated_at',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_supervisor'].queryset = User.objects.filter(
            role__name__in=['supervisor', 'production_manager'])

    def get_job_cards_count(self, obj):
        # len() uses the prefetched list instead of a second COUNT query.
        return len(obj.job_cards.all())

    def get_completed_job_cards(self, obj):
        return sum(1 for card in obj.job_cards.all()
                   if card.status == 'Completed')

    def validate(self, attrs):
        instance = self.instance
        status = attrs.get('status', getattr(instance, 'status', None))
        order = attrs.get(
            'production_order',
            getattr(instance, 'production_order', None),
        )
        line = attrs.get(
            'production_line', getattr(instance, 'production_line', None))
        if order and not line:
            attrs['production_line'] = order.production_line
        if order and line and line.pk != order.production_line_id:
            raise serializers.ValidationError({
                'production_line': 'The work order line must match its '
                                   'production order.',
            })

        if instance and instance.status in ('Completed', 'Cancelled'):
            if status != instance.status:
                raise serializers.ValidationError({
                    'status': 'A closed work order cannot change status.'})

        if status == 'Completed' and instance is not None:
            unfinished = instance.job_cards.exclude(
                status__in=['Completed', 'Cancelled'])
            if unfinished.exists():
                raise serializers.ValidationError({
                    'status': 'Finish or cancel every job card before '
                              'completing the work order.',
                })

        if status == 'Cancelled' and instance is not None:
            if instance.production_logs.exists():
                raise serializers.ValidationError({
                    'status': 'A work order with recorded output cannot be '
                              'cancelled; close it as completed instead.',
                })
        return attrs

    def _create_job_cards(self, work_order):
        order = work_order.production_order
        cards = []

        if order is not None:
            stages = list(
                order.stage_executions.select_related('stage')
                .order_by('sequence', 'id')
            )
            for index, execution in enumerate(stages, start=1):
                cards.append(JobCard(
                    work_order=work_order,
                    sequence=index,
                    task_name=execution.stage_name,
                    task_name_ar=execution.stage_name_ar or '',
                    required_tools=work_order.work_instruction.tools_required,
                    required_tools_ar=(
                        work_order.work_instruction.tools_required_ar),
                    required_materials=(
                        work_order.work_instruction.materials_required),
                    required_materials_ar=(
                        work_order.work_instruction.materials_required_ar),
                    status='Not Started',
                    assigned_to=execution.assigned_work_center,
                    planned_start=execution.planned_start,
                    planned_end=execution.planned_end,
                ))
            if cards:
                JobCard.objects.bulk_create(cards)
                return len(cards)

        instruction = work_order.work_instruction
        assigned_to = None
        if work_order.production_line_id:
            assigned_to = work_order.production_line.work_centers.first()

        tasks = [
            task.strip()
            for task in (instruction.task_steps or '').split('\n')
            if task.strip()
        ]
        for index, task in enumerate(tasks, start=1):
            cards.append(JobCard(
                work_order=work_order,
                sequence=index,
                task_name=task,
                task_name_ar=task,
                required_tools=instruction.tools_required,
                required_tools_ar=instruction.tools_required_ar,
                required_materials=instruction.materials_required,
                required_materials_ar=instruction.materials_required_ar,
                status='Not Started',
                assigned_to=assigned_to,
            ))
        if cards:
            JobCard.objects.bulk_create(cards)
        return len(cards)

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data.setdefault('created_by', request.user)
        work_order = super().create(validated_data)
        self._create_job_cards(work_order)
        return work_order


class JobCardSerializer(serializers.ModelSerializer):
    work_order = WorkOrderSummarySerializer(read_only=True)
    work_order_id = serializers.PrimaryKeyRelatedField(
        queryset=WorkOrder.objects.all(),
        source='work_order',
        write_only=True,
        required=False,
    )
    assigned_to_name = serializers.CharField(
        source='assigned_to.name', read_only=True)
    assigned_to_name_ar = serializers.CharField(
        source='assigned_to.name_ar', read_only=True)
    operator_name = serializers.CharField(
        source='operator.full_name', read_only=True)
    duration_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = JobCard
        fields = [
            'id', 'work_order', 'work_order_id', 'sequence', 'task_name',
            'task_name_ar', 'required_tools', 'required_tools_ar',
            'required_materials', 'required_materials_ar', 'status',
            'assigned_to', 'assigned_to_name', 'assigned_to_name_ar',
            'operator', 'operator_name', 'planned_start', 'planned_end',
            'actual_start', 'actual_end', 'quantity_completed',
            'quantity_scrapped', 'duration_minutes', 'notes', 'notes_ar',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['actual_start', 'actual_end', 'created_at',
                            'updated_at']

    def validate(self, attrs):
        instance = self.instance
        status = attrs.get('status', getattr(instance, 'status', None))

        if instance and instance.status == 'Cancelled' and status != 'Cancelled':
            raise serializers.ValidationError({
                'status': 'A cancelled job card cannot be reopened.'})

        if status == 'Completed' and instance is not None:
            if instance.actual_start is None:
                raise serializers.ValidationError({
                    'status': 'Start the job card before completing it.'})

        completed = attrs.get(
            'quantity_completed',
            getattr(instance, 'quantity_completed', 0) or 0,
        )
        scrapped = attrs.get(
            'quantity_scrapped',
            getattr(instance, 'quantity_scrapped', 0) or 0,
        )
        if instance and instance.work_order_id:
            required = instance.work_order.quantity_required or 0
            if required and completed + scrapped > required:
                raise serializers.ValidationError({
                    'quantity_completed': 'Reported quantities exceed the '
                                          'work order quantity.',
                })
        return attrs

    def update(self, instance, validated_data):
        status = validated_data.get('status', instance.status)
        if status == 'In Progress' and instance.actual_start is None:
            validated_data['actual_start'] = timezone.now()
        if status == 'Completed' and instance.actual_end is None:
            validated_data['actual_end'] = timezone.now()
        if status in ('Not Started',):
            validated_data['actual_start'] = None
            validated_data['actual_end'] = None
        return super().update(instance, validated_data)


class JobCardWorkOrderSerializer(serializers.ModelSerializer):
    """Compact work order embedded in the job-card list (what the table shows)."""

    class Meta:
        model = WorkOrder
        fields = ['id', 'number', 'name', 'name_ar', 'priority', 'due_date',
                  'production_line']


class JobCardListSerializer(serializers.ModelSerializer):
    """Light payload for GET /api/job_cards/; the detail keeps every field."""

    work_order = JobCardWorkOrderSerializer(read_only=True)

    class Meta:
        model = JobCard
        fields = [
            'id', 'work_order', 'sequence', 'task_name', 'task_name_ar',
            'status', 'assigned_to', 'operator', 'planned_start',
            'planned_end', 'actual_start', 'actual_end',
            'quantity_completed', 'quantity_scrapped', 'updated_at',
        ]
