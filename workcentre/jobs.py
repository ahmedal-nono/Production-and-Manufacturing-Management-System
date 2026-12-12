"""Background jobs for the machine integration.

Imported from ``WorkcentreConfig.ready`` so the handlers exist in every
process (web and ``run_worker``).
"""

from administration.jobs import register

from .services import check_silent_machines, prune_machine_events


@register("machines.heartbeat_watchdog")
def heartbeat_watchdog(job):
    """Open a downtime for every integrated machine that stopped sending."""
    return check_silent_machines()


@register("machines.prune_events")
def prune_events(job):
    days = int((job.payload or {}).get("days", 90))
    return {"deleted": prune_machine_events(days)}
