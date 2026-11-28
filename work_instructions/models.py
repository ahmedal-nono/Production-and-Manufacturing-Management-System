from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from workcentre.models import WorkCenter
from workflow.models import ProductionLine


class WorkInstruction(models.Model):
    title = models.CharField(max_length=255)
    task_steps = models.TextField()
    tools_required = models.TextField()
    materials_required = models.TextField()
    step_description = models.TextField()
    title_ar = models.TextField(blank=True, default='')
    task_steps_ar = models.TextField(blank=True, default='')
    tools_required_ar = models.TextField(blank=True, default='')
    materials_required_ar = models.TextField(blank=True, default='')
    step_description_ar = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=50,
        choices=[
            ('Not Started', 'Not Started'),
            ('In Progress', 'In Progress'),
            ('Completed', 'Completed'),
        ],
    )

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = 'Work Instruction'
        verbose_name_plural = 'Work Instructions'


class WorkOrder(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Released', 'Released'),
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

    number = models.CharField(
        max_length=32, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    quantity_required = models.PositiveIntegerField()
    quantity_completed = models.PositiveIntegerField(default=0)
    quantity_scrapped = models.PositiveIntegerField(default=0)
    quantity_reworked = models.PositiveIntegerField(default=0)
    due_date = models.DateTimeField()
    priority = models.CharField(
        max_length=50, choices=PRIORITY_CHOICES, default='Medium')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='Pending')
    work_instruction = models.ForeignKey(
        WorkInstruction, on_delete=models.CASCADE)
    production_line = models.ForeignKey(
        ProductionLine, on_delete=models.SET_NULL, null=True, blank=True)
    production_order = models.ForeignKey(
        'workflow.ProductionOrder',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_orders',
    )
    assigned_supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='supervised_work_orders')
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    released_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='created_work_orders')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Work Order'
        verbose_name_plural = 'Work Orders'
        indexes = [
            models.Index(fields=['production_order', 'due_date']),
            models.Index(fields=['production_line', 'due_date']),
            models.Index(fields=['priority', 'due_date']),
            models.Index(fields=['status', 'due_date']),
            models.Index(fields=['number']),
        ]

    def __str__(self):
        return self.number or f'Work Order {self.name}'

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        if not self.number:
            stamp = timezone.localtime().strftime('%Y%m%d')
            self.number = f'WO-{stamp}-{uuid4().hex[:5].upper()}'
        if self.status == 'Released' and self.released_at is None:
            self.released_at = timezone.now()
        if self.status == 'In Progress' and self.started_at is None:
            self.started_at = timezone.now()
        if self.status == 'Completed' and self.completed_at is None:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def progress_percent(self):
        cards = list(self.job_cards.all())
        if cards:
            completed = sum(1 for card in cards if card.status == 'Completed')
            return round(completed * 100 / len(cards))
        if self.quantity_required:
            return min(
                100,
                round(self.quantity_completed * 100 / self.quantity_required),
            )
        return 0

    def refresh_status_from_job_cards(self):
        """Move the work order with its cards, unless it is held/cancelled."""
        if self.status in ('Cancelled', 'On Hold'):
            return self.status
        cards = list(self.job_cards.all())
        if not cards:
            return self.status

        changed = []
        all_done = all(
            card.status in ('Completed', 'Cancelled') for card in cards)
        any_started = any(
            card.status in ('In Progress', 'On Hold') or card.actual_start
            for card in cards)

        if all_done:
            if self.status != 'Completed':
                self.status = 'Completed'
                self.completed_at = self.completed_at or timezone.now()
                self.started_at = self.started_at or timezone.now()
                changed.extend(['status', 'completed_at', 'started_at'])
        elif any_started:
            if self.status in ('Pending', 'Released'):
                self.status = 'In Progress'
                self.started_at = self.started_at or timezone.now()
                changed.extend(['status', 'started_at'])
        elif self.status == 'Completed':
            self.status = 'In Progress'
            changed.append('status')

        if changed:
            self.updated_at = timezone.now()
            changed.append('updated_at')
            super().save(update_fields=list(dict.fromkeys(changed)))
        return self.status

    def recalculate_from_logs(self):
        """Actual output comes from shift logs, not from card status."""
        logs = list(self.production_logs.all())
        produced = sum(log.quantity_good for log in logs)
        scrapped = sum(log.quantity_scrapped for log in logs)
        reworked = sum(log.quantity_reworked for log in logs)
        changed = []
        if produced != self.quantity_completed:
            self.quantity_completed = produced
            changed.append('quantity_completed')
        if scrapped != self.quantity_scrapped:
            self.quantity_scrapped = scrapped
            changed.append('quantity_scrapped')
        if reworked != self.quantity_reworked:
            self.quantity_reworked = reworked
            changed.append('quantity_reworked')
        if logs and self.status in ('Pending', 'Released'):
            self.status = 'In Progress'
            self.started_at = self.started_at or timezone.now()
            changed.extend(['status', 'started_at'])
        if changed:
            self.updated_at = timezone.now()
            changed.append('updated_at')
            super().save(update_fields=list(dict.fromkeys(changed)))
        return self.quantity_completed


class JobCard(models.Model):
    STATUS_CHOICES = [
        ('Not Started', 'Not Started'),
        ('In Progress', 'In Progress'),
        ('On Hold', 'On Hold'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    work_order = models.ForeignKey(
        WorkOrder, on_delete=models.CASCADE, related_name='job_cards')
    sequence = models.PositiveIntegerField(default=0)
    task_name = models.CharField(max_length=255)
    required_tools = models.TextField()
    required_materials = models.TextField()
    task_name_ar = models.TextField(blank=True, default='')
    required_tools_ar = models.TextField(blank=True, default='')
    required_materials_ar = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=50, choices=STATUS_CHOICES, default='Not Started')
    assigned_to = models.ForeignKey(
        WorkCenter, on_delete=models.SET_NULL, null=True, blank=True)
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='job_cards')
    planned_start = models.DateTimeField(null=True, blank=True)
    planned_end = models.DateTimeField(null=True, blank=True)
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    quantity_completed = models.PositiveIntegerField(default=0)
    quantity_scrapped = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Job Card'
        verbose_name_plural = 'Job Cards'
        ordering = ['sequence', 'id']
        indexes = [
            models.Index(fields=['work_order', 'status']),
            models.Index(fields=['assigned_to', 'status']),
            models.Index(fields=['operator', 'status']),
        ]

    def __str__(self):
        return f'Job Card for {self.task_name}'

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        if self.status == 'In Progress' and self.actual_start is None:
            self.actual_start = timezone.now()
        if self.status == 'Completed' and self.actual_end is None:
            self.actual_end = timezone.now()
        super().save(*args, **kwargs)
        if self.work_order_id:
            self.work_order.refresh_status_from_job_cards()

    @property
    def duration_minutes(self):
        if not self.actual_start or not self.actual_end:
            return None
        return max(
            0, round((self.actual_end - self.actual_start).total_seconds() / 60))
