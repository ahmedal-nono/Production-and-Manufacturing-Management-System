from django.db import models
from work_instructions.models import WorkOrder, JobCard


class Inspection(models.Model):
    DECISION_CHOICES = [
        ('approve', 'Approve'),
        ('reject', 'Reject'),
        ('rework', 'Rework')
    ]
    SEVERITY_CHOICES = [
        ('critical', 'Critical'),
        ('major', 'Major'),
        ('minor', 'Minor')
    ]

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE)
    defect_type = models.CharField(max_length=100, blank=True, default='')
    severity = models.CharField(
        max_length=20, choices=SEVERITY_CHOICES, blank=True, default='')
    affected_component = models.CharField(
        max_length=100, blank=True, default='')
    defect_type_ar = models.CharField(max_length=255, blank=True, default='')
    affected_component_ar = models.CharField(max_length=255, blank=True, default='')
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    final_decision = models.CharField(max_length=20, choices=DECISION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['work_order', '-updated_at']),
        ]


class InspectionChecklist(models.Model):
    STATE_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail')
    ]

    inspection = models.ForeignKey(
        Inspection, on_delete=models.CASCADE, related_name='checklist_items')
    job_card = models.ForeignKey(JobCard, on_delete=models.CASCADE)
    state = models.CharField(
        max_length=10, choices=STATE_CHOICES, blank=True, null=True)
    note = models.TextField(blank=True, null=True)
    note_ar = models.TextField(blank=True, default='')
    photo = models.ImageField(upload_to='inspections/', blank=True, null=True)


class ReworkRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ]

    inspection = models.OneToOneField(
        Inspection, on_delete=models.CASCADE, related_name='rework_request')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status', '-created_at']),
        ]
