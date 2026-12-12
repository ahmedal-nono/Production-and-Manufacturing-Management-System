"""Simulator adapter: no hardware, useful for demos and end-to-end checks."""

import time

from .base import Adapter


class SimulatorAdapter(Adapter):
    name = "simulator"

    def __init__(self, machine):
        super().__init__(machine)
        self.interval = float(self.options.get("interval_s", 5))
        self.stage = self.options.get("stage_execution")
        self.last_poll = 0.0
        self.cycle = 0

    def poll(self):
        now = time.monotonic()
        if now - self.last_poll < self.interval:
            return []
        self.last_poll = now
        self.cycle += 1
        if self.cycle % 5 == 0:
            return [{"event_type": "heartbeat"}]
        if self.cycle % 7 == 0:
            return [{"event_type": "scrap", "quantity": 1,
                     "stage_execution": self.stage}]
        return [{"event_type": "count", "quantity": 1,
                 "stage_execution": self.stage}]
