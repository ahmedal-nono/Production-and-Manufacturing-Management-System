"""OPC-UA adapter: reads a node value and emits the numeric delta.

Options: url, node, scale, stage_execution.
Requires ``asyncua``. Not verified without an OPC-UA server.
"""

import asyncio
import threading

from .base import Adapter


class OpcUaAdapter(Adapter):
    name = "opcua"

    def __init__(self, machine):
        super().__init__(machine)
        try:
            from asyncua import Client
        except ImportError as error:
            raise RuntimeError(
                "asyncua is not installed (pip install asyncua)") from error
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.options.get("url", "opc.tcp://127.0.0.1:4840"))
        self.node_id = self.options.get("node", "ns=2;s=Counter")
        self.scale = float(self.options.get("scale", 1))
        self.stage = self.options.get("stage_execution")
        self.node = None
        self.last = None
        self._connect()

    def _run(self, coroutine, timeout=30):
        return asyncio.run_coroutine_threadsafe(
            coroutine, self.loop).result(timeout)

    def _connect(self):
        async def connect():
            await self.client.connect()
            self.node = self.client.get_node(self.node_id)

        try:
            self._run(connect())
        except Exception as error:
            raise RuntimeError(f"OPC-UA: could not connect: {error}") from error

    def poll(self):
        if self.node is None:
            return []
        try:
            value = int(float(self._run(self.node.read_value(), timeout=10)))
        except Exception:
            return []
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
            if self.node is not None:
                self._run(self.client.disconnect(), timeout=10)
        except Exception:
            pass
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)
