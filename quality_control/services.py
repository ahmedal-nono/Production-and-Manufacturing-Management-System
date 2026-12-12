"""Services for quality records created by machine events."""


def create_machine_inspection(stage, machine, payload=None):
    """Create a pending inspection for a machine quality result.

    The machine never approves anything: the row starts as ``pending`` and a
    quality manager must countersign it (see ``InspectionSerializer``).
    Raises ``ValueError('no_work_order')`` when the order has no work order.
    """
    from work_instructions.models import WorkOrder

    from .models import Inspection

    payload = payload or {}
    work_order = WorkOrder.objects.filter(
        production_order=stage.production_order).order_by('id').first()
    if work_order is None:
        raise ValueError('no_work_order')

    inspection = Inspection.objects.create(
        work_order=work_order,
        stage_execution=stage,
        machine=machine,
        source='machine',
        countersign_required=machine.countersign_quality,
        final_decision='pending',
        inspector=machine.service_user,
        inspected_quantity=int(payload.get('inspected_quantity') or 0),
        sample_size=int(payload.get('sample_size') or 0),
        defect_quantity=int(payload.get('defect_quantity') or 0),
        lot_number=str(payload.get('lot_number') or '')[:64],
        description=f'machine {machine.code}',
    )
    return inspection
