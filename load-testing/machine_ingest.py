"""Locust file for machine event ingest load.

Reuses the per-machine API tokens written by provision.py
(``machine_tokens.local.json``) and posts the same contract a real gateway
uses (Token auth, unique event ids, counts and heartbeats).

Environment:
    FPMS_MACHINE_TOKENS  path to the machine tokens JSON
"""

import json
import os
import uuid
from itertools import count
from pathlib import Path

from locust import HttpUser, between, task

TOKENS_FILE = Path(os.environ["FPMS_MACHINE_TOKENS"])
TOKENS = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))

_token_seq = count(0)


class MachineIngestUser(HttpUser):
    wait_time = between(0.2, 1.0)

    def on_start(self):
        row = TOKENS[next(_token_seq) % len(TOKENS)]
        self.machine = row["machine"]
        self.stage = row.get("stage_execution")
        self.headers = {
            "Authorization": "Token " + row["token"],
            "Accept": "application/json",
        }

    def _post(self, event):
        payload = {"event_id": f"{self.machine}-{uuid.uuid4().hex}", **event}
        with self.client.post(
            "/api/workcentre/machine-events/ingest/",
            json=payload,
            headers=self.headers,
            name="POST machine-events/ingest",
            catch_response=True,
        ) as response:
            if response.status_code >= 400:
                response.failure(f"HTTP {response.status_code}")
                return
            # A logical refusal (202) is a valid outcome under load and is
            # counted on the server side, not as a transport failure.
            response.success()

    @task(6)
    def heartbeat(self):
        self._post({"event_type": "heartbeat"})

    @task(4)
    def count(self):
        if not self.stage:
            return
        self._post({
            "event_type": "count",
            "stage_execution": self.stage,
            "quantity": 1,
        })
