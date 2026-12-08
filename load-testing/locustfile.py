"""Locust user classes for FPMS.

Environment (set by runner.py):
  FPMS_GROUPS      comma separated endpoint groups for this stage
  FPMS_TOKENS      tokens file (default tokens.local.json)
  FPMS_PACING_MIN  minimum seconds between tasks (default 1)
  FPMS_PACING_MAX  maximum seconds between tasks (default 3)
  FPMS_TIMEOUT     per-request timeout in seconds (default 60)
  FPMS_TAG         stage name, used in the references written to the DB
  FPMS_WRITES      "1" enables POST/PATCH tasks (isolated database only)

Each virtual user consumes a different JWT from the token pool; its role
decides which areas it browses and whether it may write.
"""

import json
import os
import random
from datetime import date, datetime, timedelta, timezone
from itertools import count
from pathlib import Path

from locust import HttpUser, between, task

import endpoints as ep

HERE = Path(__file__).resolve().parent
TOKENS_FILE = Path(os.environ.get("FPMS_TOKENS", HERE / "tokens.local.json"))

with TOKENS_FILE.open("r", encoding="utf-8") as _handle:
    TOKENS = json.load(_handle)

GROUPS = [g for g in os.environ.get("FPMS_GROUPS", "").split(",") if g]
PACING_MIN = float(os.environ.get("FPMS_PACING_MIN", "1"))
PACING_MAX = max(PACING_MIN, float(os.environ.get("FPMS_PACING_MAX", "3")))
TIMEOUT = float(os.environ.get("FPMS_TIMEOUT", "60"))
TAG = os.environ.get("FPMS_TAG", "run")
WRITES = os.environ.get("FPMS_WRITES", "0") == "1"

_token_seq = count(0)


def _rows(payload):
    """List payloads may be plain arrays or DRF paginated envelopes."""
    if isinstance(payload, dict):
        payload = payload.get("results", [])
    return payload if isinstance(payload, list) else []


def weighted(paths):
    values = [path for path, _ in paths]
    weights = [weight for _, weight in paths]
    return random.choices(values, weights=weights, k=1)[0]


def _iso_now(minutes_ago=0):
    return (datetime.now(timezone.utc)
            - timedelta(minutes=minutes_ago)).isoformat()


class FpmsUser(HttpUser):
    wait_time = between(PACING_MIN, PACING_MAX)
    network_timeout = TIMEOUT
    connection_timeout = 10.0

    # -- lifecycle -------------------------------------------------------
    def on_start(self):
        row = TOKENS[next(_token_seq) % len(TOKENS)]
        self.token_row = row
        self.role = row.get("role", "operator")
        self.user_id = row.get("user_id")
        self.headers = {
            "Authorization": "Bearer " + row["token"],
            "Accept": "application/json",
        }
        self.groups = ep.groups_for_role(self.role, GROUPS or None)
        self.paths = ep.paths_for_groups(self.groups)
        self.details = ep.details_for_groups(self.groups)
        self.refs = {
            "orders": [], "materials": [], "warehouses": [], "stages": [],
            "work_orders": [], "shifts": [], "lines": [],
            "notification": None,
        }
        self.seq = 0
        self._bootstrap()

    # -- helpers ---------------------------------------------------------
    def _get(self, path, name=None):
        with self.client.get(
            path, headers=self.headers, name=name or path,
            catch_response=True,
        ) as res:
            if res.status_code >= 400:
                res.failure(f"HTTP {res.status_code}")
                return None
            try:
                return res.json()
            except ValueError:
                return None

    def _ids(self, payload, key="id"):
        return [row.get(key) for row in _rows(payload)
                if isinstance(row, dict) and row.get(key) is not None]

    def _bootstrap(self):
        needed = list(ep.BOOTSTRAP_READ)
        if WRITES:
            needed += list(ep.BOOTSTRAP_WRITE)
        for name in needed:
            path = ep.BOOTSTRAP[name]
            if "{user_id}" in path:
                if not self.user_id:
                    continue
                path = path.replace("{user_id}", str(self.user_id))
            payload = self._get(path, name=f"{path} [bootstrap]")
            if payload is None:
                continue
            if name == "stages":
                self.refs["stages"] = [
                    (row.get("id"), row.get("production_order"))
                    for row in _rows(payload)
                    if isinstance(row, dict) and row.get("id")
                ]
            elif name == "notifications":
                rows = _rows(payload)
                unread = [r for r in rows
                          if isinstance(r, dict) and not r.get("is_read")]
                self.refs["notification"] = (
                    (unread or rows)[0].get("id") if (unread or rows) else None)
            else:
                self.refs[name] = self._ids(payload)

    def _write(self, method, path, payload, name):
        call = getattr(self.client, method)
        with call(
            path, json=payload, headers=self.headers, name=name,
            catch_response=True,
        ) as res:
            if res.status_code >= 400:
                body = (res.text or "")[:200].replace("\n", " ")
                res.failure(f"HTTP {res.status_code}: {body}")

    # -- read tasks ------------------------------------------------------
    @task(100)
    def browse(self):
        if not self.paths:
            return
        path = weighted(self.paths)
        if "{user_id}" in path:
            if not self.user_id:
                return
            path = path.replace("{user_id}", str(self.user_id))
        self._get(path)

    @task(8)
    def open_detail(self):
        if not self.details or not self.refs["orders"]:
            return
        template = weighted(self.details)
        path = template.replace(
            "{order_id}", str(random.choice(self.refs["orders"])))
        name = template.replace("{order_id}", "[id]")
        self._get(path, name=name)

    # -- write tasks (only when FPMS_WRITES=1 and the role may write) ----
    @task(5)
    def write_production_log(self):
        if not WRITES or not ep.can_write(self.role, "production_log"):
            return
        if not (self.refs["shifts"] and self.refs["lines"]):
            return
        payload = {
            "date": date.today().isoformat(),
            "shift": random.choice(self.refs["shifts"]),
            "production_line": random.choice(self.refs["lines"]),
            "quantity_good": random.randint(5, 60),
            "quantity_scrapped": random.choice([0, 0, 1, 2]),
            "notes": f"LT {TAG}",
        }
        if self.refs["orders"]:
            payload["production_order"] = random.choice(self.refs["orders"])
        if self.refs["stages"] and random.random() < 0.3:
            stage_id, order_id = random.choice(self.refs["stages"])
            payload["stage_execution"] = stage_id
            if order_id:
                payload["production_order"] = order_id
        self.seq += 1
        self._write("post", "/api/production-logs/", payload,
                    "POST /api/production-logs/")

    @task(3)
    def write_downtime(self):
        if not WRITES or not ep.can_write(self.role, "downtime"):
            return
        if not self.refs["lines"]:
            return
        payload = {
            "production_line": random.choice(self.refs["lines"]),
            "started_at": _iso_now(70),
            "ended_at": _iso_now(60),
            "reason": random.choice(
                ["breakdown", "setup", "material_shortage", "other"]),
            "notes": f"LT {TAG}",
        }
        if self.refs["orders"]:
            payload["production_order"] = random.choice(self.refs["orders"])
        self._write("post", "/api/downtime-events/", payload,
                    "POST /api/downtime-events/")

    @task(3)
    def write_stock_movement(self):
        if not WRITES or not ep.can_write(self.role, "stock_movement"):
            return
        if not (self.refs["materials"] and self.refs["warehouses"]):
            return
        self.seq += 1
        payload = {
            "material": random.choice(self.refs["materials"]),
            "warehouse": random.choice(self.refs["warehouses"]),
            "movement_type": "receipt",
            "quantity": "5.000",
            "reference": f"LT-{TAG}-{self.user_id}-{self.seq}",
            "notes": "load test",
        }
        self._write("post", "/api/inventory/stock-movements/", payload,
                    "POST /api/inventory/stock-movements/")

    @task(2)
    def write_inspection(self):
        if not WRITES or not ep.can_write(self.role, "inspection"):
            return
        if not self.refs["work_orders"]:
            return
        self.seq += 1
        payload = {
            "work_order": random.choice(self.refs["work_orders"]),
            "inspected_quantity": 10,
            "sample_size": 5,
            "defect_quantity": 0,
            "final_decision": "approve",
            "lot_number": f"LT-{TAG}-{self.seq}",
            "description": "load test",
        }
        self._write("post", "/api/inspections/", payload,
                    "POST /api/inspections/")

    @task(2)
    def mark_notification(self):
        if not WRITES or not ep.can_write(self.role, "notification"):
            return
        if not self.refs["notification"]:
            return
        self._write("patch",
                    f"/notifications/{self.refs['notification']}/",
                    {"is_read": True},
                    "PATCH /notifications/[id]/")
