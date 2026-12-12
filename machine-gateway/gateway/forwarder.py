"""HTTP forwarder: normalises an event and posts it to the FPMS ingest API."""

import logging
import time
import uuid
from datetime import datetime, timezone

import requests

log = logging.getLogger("gateway")


class Forwarder:
    def __init__(self, config, token):
        self.url = config.base_url + config.ingest_path
        self.token = token
        self.timeout = config.timeout_s
        self.retries = config.retries
        self.session = requests.Session()

    def send(self, machine_code, event):
        payload = dict(event)
        payload.setdefault(
            "event_id", f"{machine_code}-{uuid.uuid4().hex}")
        payload.setdefault(
            "occurred_at", datetime.now(timezone.utc).isoformat())
        headers = {
            "Authorization": f"Token {self.token}",
            "Accept": "application/json",
        }
        last_error = ""
        for attempt in range(1, self.retries + 1):
            try:
                response = self.session.post(
                    self.url, json=payload, headers=headers,
                    timeout=self.timeout)
            except requests.RequestException as error:
                last_error = str(error)
            else:
                if response.status_code in (200, 201, 202):
                    try:
                        return {"status": response.status_code,
                                "body": response.json()}
                    except ValueError:
                        return {"status": response.status_code, "body": {}}
                if response.status_code < 500:
                    return {"status": response.status_code,
                            "body": response.text[:200]}
                last_error = f"HTTP {response.status_code}"
            if attempt < self.retries:
                time.sleep(min(0.5 * 2 ** attempt, 5))
        log.warning("machine %s event dropped: %s", machine_code, last_error)
        return {"error": last_error}
