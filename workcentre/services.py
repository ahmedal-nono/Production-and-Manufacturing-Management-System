"""Services for the machine registry and automation levels.

The views stay thin: level changes, state snapshots and stage binding live
here so they can be reused by the ingest service and the management commands.
"""

from django.db import transaction

from administration.utils import log_activity

from .models import Machine, MachineLevelChange


def set_machine_level(machine, level, user=None, reason=''):
    """Change a machine's automation level and keep the audit trail.

    Returns the created ``MachineLevelChange`` or ``None`` when the level did
    not change. Raises ``ValueError`` for an unknown level.
    """
    if level not in dict(Machine.LEVEL_CHOICES):
        raise ValueError(f'unknown automation level: {level!r}')

    actor = user if getattr(user, 'is_authenticated', False) else None
    with transaction.atomic():
        locked = Machine.objects.select_for_update().get(pk=machine.pk)
        previous = locked.automation_level
        if previous == level:
            return None
        locked.automation_level = level
        locked.save(update_fields=['automation_level', 'updated_at'])
        change = MachineLevelChange.objects.create(
            machine=locked,
            from_level=previous,
            to_level=level,
            changed_by=actor,
            reason=reason or '',
        )
        log_activity(
            user=actor,
            action='update',
            model='machine',
            object_id=locked.pk,
            details={
                'field': 'automation_level',
                'from': previous,
                'to': level,
                'reason': reason or '',
            },
        )
    machine.automation_level = level
    return change


def machine_state(machine):
    """Small JSON-serialisable snapshot of a machine for the UI."""
    from workflow.models import Stage

    last_change = machine.level_changes.select_related('changed_by').first()
    stages = Stage.objects.filter(machine=machine).select_related('workflow')
    return {
        'id': machine.id,
        'code': machine.code,
        'name': machine.name,
        'automation_level': machine.automation_level,
        'level_label': machine.get_automation_level_display(),
        'is_integrated': machine.is_integrated,
        'can_control_stage': machine.can_control_stage,
        'can_settle_quality': machine.can_settle_quality,
        'heartbeat_timeout_s': machine.heartbeat_timeout_s,
        'last_level_change': (
            {
                'from_level': last_change.from_level,
                'to_level': last_change.to_level,
                'changed_at': last_change.changed_at.isoformat(),
                'changed_by': (
                    last_change.changed_by.full_name
                    if last_change.changed_by else None),
                'reason': last_change.reason,
            }
            if last_change else None
        ),
        'stages': [
            {
                'id': stage.id,
                'name': stage.name,
                'workflow': stage.workflow.name,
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
            action='update',
            model='machine',
            object_id=machine.pk,
            details={'field': 'stages', 'stage_ids': ids},
        )
    return Stage.objects.filter(machine=machine).select_related('workflow')
