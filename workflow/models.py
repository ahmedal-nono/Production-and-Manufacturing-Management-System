import math
from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from workcentre.models import WorkCenter


class InspectionCheckpoint(models.Model):
    checkpoint_name = models.CharField(max_length=255)
    inspection_criteria = models.TextField()
    tools_equipment_required = models.TextField()
    checkpoint_name_ar = models.TextField(blank=True, default='')
    inspection_criteria_ar = models.TextField(blank=True, default='')
    tools_equipment_required_ar = models.TextField(blank=True, default='')

    def __str__(self):
        return self.checkpoint_name


class Stage(models.Model):
    """A step in a product's routing (workflow)."""

    name = models.CharField(max_length=255)
    description = models.TextField()
    name_ar = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    assigned_work_center = models.ForeignKey(
        WorkCenter, on_delete=models.SET_NULL, null=True, blank=True)
    machine = models.ForeignKey(
        'workcentre.Machine', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='stages')
    work_order = models.CharField(max_length=255, blank=True)
    duration = models.IntegerField(help_text="Duration in minutes")
    workflow = models.ForeignKey(
        'Workflow', on_delete=models.CASCADE, related_name='stages')
    inspection_checkpoints = models.ManyToManyField(
        InspectionCheckpoint, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['workflow', 'duration']),
        ]

    def __str__(self):
        return self.name


class Workflow(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    name_ar = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    product = models.ForeignKey(
        'Product', on_delete=models.CASCADE, related_name='workflows')
    assigned_work_center = models.ForeignKey(
        WorkCenter, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    sku = models.CharField(max_length=50, blank=True)
    category = models.CharField(
        max_length=100,
        choices=[
            ('Electronics', 'Electronics'),
            ('Furniture', 'Furniture'),
            ('Automotive', 'Automotive'),
            ('Clothing', 'Clothing'),
            ('Food', 'Food'),
            ('Other', 'Other'),
        ],
        default='Other',
    )
    specifications = models.TextField()
    specifications_ar = models.TextField(blank=True, default='')
    bom = models.ForeignKey('BOM', on_delete=models.CASCADE, null=True)
    workflow = models.ForeignKey(
        Workflow, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='products')

    def __str__(self):
        return self.name


class BOM(models.Model):
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    product_code = models.CharField(max_length=50)
    version = models.CharField(max_length=50)
    status = models.CharField(
        max_length=20,
        choices=[('Approved', 'Approved'), ('Draft', 'Draft')],
        default='Draft',
    )
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['product_code']),
        ]

    def __str__(self):
        return self.name


class Component(models.Model):
    bom = models.ForeignKey(
        BOM, related_name='components', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    part_number = models.CharField(max_length=50)
    quantity = models.PositiveIntegerField()
    unit = models.CharField(max_length=20)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    # Optional link to the stocked material so the BOM can explode into
    # inventory requirements for a production order.
    material = models.ForeignKey(
        'inventory.Material', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='bom_components')

    def __str__(self):
        return self.name


class ProductionLine(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]

    line_name = models.CharField(max_length=255)
    line_name_ar = models.TextField(blank=True, default='')
    capacity_limit = models.PositiveIntegerField(
        help_text='Rated output in units per day')
    oee_target = models.IntegerField(help_text='OEE target as a percentage')
    # Used to calculate performance in OEE. Zero means "not configured".
    units_per_hour = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='Active')
    maintenance_schedule = models.CharField(max_length=50)
    maintenance_schedule_ar = models.CharField(
        max_length=255, blank=True, default='')
    preferred_shift = models.CharField(max_length=50)
    preferred_shift_ar = models.CharField(
        max_length=255, blank=True, default='')
    work_centers = models.ManyToManyField(WorkCenter)

    def __str__(self):
        return self.line_name

    @property
    def daily_capacity(self):
        return self.capacity_limit


class Shift(models.Model):
    """A plant shift definition shared by planning and execution."""

    name = models.CharField(max_length=50, unique=True)
    name_ar = models.CharField(max_length=50, blank=True, default='')
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    sequence = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sequence', 'start_time']

    def __str__(self):
        return self.name

    @property
    def duration_minutes(self):
        start = self.start_time.hour * 60 + self.start_time.minute
        end = self.end_time.hour * 60 + self.end_time.minute
        minutes = end - start
        if minutes <= 0:
            minutes += 24 * 60
        return minutes


class ProductionOrder(models.Model):
    ORDER_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('In Progress', 'In Progress'),
        ('On Hold', 'On Hold'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    PRIORITY_CHOICES = [
        ('Urgent', 'Urgent'),
        ('High', 'High'),
        ('Medium', 'Medium'),
        ('Low', 'Low'),
    ]

    order_number = models.CharField(
        max_length=32, unique=True, null=True, blank=True)
    order_name = models.CharField(max_length=255)
    order_name_ar = models.TextField(blank=True, default='')
    priority = models.CharField(
        max_length=20, choices=PRIORITY_CHOICES, default='Medium')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    quantity_produced = models.PositiveIntegerField(default=0)
    quantity_scrapped = models.PositiveIntegerField(default=0)
    quantity_reworked = models.PositiveIntegerField(default=0)
    production_line = models.ForeignKey(
        ProductionLine, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=20, choices=ORDER_STATUS_CHOICES, default='Pending')
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='production_orders')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=['status', '-start_date']),
            models.Index(fields=['production_line', 'status']),
            models.Index(fields=['order_number']),
        ]

    def __str__(self):
        return self.order_number or self.order_name

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        if not self.order_number:
            stamp = timezone.localtime().strftime('%Y%m%d')
            self.order_number = f'PO-{stamp}-{uuid4().hex[:5].upper()}'
        super().save(*args, **kwargs)

    @property
    def progress_percent(self):
        stages = list(self.stage_executions.all())
        if stages:
            completed = sum(1 for stage in stages if stage.status == 'Completed')
            return round(completed * 100 / len(stages))
        if self.quantity:
            return min(100, round(self.quantity_produced * 100 / self.quantity))
        return 0

    def sync_stage_executions(self, reset_planned=False):
        """Create (or refresh) one execution row per routing stage."""
        workflow = getattr(self.product, 'workflow', None)
        if workflow is None:
            return []
        stages = list(workflow.stages.order_by('id'))
        if not stages:
            return []

        available_minutes = max(
            (self.end_date - self.start_date).total_seconds() / 60, 1)
        total_routing = sum(max(stage.duration or 0, 1) for stage in stages)
        scale = available_minutes / total_routing if total_routing else 1

        created = []
        cursor = self.start_date
        for index, stage in enumerate(stages, start=1):
            duration = max(stage.duration or 0, 1) * scale
            planned_end = cursor + timedelta(minutes=duration)
            execution, was_created = ProductionOrderStage.objects.get_or_create(
                production_order=self,
                stage=stage,
                defaults={
                    'stage_name': stage.name,
                    'stage_name_ar': stage.name_ar,
                    'sequence': index,
                    'planned_start': cursor,
                    'planned_end': planned_end,
                    'assigned_work_center': stage.assigned_work_center,
                },
            )
            if was_created:
                created.append(execution)
            elif reset_planned:
                execution.stage_name = stage.name
                execution.stage_name_ar = stage.name_ar
                execution.sequence = index
                execution.planned_start = cursor
                execution.planned_end = planned_end
                execution.assigned_work_center = stage.assigned_work_center
                execution.save(update_fields=[
                    'stage_name', 'stage_name_ar', 'sequence',
                    'planned_start', 'planned_end', 'assigned_work_center',
                ])
            cursor = planned_end
        return created

    def shift_schedule(self, old_start, old_end):
        """Move the execution plan and linked work orders with the order."""
        start_delta = self.start_date - old_start
        end_delta = self.end_date - old_end

        for execution in self.stage_executions.all():
            if execution.planned_start:
                execution.planned_start += start_delta
            if execution.planned_end:
                execution.planned_end += end_delta
            execution.save(update_fields=['planned_start', 'planned_end'])

        for order in self.work_orders.exclude(
                status__in=['Completed', 'Cancelled']):
            if order.due_date:
                order.due_date += end_delta
                order.save(update_fields=['due_date'])

    def recalculate_execution(self, save=True):
        """Roll shift logs and stage progress into the order header."""
        if self.status == 'Cancelled':
            return

        logs = list(self.production_logs.all())
        produced = sum(log.quantity_good for log in logs)
        scrapped = sum(log.quantity_scrapped for log in logs)
        reworked = sum(log.quantity_reworked for log in logs)
        stages = list(self.stage_executions.all())

        changed = []
        if produced != self.quantity_produced:
            self.quantity_produced = produced
            changed.append('quantity_produced')
        if scrapped != self.quantity_scrapped:
            self.quantity_scrapped = scrapped
            changed.append('quantity_scrapped')
        if reworked != self.quantity_reworked:
            self.quantity_reworked = reworked
            changed.append('quantity_reworked')

        if self.status != 'On Hold':
            if stages and all(stage.status == 'Completed' for stage in stages):
                if self.status != 'Completed':
                    self.status = 'Completed'
                    self.actual_end = self.actual_end or timezone.now()
                    changed.extend(['status', 'actual_end'])
            elif stages and any(
                    stage.status in ('In Progress', 'Completed')
                    for stage in stages):
                if self.status == 'Pending':
                    self.status = 'In Progress'
                    self.actual_start = self.actual_start or timezone.now()
                    changed.extend(['status', 'actual_start'])
            elif logs and self.status == 'Pending':
                self.status = 'In Progress'
                self.actual_start = self.actual_start or timezone.now()
                changed.extend(['status', 'actual_start'])

        self.updated_at = timezone.now()
        changed.append('updated_at')
        if save:
            super().save(update_fields=list(dict.fromkeys(changed)))
        return self.status


class ProductionOrderStage(models.Model):
    """Execution state for one routing stage of a production order."""

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('In Progress', 'In Progress'),
        ('On Hold', 'On Hold'),
        ('Awaiting Approval', 'Awaiting Approval'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    production_order = models.ForeignKey(
        ProductionOrder, on_delete=models.CASCADE,
        related_name='stage_executions')
    stage = models.ForeignKey(
        Stage, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='executions')
    stage_name = models.CharField(max_length=255)
    stage_name_ar = models.TextField(blank=True, default='')
    sequence = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='Pending')
    planned_start = models.DateTimeField(null=True, blank=True)
    planned_end = models.DateTimeField(null=True, blank=True)
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    quantity_in = models.PositiveIntegerField(default=0)
    quantity_out = models.PositiveIntegerField(default=0)
    quantity_scrapped = models.PositiveIntegerField(default=0)
    quantity_reworked = models.PositiveIntegerField(default=0)
    assigned_work_center = models.ForeignKey(
        WorkCenter, on_delete=models.SET_NULL, null=True, blank=True)
    machine = models.ForeignKey(
        'workcentre.Machine', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='stage_executions')
    approval_required = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='approved_stages')
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_quantity = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['sequence', 'id']
        unique_together = [('production_order', 'stage')]
        indexes = [
            models.Index(fields=['production_order', 'sequence']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.production_order.order_name} - {self.stage_name}'

    def save(self, *args, **kwargs):
        if self.status == 'In Progress' and self.actual_start is None:
            self.actual_start = timezone.now()
        if self.status == 'Completed' and self.actual_end is None:
            self.actual_end = timezone.now()
        super().save(*args, **kwargs)

    def refresh_from_logs(self, save=True):
        logs = list(self.production_logs.all())
        if not logs:
            return
        self.quantity_out = sum(log.quantity_good for log in logs)
        self.quantity_scrapped = sum(log.quantity_scrapped for log in logs)
        self.quantity_reworked = sum(log.quantity_reworked for log in logs)
        if self.status == 'Pending':
            self.status = 'In Progress'
            self.actual_start = self.actual_start or timezone.now()
        if save:
            self.save(update_fields=[
                'quantity_out', 'quantity_scrapped', 'quantity_reworked',
                'status', 'actual_start',
            ])

    def start_from_machine(self, machine, at=None):
        """Start a pending stage from a machine event (L3)."""
        at = at or timezone.now()
        if self.status == 'In Progress':
            if self.machine_id == machine.id:
                return False
            raise ValueError('the stage is already running')
        if self.status != 'Pending':
            raise ValueError(f'a {self.status} stage cannot be started')
        self.status = 'In Progress'
        self.actual_start = self.actual_start or at
        self.machine = machine
        self.approval_required = bool(machine.supervisor_approval_required)
        self.save(update_fields=[
            'status', 'actual_start', 'machine', 'approval_required'])
        self.production_order.recalculate_execution()
        return True

    def mark_awaiting_approval(self, require_approval=True, at=None):
        """Close a machine-driven stage, with or without a supervisor step."""
        at = at or timezone.now()
        if self.status != 'In Progress':
            return False
        if require_approval:
            self.status = 'Awaiting Approval'
            self.approval_required = True
            self.save(update_fields=['status', 'approval_required'])
        else:
            self.status = 'Completed'
            self.actual_end = self.actual_end or at
            self.save(update_fields=['status', 'actual_end'])
            self.production_order.recalculate_execution()
        return True

    def approve(self, user, at=None):
        """Supervisor approval of a stage waiting for it."""
        at = at or timezone.now()
        if self.status != 'Awaiting Approval':
            return False
        self.status = 'Completed'
        self.actual_end = self.actual_end or at
        self.approved_by = user
        self.approved_at = at
        self.approved_quantity = self.quantity_out
        self.save(update_fields=[
            'status', 'actual_end', 'approved_by', 'approved_at',
            'approved_quantity'])
        self.production_order.recalculate_execution()
        return True


class Rescheduling(models.Model):
    production_order = models.ForeignKey(
        ProductionOrder, on_delete=models.CASCADE)
    new_start_time = models.DateTimeField()
    new_end_time = models.DateTimeField()
    reason_for_rescheduling = models.CharField(max_length=255)
    reason_for_rescheduling_ar = models.TextField(blank=True, default='')
    notes = models.TextField()
    notes_ar = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='reschedulings')
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Rescheduling for {self.production_order.order_name}"


class ProductionLog(models.Model):
    """Actual output recorded by a shift on a line."""

    date = models.DateField()
    shift = models.ForeignKey(
        Shift, on_delete=models.PROTECT, related_name='production_logs')
    production_line = models.ForeignKey(
        ProductionLine, on_delete=models.CASCADE,
        related_name='production_logs')
    production_order = models.ForeignKey(
        ProductionOrder, on_delete=models.CASCADE, null=True, blank=True,
        related_name='production_logs')
    work_order = models.ForeignKey(
        'work_instructions.WorkOrder', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='production_logs')
    stage_execution = models.ForeignKey(
        ProductionOrderStage, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='production_logs')
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='production_logs')
    source = models.CharField(
        max_length=10,
        choices=[('manual', 'Manual'), ('machine', 'Machine')],
        default='manual')
    machine = models.ForeignKey(
        'workcentre.Machine', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='production_logs')
    quantity_good = models.PositiveIntegerField(default=0)
    quantity_scrapped = models.PositiveIntegerField(default=0)
    quantity_reworked = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='created_production_logs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['date', 'shift']),
            models.Index(fields=['production_line', 'date']),
            models.Index(fields=['production_order', 'date']),
        ]

    def __str__(self):
        return f'{self.date} {self.shift} - {self.quantity_good} good'

    @property
    def quantity_total(self):
        return self.quantity_good + self.quantity_scrapped + self.quantity_reworked

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.stage_execution_id:
            self.stage_execution.refresh_from_logs()
        if self.production_order_id:
            self.production_order.recalculate_execution()
        if self.work_order_id:
            self.work_order.recalculate_from_logs()

    def delete(self, *args, **kwargs):
        order = self.production_order
        work_order = self.work_order
        stage = self.stage_execution
        super().delete(*args, **kwargs)
        if stage:
            stage.refresh_from_logs()
        if order:
            order.recalculate_execution()
        if work_order:
            work_order.recalculate_from_logs()


class DowntimeEvent(models.Model):
    """Unplanned or planned stop, used to calculate availability."""

    REASON_CHOICES = [
        ('breakdown', 'Breakdown'),
        ('setup', 'Setup / Changeover'),
        ('material_shortage', 'Material shortage'),
        ('quality', 'Quality stop'),
        ('operator', 'No operator'),
        ('planned_maintenance', 'Planned maintenance'),
        ('utility', 'Utility / power'),
        ('other', 'Other'),
    ]

    production_line = models.ForeignKey(
        ProductionLine, on_delete=models.CASCADE,
        related_name='downtime_events')
    production_order = models.ForeignKey(
        ProductionOrder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='downtime_events')
    work_order = models.ForeignKey(
        'work_instructions.WorkOrder', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='downtime_events')
    stage_execution = models.ForeignKey(
        ProductionOrderStage, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='downtime_events')
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)
    reason = models.CharField(max_length=32, choices=REASON_CHOICES)
    source = models.CharField(
        max_length=10,
        choices=[('manual', 'Manual'), ('machine', 'Machine')],
        default='manual')
    machine = models.ForeignKey(
        'workcentre.Machine', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='downtime_events')
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='downtime_events')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['production_line', '-started_at']),
            models.Index(fields=['reason', '-started_at']),
        ]

    def __str__(self):
        return f'{self.get_reason_display()} - {self.duration_minutes} min'

    def save(self, *args, **kwargs):
        if self.ended_at:
            seconds = (self.ended_at - self.started_at).total_seconds()
            self.duration_minutes = max(0, round(seconds / 60))
        if self.stage_execution_id and not self.production_order_id:
            self.production_order_id = self.stage_execution.production_order_id
        super().save(*args, **kwargs)

    @property
    def duration_hours(self):
        return round(self.duration_minutes / 60, 2)


def shift_minutes(shift):
    """Return the length of a shift in minutes, supporting overnight shifts."""
    start = shift.start_time.hour * 60 + shift.start_time.minute
    end = shift.end_time.hour * 60 + shift.end_time.minute
    minutes = end - start
    if minutes <= 0:
        minutes += 24 * 60
    return minutes


def production_days(start, end):
    return max(1, math.ceil((end - start).total_seconds() / 86400))
