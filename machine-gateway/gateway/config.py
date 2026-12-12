"""Configuration for the FPMS machine gateway."""

import os
from dataclasses import dataclass, field

import yaml


@dataclass
class MachineConfig:
    code: str
    token: str
    adapter: str = "simulator"
    poll_interval_s: float = 1.0
    options: dict = field(default_factory=dict)


@dataclass
class GatewayConfig:
    base_url: str
    ingest_path: str
    timeout_s: float
    retries: int
    machines: list


def load_config(path):
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    target = data.get("target") or {}
    machines = []
    for row in data.get("machines") or []:
        code = row.get("code") or "?"
        env_name = row.get("token_env")
        token = os.environ.get(env_name, "") if env_name else (row.get("token") or "")
        if not token:
            raise SystemExit(
                f"machine {code}: set {env_name or 'token'} to its API token "
                "(python manage.py machine_token --machine CODE)")
        machines.append(MachineConfig(
            code=code,
            token=token,
            adapter=row.get("adapter", "simulator"),
            poll_interval_s=float(row.get("poll_interval_s", 1)),
            options=row.get("options") or {},
        ))
    if not machines:
        raise SystemExit("no machines configured")
    return GatewayConfig(
        base_url=str(target.get("base_url", "http://127.0.0.1:8001")).rstrip("/"),
        ingest_path=target.get("ingest_path",
                               "/api/workcentre/machine-events/ingest/"),
        timeout_s=float(target.get("timeout_s", 15)),
        retries=int(target.get("retries", 3)),
        machines=machines,
    )
