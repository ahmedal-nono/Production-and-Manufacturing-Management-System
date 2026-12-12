"""Adapter interface: an industrial protocol produces FPMS events.

An adapter is polled by the main loop; ``poll()`` returns zero or more event
dicts (``event_type``, ``quantity``, ``stage_execution``, ``payload`` ...).
``event_id`` and ``occurred_at`` are added by the forwarder when missing.
"""


class Adapter:
    name = "base"

    def __init__(self, machine):
        self.machine = machine
        self.options = machine.options or {}

    def poll(self):
        return []

    def close(self):
        pass
