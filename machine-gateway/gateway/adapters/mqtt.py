"""MQTT adapter: buffers messages from a broker and forwards them as events.

Expected payload (JSON)::

    {"event_type": "count", "quantity": 3, "stage_execution": 452}

Requires ``paho-mqtt``. Not verified without a broker and a real machine.
"""

import json

from .base import Adapter


class MqttAdapter(Adapter):
    name = "mqtt"

    def __init__(self, machine):
        super().__init__(machine)
        try:
            import paho.mqtt.client as mqtt
        except ImportError as error:
            raise RuntimeError(
                "paho-mqtt is not installed (pip install paho-mqtt)") from error

        self.buffer = []
        self.client = mqtt.Client()
        if self.options.get("username"):
            self.client.username_pw_set(
                self.options["username"], self.options.get("password"))
        self.client.on_message = self._on_message
        self.client.connect(
            self.options.get("host", "127.0.0.1"),
            int(self.options.get("port", 1883)), 30)
        self.client.subscribe(self.options.get("topic", "#"))
        self.client.loop_start()

    def _on_message(self, _client, _userdata, message):
        try:
            data = json.loads(message.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            data = {"event_type": "count", "quantity": 1}
        event = {key: data[key] for key in
                 ("event_type", "quantity", "stage_execution",
                  "occurred_at", "payload") if key in data}
        event.setdefault("event_type", "count")
        self.buffer.append(event)

    def poll(self):
        events, self.buffer = self.buffer, []
        return events

    def close(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass
