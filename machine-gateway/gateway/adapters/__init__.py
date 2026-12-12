"""Adapter factory."""

from .base import Adapter
from .simulator import SimulatorAdapter

# Optional adapters are imported lazily so a missing dependency only matters
# when that adapter is configured.
ADAPTERS = {
    "simulator": SimulatorAdapter,
}


def _load_optional():
    from .mqtt import MqttAdapter
    from .modbus import ModbusAdapter
    from .opcua import OpcUaAdapter

    ADAPTERS.update({
        "mqtt": MqttAdapter,
        "modbus": ModbusAdapter,
        "opcua": OpcUaAdapter,
    })


def build_adapter(machine):
    if machine.adapter not in ADAPTERS:
        _load_optional()
    adapter_class = ADAPTERS.get(machine.adapter)
    if adapter_class is None:
        raise SystemExit(f"unknown adapter: {machine.adapter}")
    return adapter_class(machine)
