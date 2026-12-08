"""Independent server monitor for the FPMS load tests.

Runs in its own process (never inside Locust) and samples every interval:
CPU, RAM, disk, network IO, Django/MySQL process and thread counts,
MySQL connections/threads/QPS and the latency of /health.

Writes a CSV stream and a JSON summary at the end.
"""

import argparse
import csv
import json
import statistics
import time
import urllib.request
from pathlib import Path

import psutil

import common

FIELDS = [
    "ts", "cpu_pct", "ram_used_mb", "ram_pct", "disk_pct", "net_kb_s",
    "django_procs", "django_threads", "mysqld_procs",
    "mysql_conn", "mysql_running", "mysql_qps", "health_ms",
]


def percentile(values, ratio):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(ratio * (len(ordered) - 1)))))
    return ordered[index]


def process_stats(names, cmdline_hints=None):
    """(process count, total threads) for matching processes."""
    names = {name.lower() for name in names}
    count = threads = 0
    for proc in psutil.process_iter(["name", "cmdline", "num_threads"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name not in names:
                continue
            if cmdline_hints:
                cmdline = " ".join(proc.info["cmdline"] or []).lower()
                if not any(hint in cmdline for hint in cmdline_hints):
                    continue
            count += 1
            threads += proc.info["num_threads"] or 0
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return count, threads


class MysqlSampler:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.conn = None
        self.last_questions = None
        self.last_time = None
        self.settings = common.db_settings()

    def _connect(self):
        try:
            import pymysql
            self.conn = pymysql.connect(
                host=self.settings["host"], port=self.settings["port"],
                user=self.settings["user"], password=self.settings["password"],
                connect_timeout=3, read_timeout=3, autocommit=True,
            )
        except Exception:
            self.conn = None

    def sample(self):
        if not self.enabled:
            return {}
        if self.conn is None:
            self._connect()
            if self.conn is None:
                return {}
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SHOW GLOBAL STATUS WHERE Variable_name IN "
                    "('Threads_connected','Threads_running','Questions')")
                status = {row[0]: int(row[1]) for row in cur.fetchall()}
            now = time.monotonic()
            qps = 0.0
            questions = status.get("Questions", 0)
            if self.last_questions is not None and now > self.last_time:
                qps = max(0.0, (questions - self.last_questions)
                          / (now - self.last_time))
            self.last_questions, self.last_time = questions, now
            return {
                "mysql_conn": status.get("Threads_connected", 0),
                "mysql_running": status.get("Threads_running", 0),
                "mysql_qps": round(qps, 1),
            }
        except Exception:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None
            return {}


def health_latency(url, timeout=10):
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            response.read(64)
        return round((time.perf_counter() - started) * 1000, 1)
    except Exception:
        return -1.0


def summarize(rows, missing):
    def values(key):
        return [row[key] for row in rows
                if row.get(key) not in (None, "", -1.0)]

    health = [v for v in values("health_ms") if v >= 0]
    summary = {
        "samples": len(rows),
        "cpu_avg": round(statistics.mean(values("cpu_pct")), 1) if values("cpu_pct") else 0,
        "cpu_max": round(max(values("cpu_pct")), 1) if values("cpu_pct") else 0,
        "ram_max_mb": round(max(values("ram_used_mb")), 0) if values("ram_used_mb") else 0,
        "disk_max_pct": round(max(values("disk_pct")), 1) if values("disk_pct") else 0,
        "net_max_kb_s": round(max(values("net_kb_s")), 1) if values("net_kb_s") else 0,
        "django_procs_max": max(values("django_procs")) if values("django_procs") else 0,
        "django_threads_max": max(values("django_threads")) if values("django_threads") else 0,
        "mysqld_procs_max": max(values("mysqld_procs")) if values("mysqld_procs") else 0,
        "mysql_conn_max": max(values("mysql_conn")) if values("mysql_conn") else 0,
        "mysql_running_max": max(values("mysql_running")) if values("mysql_running") else 0,
        "mysql_qps_max": round(max(values("mysql_qps")), 1) if values("mysql_qps") else 0,
        "health_avg_ms": round(statistics.mean(health), 1) if health else 0,
        "health_p95_ms": percentile(health, 0.95) if health else 0,
        "health_max_ms": round(max(health), 1) if health else 0,
        "missing": missing,
    }
    return summary


def write_summary(rows, missing, path):
    Path(path).write_text(
        json.dumps(summarize(rows, missing), ensure_ascii=False, indent=2),
        encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="FPMS server monitor")
    parser.add_argument("--out", required=True, help="CSV output path")
    parser.add_argument("--summary", required=True, help="JSON summary path")
    parser.add_argument("--duration", type=int, default=300)
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--health-path", default="/health")
    parser.add_argument("--disk-path", default=str(common.PROJECT_ROOT))
    parser.add_argument("--django-process", nargs="*",
                        default=["python", "python.exe", "python3"])
    parser.add_argument("--mysql-process", nargs="*",
                        default=["mysqld", "mysqld.exe"])
    parser.add_argument("--no-mysql", action="store_true")
    args = parser.parse_args(argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    health_url = args.base_url.rstrip("/") + "/" + args.health_path.lstrip("/")
    mysql = MysqlSampler(enabled=not args.no_mysql)

    rows = []
    missing = []
    saw_django = False
    net_last = psutil.net_io_counters()
    net_time = time.monotonic()
    psutil.cpu_percent(interval=None)  # prime the counter

    end = time.monotonic() + args.duration
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        while time.monotonic() < end:
            started = time.monotonic()
            time.sleep(max(0.2, min(args.interval, end - started)))

            django_procs, django_threads = process_stats(
                args.django_process,
                ["manage.py", "runserver", "waitress", "fpms.wsgi"])
            mysqld_procs, _ = process_stats(args.mysql_process)
            saw_django = saw_django or django_procs > 0

            net_now = psutil.net_io_counters()
            elapsed = max(0.001, time.monotonic() - net_time)
            net_kb = ((net_now.bytes_sent + net_now.bytes_recv)
                      - (net_last.bytes_sent + net_last.bytes_recv)) / 1024 / elapsed
            net_last, net_time = net_now, time.monotonic()

            memory = psutil.virtual_memory()
            row = {
                "ts": round(time.time(), 1),
                "cpu_pct": psutil.cpu_percent(interval=None),
                "ram_used_mb": round(memory.used / 1048576, 0),
                "ram_pct": memory.percent,
                "disk_pct": psutil.disk_usage(args.disk_path).percent,
                "net_kb_s": round(net_kb, 1),
                "django_procs": django_procs,
                "django_threads": django_threads,
                "mysqld_procs": mysqld_procs,
                "mysql_conn": "",
                "mysql_running": "",
                "mysql_qps": "",
                "health_ms": health_latency(health_url),
            }
            row.update(mysql.sample())
            for key in ("mysql_conn", "mysql_running", "mysql_qps"):
                if row.get(key) in (None, ""):
                    row[key] = ""
            writer.writerow(row)
            handle.flush()
            rows.append(row)
            # Written periodically: the runner stops this process when the
            # scenario ends, so the last summary must already be on disk.
            if len(rows) % 5 == 0:
                write_summary(rows, [], args.summary)

    if not saw_django:
        missing.append("django_process")
    if not mysql.enabled or not any(r.get("mysql_conn") != "" for r in rows):
        missing.append("mysql_stats")
    if all((row.get("health_ms") or -1) < 0 for row in rows):
        missing.append("health_unreachable")

    write_summary(rows, missing, args.summary)
    print(json.dumps(summarize(rows, missing), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
