from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from work_instructions.models import WorkOrder, JobCard


class Inspection(models.Model):
    DECISION_CHOICES = [
        ('pending', 'Pending'),
        ('approve', 'Approve'),
        ('reject', 'Reject'),
        ('rework', 'Rework'),
    ]
    SEVERITY_CHOICES = [
        ('critical', 'Critical'),
        ('major', 'Major'),
        ('minor', 'Minor'),
    ]

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE)
    stage_execution = models.ForeignKey(
        'workflow.ProductionOrderStage', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='inspections')
    checkpoint = models.ForeignKey(
        'workflow.InspectionCheckpoint', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='inspections')
    defect_type = models.CharField(max_length=100, blank=True, default='')
    severity = models.CharField(
        max_length=20, choices=SEVERITY_CHOICES, blank=True, default='')
    affected_component = models.CharField(
        max_length=100, blank=True, default='')
    defect_type_ar = models.CharField(max_length=255, blank=True, default='')
    affected_component_ar = models.CharField(
        max_length=255, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    inspected_quantity = models.PositiveIntegerField(default=0)
    sample_size = models.PositiveIntegerField(default=0)
    defect_quantity = models.PositiveIntegerField(default=0)
    lot_number = models.CharField(max_length=64, blank=True, default='')
    ncr_number = models.CharField(
        max_length=32, unique=True, blank=True, null=True)
    final_decision = models.CharField(
        max_length=20, choices=DECISION_CHOICES, default='pending')
    source = models.CharField(
        max_length=10,
        choices=[('manual', 'Manual'), ('machine', 'Machine')],
        default='manual')
    machine = models.ForeignKey(
        'workcentre.Machine', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='inspections')
    countersign_required = models.BooleanField(default=False)
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='inspections')
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='approved_inspections')
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['work_order', '-updated_at']),
            models.Index(fields=['final_decision', '-updated_at']),
            models.Index(fields=['ncr_number']),
        ]

    def __str__(self):
        return f'Inspection #{self.pk} - {self.final_decision}'

    def save(self, *args, **kwargs):
        if self.final_decision in ('reject', 'rework') and not self.ncr_number:
            stamp = timezone.localtime().strftime('%Y%m%d')
            self.ncr_number = f'NCR-{stamp}-{uuid4().hex[:5].upper()}'
        if self.final_decision == 'approve' and self.approved_at is None:
            self.approved_at = timezone.now()
        super().save(*args, **kwargs)


class InspectionChecklist(models.Model):
    STATE_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail'),
        ('na', 'Not applicable'),
    ]

    inspection = models.ForeignKey(
        Inspection, on_delete=models.CASCADE, related_name='checklist_items')
    job_card = models.ForeignKey(JobCard, on_delete=models.CASCADE)
    state = models.CharField(
        max_length=10, choices=STATE_CHOICES, blank=True, null=True)
    measured_value = models.CharField(max_length=100, blank=True, default='')
    note = models.TextField(blank=True, null=True)
    note_ar = models.TextField(blank=True, default='')
    photo = models.ImageField(upload_to='inspections/', blank=True, null=True)

    def __str__(self):
        return f'Checklist item {self.pk} - {self.state or "pending"}'


class ReworkRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    inspection = models.OneToOneField(
        Inspection, on_delete=models.CASCADE, related_name='rework_request')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='rework_assignments')
    due_date = models.DateField(null=True, blank=True)
    quantity = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='completed_reworks')
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f'Rework for inspection {self.inspection_id}'

    def save(self, *args, **kwargs):
        if self.status in ('completed', 'approved') and self.completed_at is None:
            self.completed_at = timezone.now()
        if self.status not in ('completed', 'approved'):
            self.completed_at = None
        super().save(*args, **kwargs)
