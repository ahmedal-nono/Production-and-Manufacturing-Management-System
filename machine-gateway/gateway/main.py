"""FPMS machine gateway entry point.

Usage:
    python -m gateway.main --config config.yaml
    python -m gateway.main --config config.yaml --duration 60
"""

import argparse
import logging
import time

from .adapters import build_adapter
from .config import load_config
from .forwarder import Forwarder

log = logging.getLogger("gateway")


def run(config, duration=0):
    forwarders = {machine.code: Forwarder(config, machine.token)
                  for machine in config.machines}
    adapters = [build_adapter(machine) for machine in config.machines]
    next_poll = {adapter.machine.code: 0.0 for adapter in adapters}
    deadline = time.monotonic() + duration if duration else None
    sent = rejected = 0
    try:
        while deadline is None or time.monotonic() < deadline:
            now = time.monotonic()
            for adapter in adapters:
                code = adapter.machine.code
                if now < next_poll[code]:
                    continue
                next_poll[code] = now + adapter.machine.poll_interval_s
                for event in adapter.poll():
                    result = forwarders[code].send(code, event)
                    status = result.get("status")
                    if status in (200, 201):
                        sent += 1
                    elif status == 202:
                        rejected += 1
                    else:
                        log.warning("machine %s: %s", code, result)
            time.sleep(0.2)
    finally:
        for adapter in adapters:
            adapter.close()
    log.info("done: sent=%s rejected=%s", sent, rejected)


def main(argv=None):
    parser = argparse.ArgumentParser(description="FPMS machine gateway")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--duration", type=float, default=0,
                        help="seconds to run (0 = until Ctrl+C)")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s")
    run(load_config(args.config), args.duration)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
