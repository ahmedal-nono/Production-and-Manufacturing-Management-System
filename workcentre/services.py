"""Services for the machine registry, event ingest and automation levels.

The views stay thin: level changes, state snapshots, stage binding and the
processing of machine events live here so they can be reused by the API, the
management commands and the background worker.

Design rules
------------
* ``MachineEvent`` is written first and is the idempotency key: the unique
  ``(machine, event_id)`` constraint makes retried calls harmless.
* Processing runs inside ``transaction.atomic`` and locks the stage row, so a
  bad event cannot leave half-written production data.
* Expected rejections (wrong level, closed stage, ...) are recorded on the
  event row instead of raising, so the ingest endpoint always answers.
"""

import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Max, Q
from django.utils import timezone

from administration.utils import log_activity

from .models import Machine, MachineEvent, MachineLevelChange

logger = logging.getLogger(__name__)

LEVEL_RANK = Machine.LEVEL_ORDER
SILENT_NOTE = "auto:silent"
EVENT_NOTE = "auto:event"


class MachineEventRejected(Exception):
    """An event that is valid JSON but must not be applied."""

    def __init__(self, reason, detail=""):
        super().__init__(reason)
        self.reason = reason
        self.detail = detail


# ---------------------------------------------------------------------------
# Registry: levels, state, stage binding
# ---------------------------------------------------------------------------

def set_machine_level(machine, level, user=None, reason=""):
    """Change a machine's automation level and keep the audit trail.

    Returns the created ``MachineLevelChange`` or ``None`` when the level did
    not change. Raises ``ValueError`` for an unknown level.
    """
    if level not in dict(Machine.LEVEL_CHOICES):
        raise ValueError(f"unknown automation level: {level!r}")

    actor = user if getattr(user, "is_authenticated", False) else None
    with transaction.atomic():
        locked = Machine.objects.select_for_update().get(pk=machine.pk)
        previous = locked.automation_level
        if previous == level:
            return None
        locked.automation_level = level
        locked.save(update_fields=["automation_level", "updated_at"])
        change = MachineLevelChange.objects.create(
            machine=locked,
            from_level=previous,
            to_level=level,
            changed_by=actor,
            reason=reason or "",
        )
        log_activity(
            user=actor,
            action="update",
            model="machine",
            object_id=locked.pk,
            details={
                "field": "automation_level",
                "from": previous,
                "to": level,
                "reason": reason or "",
            },
        )
    machine.automation_level = level
    return change


def machine_state(machine):
    """Small JSON-serialisable snapshot of a machine for the UI."""
    from workflow.models import DowntimeEvent, Stage

    last_change = machine.level_changes.select_related("changed_by").first()
    stages = Stage.objects.filter(machine=machine).select_related("workflow")
    last_event = machine.events.order_by("-occurred_at").first()
    last_heartbeat = machine.events.filter(
        event_type="heartbeat").order_by("-occurred_at").first()
    now = timezone.now()
    heartbeat_age = (
        round((now - last_heartbeat.occurred_at).total_seconds(), 1)
        if last_heartbeat else None)
    open_downtime = DowntimeEvent.objects.filter(
        machine=machine, ended_at__isnull=True).order_by("-started_at").first()

    return {
        "id": machine.id,
        "code": machine.code,
        "name": machine.name,
        "automation_level": machine.automation_level,
        "level_label": machine.get_automation_level_display(),
        "is_integrated": machine.is_integrated,
        "can_control_stage": machine.can_control_stage,
        "can_settle_quality": machine.can_settle_quality,
        "heartbeat_timeout_s": machine.heartbeat_timeout_s,
        "last_event": (
            {
                "type": last_event.event_type,
                "at": last_event.occurred_at.isoformat(),
                "status": last_event.status,
            }
            if last_event else None
        ),
        "heartbeat_age_s": heartbeat_age,
        "is_silent": bool(
            heartbeat_age is not None and machine.is_integrated
            and heartbeat_age > machine.heartbeat_timeout_s),
        "open_downtime": (
            {
                "id": open_downtime.id,
                "reason": open_downtime.reason,
                "started_at": open_downtime.started_at.isoformat(),
            }
            if open_downtime else None
        ),
        "last_level_change": (
            {
                "from_level": last_change.from_level,
                "to_level": last_change.to_level,
                "changed_at": last_change.changed_at.isoformat(),
                "changed_by": (
                    last_change.changed_by.full_name
                    if last_change.changed_by else None),
                "reason": last_change.reason,
            }
            if last_change else None
        ),
        "stages": [
            {
                "id": stage.id,
                "name": stage.name,
                "workflow": stage.workflow.name,
            }
            for stage in stages
        ],
    }


def bind_stages(machine, stage_ids, user=None):
    """Bind the given routing stages to ``machine`` and unbind the rest.

    One routing stage belongs to at most one machine. Stages previously bound
    to this machine but missing from ``stage_ids`` are released.
    """
    from workflow.models import Stage

    ids = [int(stage_id) for stage_id in stage_ids]
    with transaction.atomic():
        Stage.objects.filter(machine=machine).exclude(pk__in=ids).update(
            machine=None)
        Stage.objects.filter(pk__in=ids).update(machine=machine)
    if user is not None:
        log_activity(
            user=user,
            action="update",
            model="machine",
            object_id=machine.pk,
            details={"field": "stages", "stage_ids": ids},
        )
    return Stage.objects.filter(machine=machine).select_related("workflow")


# ---------------------------------------------------------------------------
# Event ingest
# ---------------------------------------------------------------------------

def current_shift(at=None):
    """The plant shift covering ``at`` (overnight shifts wrap midnight)."""
    from workflow.models import Shift

    local = timezone.localtime(at or timezone.now())
    minute = local.hour * 60 + local.minute
    for shift in Shift.objects.filter(is_active=True).order_by("sequence"):
        start = shift.start_time.hour * 60 + shift.start_time.minute
        end = shift.end_time.hour * 60 + shift.end_time.minute
        if start <= end:
            if start <= minute < end:
                return shift
        elif minute >= start or minute < end:
            return shift
    return None


def resolve_effective_level(machine, stage_execution=None):
    """Level in force for an event.

    Routing-stage machine first (when the stage is bound), then the sending
    machine. A stage bound to another machine is rejected.
    """
    if stage_execution is not None:
        stage = getattr(stage_execution, "stage", None)
        if stage is not None and stage.machine_id:
            if stage.machine_id != machine.id:
                raise MachineEventRejected(
                    "stage_bound_to_another_machine",
                    f"stage {stage.pk} belongs to machine {stage.machine_id}")
            return stage.machine.automation_level
    return machine.automation_level


def _require_level(machine, stage, minimum):
    level = resolve_effective_level(machine, stage)
    if LEVEL_RANK.get(level, 0) < LEVEL_RANK[minimum]:
        raise MachineEventRejected(
            "level_too_low", f"{level} < {minimum}")
    return level


def _load_stage(stage_execution):
    from workflow.models import ProductionOrderStage

    return ProductionOrderStage.objects.select_related(
        "production_order__production_line", "stage",
        "stage__machine",
    ).get(pk=stage_execution.pk)


def _resolve_stage(event):
    """The stage of the event, or the machine's active stage."""
    from workflow.models import ProductionOrderStage

    if event.stage_execution_id:
        return _load_stage(event.stage_execution)
    candidate = ProductionOrderStage.objects.select_related(
        "production_order__production_line", "stage", "stage__machine",
    ).filter(
        Q(stage__machine=event.machine),
        status="In Progress",
    ).order_by("-actual_start", "-id").first()
    if candidate is None:
        raise MachineEventRejected("no_active_stage")
    return candidate


def _line_of(stage):
    order = stage.production_order
    line = order.production_line if order else None
    if line is None:
        raise MachineEventRejected("no_production_line")
    return line


def _require_running(stage):
    if stage.status != "In Progress":
        raise MachineEventRejected(
            "stage_not_running", f"status={stage.status}")


def _parse_quantity(event):
    if event.quantity is None:
        raise MachineEventRejected("missing_quantity")
    value = event.quantity
    if value != int(value) or value <= 0:
        raise MachineEventRejected("invalid_quantity", str(value))
    return int(value)


def _check_capacity(stage, quantity):
    if not stage.quantity_in:
        return
    used = stage.quantity_out + stage.quantity_scrapped
    if used + quantity > stage.quantity_in:
        raise MachineEventRejected(
            "quantity_exceeded",
            f"{used + quantity} > {stage.quantity_in}")


def _create_log(event, stage, good=0, scrap=0):
    from workflow.models import ProductionLog

    shift = current_shift(event.occurred_at)
    if shift is None:
        raise MachineEventRejected("no_active_shift")
    line = _line_of(stage)
    actor = event.machine.service_user
    return ProductionLog.objects.create(
        date=timezone.localtime(event.occurred_at).date(),
        shift=shift,
        production_line=line,
        production_order=stage.production_order,
        stage_execution=stage,
        operator=actor,
        created_by=actor,
        quantity_good=good,
        quantity_scrapped=scrap,
        source="machine",
        machine=event.machine,
        notes=f"machine {event.machine.code} event {event.event_id}",
    )


def _handle_count(event):
    stage = _resolve_stage(event)
    _require_running(stage)
    quantity = _parse_quantity(event)
    _check_capacity(stage, quantity)
    log = _create_log(event, stage, good=quantity)
    outcome = {"production_log": log.pk, "quantity_good": quantity}
    level = resolve_effective_level(event.machine, stage)
    if LEVEL_RANK.get(level, 0) >= 3:
        stage.refresh_from_db()
        if (stage.quantity_in
                and stage.quantity_out + stage.quantity_scrapped
                >= stage.quantity_in):
            outcome["awaiting_approval"] = stage.mark_awaiting_approval(
                require_approval=event.machine.supervisor_approval_required,
                at=event.occurred_at)
    return outcome


def _handle_scrap(event):
    stage = _resolve_stage(event)
    _require_running(stage)
    quantity = _parse_quantity(event)
    _check_capacity(stage, quantity)
    log = _create_log(event, stage, scrap=quantity)
    return {"production_log": log.pk, "quantity_scrapped": quantity}


def _handle_stop(event, alarm=False):
    from workflow.models import DowntimeEvent

    stage = _resolve_stage(event)
    line = _line_of(stage)
    if DowntimeEvent.objects.filter(
            machine=event.machine, ended_at__isnull=True).exists():
        return {"downtime": "already open"}
    reason = (event.payload or {}).get("reason") or (
        "breakdown" if alarm else "other")
    allowed = {key for key, _label in DowntimeEvent.REASON_CHOICES}
    if reason not in allowed:
        reason = "other"
    actor = event.machine.service_user
    downtime = DowntimeEvent.objects.create(
        production_line=line,
        production_order=stage.production_order,
        stage_execution=stage,
        started_at=event.occurred_at,
        reason=reason,
        source="machine",
        machine=event.machine,
        created_by=actor,
        notes=EVENT_NOTE,
    )
    return {"downtime": downtime.pk, "reason": reason}


def _handle_heartbeat(event):
    from workflow.models import DowntimeEvent

    closed = 0
    for downtime in DowntimeEvent.objects.filter(
            machine=event.machine, ended_at__isnull=True, notes=SILENT_NOTE):
        downtime.ended_at = event.occurred_at
        downtime.save(update_fields=["ended_at", "duration_minutes"])
        closed += 1
    return {"closed_silent_downtimes": closed}


def _resolve_start_stage(event):
    from workflow.models import ProductionOrderStage

    if event.stage_execution_id:
        return _load_stage(event.stage_execution)
    candidate = ProductionOrderStage.objects.select_related(
        "production_order__production_line", "stage", "stage__machine",
    ).filter(status="Pending", stage__machine=event.machine).order_by(
        "production_order_id", "sequence").first()
    if candidate is None:
        raise MachineEventRejected("no_pending_stage")
    return candidate


def _handle_start(event):
    from workflow.models import ProductionOrderStage

    stage = _resolve_start_stage(event)
    if stage.status == "In Progress" and stage.machine_id == event.machine_id:
        return {"stage": stage.pk, "status": "already running"}
    previous_open = ProductionOrderStage.objects.filter(
        production_order=stage.production_order,
        sequence__lt=stage.sequence,
    ).exclude(status="Completed")
    if previous_open.exists():
        raise MachineEventRejected("previous_stage_open")
    try:
        started = stage.start_from_machine(event.machine, event.occurred_at)
    except ValueError as error:
        raise MachineEventRejected("invalid_stage_state", str(error))
    return {"stage": stage.pk, "started": started}


def _handle_quality(event):
    from quality_control.services import create_machine_inspection

    stage = _resolve_stage(event)
    try:
        inspection = create_machine_inspection(
            stage, event.machine, event.payload or {})
    except ValueError as error:
        raise MachineEventRejected(str(error))
    return {"inspection": inspection.pk,
            "decision": inspection.final_decision}


def process_event(event):
    """Apply one event. Raises ``MachineEventRejected`` for expected refusals."""
    machine = event.machine
    _require_level(machine, event.stage_execution, "L2")

    if event.event_type == "heartbeat":
        return _handle_heartbeat(event)
    if event.event_type == "count":
        return _handle_count(event)
    if event.event_type == "scrap":
        return _handle_scrap(event)
    if event.event_type == "stop":
        return _handle_stop(event)
    if event.event_type == "alarm":
        return _handle_stop(event, alarm=True)
    if event.event_type == "start":
        _require_level(machine, event.stage_execution, "L3")
        return _handle_start(event)
    if event.event_type == "quality":
        _require_level(machine, event.stage_execution, "L4")
        return _handle_quality(event)
    raise MachineEventRejected("unknown_event_type", event.event_type)


def ingest_event(machine, data):
    """Validate, store and process one event.

    Returns ``(event, created)``. Expected refusals end up on the event row
    (``status='rejected'``) instead of raising.
    """
    event_type = data.get("event_type")
    if event_type not in dict(MachineEvent.TYPE_CHOICES):
        raise MachineEventRejected("unknown_event_type", str(event_type))

    occurred_at = data.get("occurred_at") or timezone.now()
    stage = None
    if data.get("stage_execution"):
        from workflow.models import ProductionOrderStage
        stage = ProductionOrderStage.objects.filter(
            pk=data["stage_execution"]).first()
        if stage is None:
            raise MachineEventRejected("unknown_stage")

    event, created = MachineEvent.objects.get_or_create(
        machine=machine,
        event_id=str(data["event_id"]),
        defaults={
            "event_type": event_type,
            "stage_execution": stage,
            "quantity": data.get("quantity"),
            "occurred_at": occurred_at,
            "payload": data.get("payload") or {},
        },
    )
    if not created:
        return event, False

    window = timezone.now() - timedelta(minutes=1)
    recent = MachineEvent.objects.filter(
        machine=machine, received_at__gte=window).count()
    try:
        if recent > machine.max_events_per_minute:
            raise MachineEventRejected("rate_limited")
        with transaction.atomic():
            outcome = process_event(event)
        event.status = "processed"
        event.payload = {**(event.payload or {}), "outcome": outcome or {}}
    except MachineEventRejected as rejection:
        event.status = "rejected"
        reason = rejection.reason
        if rejection.detail:
            reason += ": " + rejection.detail
        event.reject_reason = reason[:255]
    except Exception as error:  # noqa: BLE001 - never crash the ingest endpoint
        logger.exception("machine event %s failed", event.pk)
        event.status = "rejected"
        event.reject_reason = ("processing_error: "
                               + str(error))[:255]
    event.processed_at = timezone.now()
    event.save(update_fields=[
        "status", "reject_reason", "processed_at", "payload"])
    return event, True


# ---------------------------------------------------------------------------
# Silent machines (heartbeat watchdog)
# ---------------------------------------------------------------------------

def silent_machines(now=None):
    """[(machine, last_heartbeat)] for integrated machines past their timeout."""
    now = now or timezone.now()
    machines = Machine.objects.filter(
        is_active=True,
        automation_level__in=["L2", "L3", "L4"],
    ).annotate(
        last_heartbeat=Max(
            "events__occurred_at", filter=Q(events__event_type="heartbeat")),
    )
    silent = []
    for machine in machines:
        if machine.last_heartbeat is None:
            continue
        if ((now - machine.last_heartbeat).total_seconds()
                > machine.heartbeat_timeout_s):
            silent.append((machine, machine.last_heartbeat))
    return silent


def _current_line_for_machine(machine):
    from workflow.models import ProductionOrderStage

    stage = ProductionOrderStage.objects.select_related(
        "production_order__production_line",
    ).filter(
        Q(stage__machine=machine),
        status="In Progress",
    ).order_by("-actual_start", "-id").first()
    return stage.production_order.production_line if stage else None


def check_silent_machines(now=None, dry_run=False):
    """Open one downtime per silent machine (idempotent) and log it."""
    from workflow.models import DowntimeEvent

    now = now or timezone.now()
    silent = silent_machines(now)
    opened = []
    for machine, last_heartbeat in silent:
        if DowntimeEvent.objects.filter(
                machine=machine, ended_at__isnull=True,
                notes=SILENT_NOTE).exists():
            opened.append({"machine": machine.code, "downtime": "already open"})
            continue
        line = _current_line_for_machine(machine)
        if line is None:
            opened.append({"machine": machine.code,
                           "downtime": "skipped: no active stage"})
            continue
        if dry_run:
            opened.append({"machine": machine.code, "downtime": "would open"})
            continue
        downtime = DowntimeEvent.objects.create(
            production_line=line,
            started_at=now,
            reason="other",
            source="machine",
            machine=machine,
            notes=SILENT_NOTE,
        )
        log_activity(
            action="create",
            model="downtime_event",
            object_id=downtime.pk,
            details={
                "machine": machine.code,
                "reason": "machine silent",
                "last_heartbeat": last_heartbeat.isoformat(),
            },
        )
        opened.append({"machine": machine.code, "downtime": downtime.pk})
    return {
        "checked_at": now.isoformat(),
        "silent": len(silent),
        "opened": opened,
    }


def prune_machine_events(days=90):
    """Delete processed/rejected events older than ``days``."""
    cutoff = timezone.now() - timedelta(days=days)
    deleted, _detail = MachineEvent.objects.filter(
        occurred_at__lt=cutoff).exclude(status="received").delete()
    return deleted


def machine_fleet_summary(now=None):
    """Counts for the live board: levels, silent machines, open downtimes."""
    now = now or timezone.now()
    machines = Machine.objects.filter(is_active=True).annotate(
        last_heartbeat=Max(
            "events__occurred_at", filter=Q(events__event_type="heartbeat")),
        open_downtimes=Count(
            "downtime_events",
            filter=Q(downtime_events__ended_at__isnull=True),
            distinct=True),
    )
    summary = {
        "total": 0,
        "integrated": 0,
        "silent": 0,
        "with_open_downtime": 0,
        "by_level": {level: 0 for level, _label in Machine.LEVEL_CHOICES},
    }
    for machine in machines:
        summary["total"] += 1
        summary["by_level"][machine.automation_level] += 1
        if machine.is_integrated:
            summary["integrated"] += 1
        if (machine.last_heartbeat is not None and machine.is_integrated
                and (now - machine.last_heartbeat).total_seconds()
                > machine.heartbeat_timeout_s):
            summary["silent"] += 1
        if machine.open_downtimes:
            summary["with_open_downtime"] += 1
    return summary
