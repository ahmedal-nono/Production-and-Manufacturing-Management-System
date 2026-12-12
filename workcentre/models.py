from django.conf import settings
from django.db import models


class WorkCenter(models.Model):
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    code = models.CharField(max_length=255, unique=True)
    location = models.CharField(max_length=255)
    location_ar = models.TextField(blank=True, default='')
    status = models.CharField(max_length=50, default='Active')
    remarks = models.TextField(blank=True, null=True)
    remarks_ar = models.TextField(blank=True, default='')

    def __str__(self):
        return self.name


class Workstation(models.Model):
    name = models.CharField(max_length=255)
    name_ar = models.TextField(blank=True, default='')
    status = models.CharField(max_length=50, default='Active')
    capacity = models.IntegerField()
    description = models.TextField(blank=True, null=True)
    description_ar = models.TextField(blank=True, default='')
    work_center = models.ForeignKey(
        WorkCenter, on_delete=models.SET_NULL, null=True, blank=True)
    machines = models.JSONField( max_length=255 , blank=True, null=True)  # List of machine names
    tools = models.JSONField(max_length=255 )   # List of tool names

    def __str__(self):
        return self.name


class Maintenance(models.Model):
    workstation = models.ForeignKey(
        Workstation, on_delete=models.CASCADE, related_name='maintenances')
    maintenance_date = models.DateField()
    maintenance_time = models.TimeField()
    recurrence = models.CharField(max_length=50, choices=[
        ('None', 'None'),
        ('Daily', 'Daily'),
        ('Weekly', 'Weekly'),
        ('Monthly', 'Monthly'),
    ], default='None')
    description = models.TextField()
    description_ar = models.TextField(blank=True, default='')
    staff_notes = models.TextField(blank=True, null=True)
    staff_notes_ar = models.TextField(blank=True, default='')
    assigned_staff = models.JSONField(default=list)

    def __str__(self):
        return f"Maintenance for {self.workstation.name} on {self.maintenance_date}"


class Machine(models.Model):
    """A physical machine with an automation level (L0-L4).

    The level decides how the machine may interact with production stages:
    L0 manual, L1 guided entry, L2 monitoring, L3 stage control, L4 quality.
    It can be changed at any time by a production manager or an admin.
    """

    LEVEL_CHOICES = [
        ("L0", "Manual entry"),
        ("L1", "Guided entry"),
        ("L2", "Machine monitoring"),
        ("L3", "Stage control"),
        ("L4", "Closed-loop quality"),
    ]
    CATEGORY_CHOICES = [
        ("mill", "Mill"),
        ("mixer", "Mixer"),
        ("pellet", "Pellet mill"),
        ("cooler", "Cooler"),
        ("bagging", "Bagging"),
        ("sewing", "Sewing"),
        ("boiler", "Boiler"),
        ("pump", "Pump"),
        ("filter", "Filter"),
        ("ro", "Reverse osmosis"),
        ("uv", "UV"),
        ("ozone", "Ozone"),
        ("blower", "Blow molding"),
        ("filler", "Filler"),
        ("capper", "Capper"),
        ("labeler", "Labeler"),
        ("palletizer", "Palletizer"),
        ("compressor", "Compressor"),
        ("other", "Other"),
    ]
    PROTOCOL_CHOICES = [
        ("manual", "Manual"),
        ("terminal", "Terminal / barcode"),
        ("opcua", "OPC-UA"),
        ("modbus", "Modbus"),
        ("mqtt", "MQTT"),
        ("plc", "PLC (vendor-specific)"),
        ("other", "Other"),
    ]

    # Ordered from the least to the most capable level.
    LEVEL_ORDER = {"L0": 0, "L1": 1, "L2": 2, "L3": 3, "L4": 4}

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    name_ar = models.TextField(blank=True, default="")
    work_center = models.ForeignKey(
        WorkCenter, on_delete=models.PROTECT, related_name="machines_set")
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="other")
    automation_level = models.CharField(
        max_length=2, choices=LEVEL_CHOICES, default="L0", db_index=True)
    protocol = models.CharField(
        max_length=20, choices=PROTOCOL_CHOICES, default="manual")
    integration_key = models.CharField(
        max_length=64, unique=True, null=True, blank=True)
    service_user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="machine")
    heartbeat_timeout_s = models.PositiveIntegerField(default=300)
    max_events_per_minute = models.PositiveIntegerField(default=600)
    quality_gate_required = models.BooleanField(default=False)
    countersign_quality = models.BooleanField(default=True)
    supervisor_approval_required = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    notes_ar = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="created_machines")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]
        indexes = [
            models.Index(fields=["work_center", "is_active"]),
            models.Index(fields=["automation_level"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"

    @property
    def level_rank(self):
        return self.LEVEL_ORDER.get(self.automation_level, 0)

    @property
    def is_integrated(self):
        """L2+ machines can send events."""
        return self.level_rank >= 2

    @property
    def can_control_stage(self):
        """L3+ machines may start/finish stages."""
        return self.level_rank >= 3

    @property
    def can_settle_quality(self):
        """Only L4 machines may submit quality results (never approve them)."""
        return self.level_rank >= 4


class MachineLevelChange(models.Model):
    """Audit trail for every automation-level change of a machine."""

    machine = models.ForeignKey(
        Machine, on_delete=models.CASCADE, related_name="level_changes")
    from_level = models.CharField(max_length=2, choices=Machine.LEVEL_CHOICES)
    to_level = models.CharField(max_length=2, choices=Machine.LEVEL_CHOICES)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="machine_level_changes")
    reason = models.TextField(blank=True, default="")
    changed_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.machine.code}: {self.from_level} -> {self.to_level}"


class MachineEvent(models.Model):
    """Raw event received from a machine (or its gateway).

    The row is the immutable source of truth for idempotency: ``event_id`` is
    unique per machine, so a retried HTTP call can never count twice. The
    processing outcome is stored in ``status``/``reject_reason``.
    """

    TYPE_CHOICES = [
        ("start", "Start"),
        ("count", "Count"),
        ("scrap", "Scrap"),
        ("stop", "Stop"),
        ("alarm", "Alarm"),
        ("heartbeat", "Heartbeat"),
        ("quality", "Quality result"),
    ]
    STATUS_CHOICES = [
        ("received", "Received"),
        ("processed", "Processed"),
        ("rejected", "Rejected"),
    ]

    machine = models.ForeignKey(
        Machine, on_delete=models.PROTECT, related_name="events")
    event_id = models.CharField(max_length=64)
    event_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    stage_execution = models.ForeignKey(
        "workflow.ProductionOrderStage", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="machine_events")
    quantity = models.DecimalField(
        max_digits=14, decimal_places=3, null=True, blank=True)
    occurred_at = models.DateTimeField()
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default="received")
    reject_reason = models.CharField(max_length=255, blank=True, default="")
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-occurred_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["machine", "event_id"], name="uniq_machine_event"),
        ]
        indexes = [
            models.Index(fields=["machine", "-occurred_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.machine.code} {self.event_type} #{self.event_id}"
