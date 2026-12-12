"""Modbus TCP adapter: reads a counter register and emits the delta.

Options: host, port, unit, register, count, scale, stage_execution.
Requires ``pymodbus>=3``. Not verified without a PLC.
"""

from .base import Adapter


class ModbusAdapter(Adapter):
    name = "modbus"

    def __init__(self, machine):
        super().__init__(machine)
        try:
            from pymodbus.client import ModbusTcpClient
        except ImportError as error:
            raise RuntimeError(
                "pymodbus is not installed (pip install pymodbus)") from error
        self.client = ModbusTcpClient(
            self.options.get("host", "127.0.0.1"),
            port=int(self.options.get("port", 502)))
        if not self.client.connect():
            raise RuntimeError("Modbus: could not connect to the PLC")
        self.unit = int(self.options.get("unit", 1))
        self.register = int(self.options.get("register", 0))
        self.count = int(self.options.get("count", 1))
        self.scale = float(self.options.get("scale", 1))
        self.stage = self.options.get("stage_execution")
        self.last = None

    def poll(self):
        try:
            result = self.client.read_holding_registers(
                self.register, count=self.count, slave=self.unit)
        except TypeError:
            result = self.client.read_holding_registers(
                self.register, count=self.count, unit=self.unit)
        if result.isError():
            return []
        value = sum(result.registers)
        if self.last is None:
            self.last = value
            return []
        delta = value - self.last
        self.last = value
        if delta <= 0:
            return []
        quantity = int(round(delta * self.scale)) or delta
        return [{"event_type": "count", "quantity": quantity,
                 "stage_execution": self.stage}]

    def close(self):
        try:
            self.client.close()
        except Exception:
            pass
