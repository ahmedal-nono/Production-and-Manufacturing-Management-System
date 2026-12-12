"""Scenario orchestration for the FPMS load tests.

Starts the isolated Django server when needed, runs every Locust stage of a
scenario, applies the safety gates, then hands the raw CSV files to report.py.

Usage:
    python runner.py --doctor
    python runner.py --list
    python runner.py --dry-run --test baseline
    python runner.py --test smoke --yes
    python runner.py --profile standard --yes
    python runner.py --all --yes --allow-high-load
"""

import argparse
import csv
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import common

HERE = common.HERE
PROJECT = common.PROJECT_ROOT
RESULTS = HERE / "results"


def log(message):
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)


# ---------------------------------------------------------------------------
# Stages
# ---------------------------------------------------------------------------

def expand_stages(key, test):
    stages = []

    def add(name, users, duration, rate, label=""):
        stages.append({
            "name": f"{key}-{name}",
            "label": label,
            "users": int(users),
            "duration_s": common.parse_duration(duration),
            "spawn_rate": int(rate or 1),
        })

    if test.get("phases"):
        for index, phase in enumerate(test["phases"]):
            add(phase.get("name") or f"phase{index + 1}", phase["users"],
                phase["duration_s"], phase.get("spawn_rate", 5),
                phase.get("label", ""))
    elif test.get("steps"):
        for users in test["steps"]:
            add(f"u{users}", users, test["duration_s"],
                test.get("spawn_rate", 5))
    elif isinstance(test.get("users"), list):
        for users in test["users"]:
            add(f"u{users}", users, test["duration_s"],
                test.get("spawn_rate", 1))
    elif test.get("start_users") is not None:
        users = int(test["start_users"])
        max_users = int(test.get("max_users", users))
        while users <= max_users:
            add(f"u{users}", users, test["step_duration_s"],
                test.get("spawn_rate", 5))
            users += int(test.get("step_users", 10))
    elif test.get("pre_users") is not None:
        add("pre", test["pre_users"], test["pre_duration_s"],
            test.get("spawn_rate", 10), "previous load")
        add("probe", test["probe_users"], test["probe_s"],
            test.get("spawn_rate", 5), "recovery probe")
    else:
        add("main", test["users"], test["duration_s"],
            test.get("spawn_rate", 1))

    for stage in stages:
        stage["groups"] = list(test.get("groups") or [])
        stage["writes"] = bool(test.get("writes", False))
        stage["locust_file"] = test.get("locust_file", "locustfile.py")
        stage["machine_tokens"] = bool(test.get("machine_tokens", False))
    return stages


def stage_skip_reason(stage, cfg, allow_high_load):
    safety = cfg.get("safety") or {}
    cap = int(safety.get("max_users_hard_cap", 200))
    high = int(safety.get("high_load_users", 100))
    if stage["users"] > cap:
        return f"over hard cap ({cap})"
    if stage["users"] >= high and not allow_high_load:
        return f"high load ({stage['users']} users) needs confirmation"
    return ""


# ---------------------------------------------------------------------------
# Small OS helpers
# ---------------------------------------------------------------------------

def port_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=1.5):
            return True
    except OSError:
        return False


def health_ok(base_url, path="/health", timeout=5):
    url = base_url.rstrip("/") + "/" + path.lstrip("/")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def wait_health(base_url, path, seconds, proc=None):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if health_ok(base_url, path):
            return True
        if proc is not None and proc.poll() is not None:
            return False
        time.sleep(2)
    return False


def kill_tree(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Server lifecycle
# ---------------------------------------------------------------------------

def start_server(cfg, run_dir):
    base_url = cfg["target"]["base_url"]
    _scheme, host, port = common.parse_base_url(base_url)
    if not common.is_local_host(host):
        return None
    if port_open(host, port):
        log(f"A server is already listening on {host}:{port} - using it as is. "
            "Make sure it serves the isolated load-test database.")
        return None
    if not (cfg.get("server") or {}).get("auto_start", True):
        raise SystemExit(f"No server on {base_url} and auto-start is disabled.")

    python, version = common.find_project_python()
    if not python:
        raise SystemExit("Project Python (Django) was not found to start the server.")
    database = (cfg.get("provision") or {}).get("database", "fpms_load")
    script = HERE / "start_target.ps1"
    log_path = run_dir / "server.log"
    handle = open(log_path, "ab")
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    proc = subprocess.Popen(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(script), "-ProjectRoot", str(PROJECT),
         "-Port", str(port), "-Database", database, "-PythonExe", python],
        cwd=str(PROJECT), stdout=handle, stderr=subprocess.STDOUT,
        creationflags=flags,
    )
    log(f"Starting the test server on {host}:{port} (pid {proc.pid}) ...")
    wait = int((cfg.get("server") or {}).get("wait_seconds", 120))
    if not wait_health(base_url, cfg["target"].get("health_path", "/health"),
                       wait, proc):
        kill_tree(proc.pid)
        tail = ""
        try:
            tail = "\n".join(log_path.read_text(
                encoding="utf-8", errors="replace").splitlines()[-20:])
        except OSError:
            pass
        print(tail)
        raise SystemExit("The server did not answer /health within the timeout.")
    log("Server is ready.")
    return proc


# ---------------------------------------------------------------------------
# MySQL tuning (raise max_connections for the run, restore afterwards)
# ---------------------------------------------------------------------------

def tune_mysql(cfg):
    safety = cfg.get("safety") or {}
    if not safety.get("tune_mysql_max_connections", True):
        return None
    try:
        import pymysql
    except ImportError:
        return None
    floor = int(safety.get("mysql_max_connections_floor", 500))
    settings = common.db_settings()
    try:
        conn = pymysql.connect(
            host=settings["host"], port=settings["port"],
            user=settings["user"], password=settings["password"],
            connect_timeout=5, autocommit=True)
        with conn.cursor() as cur:
            cur.execute("SHOW GLOBAL VARIABLES LIKE 'max_connections'")
            current = int(cur.fetchone()[1])
            if current < floor:
                cur.execute(f"SET GLOBAL max_connections = {floor}")
                log(f"MySQL max_connections: {current} -> {floor} (temporarily)")
                conn.close()
                return current
            conn.close()
            return None
    except Exception as error:
        log(f"Could not set MySQL max_connections: {error}")
        return None


def restore_mysql(original):
    if original is None:
        return
    try:
        import pymysql
        settings = common.db_settings()
        conn = pymysql.connect(
            host=settings["host"], port=settings["port"],
            user=settings["user"], password=settings["password"],
            connect_timeout=5, autocommit=True)
        with conn.cursor() as cur:
            cur.execute(f"SET GLOBAL max_connections = {int(original)}")
        conn.close()
        log(f"MySQL max_connections restored to {original}.")
    except Exception as error:
        log(f"Could not restore max_connections: {error}")


# ---------------------------------------------------------------------------
# Monitor
# ---------------------------------------------------------------------------

def start_monitor(cfg, scenario_dir, seconds):
    monitor_cfg = cfg.get("monitor") or {}
    if not monitor_cfg.get("enabled", True):
        return None
    out = scenario_dir / "monitor.csv"
    summary = scenario_dir / "monitor.json"
    processes = monitor_cfg.get("processes") or {}
    cmd = [
        sys.executable, str(HERE / "monitor.py"),
        "--out", str(out), "--summary", str(summary),
        "--duration", str(int(seconds) + 45),
        "--interval", str(monitor_cfg.get("interval_s", 2)),
        "--base-url", cfg["target"]["base_url"],
        "--health-path", cfg["target"].get("health_path", "/health"),
        "--disk-path", str(PROJECT),
        "--django-process", *processes.get(
            "django", ["python", "python.exe", "python3"]),
        "--mysql-process", *processes.get(
            "mysql", ["mysqld", "mysqld.exe"]),
    ]
    if not (monitor_cfg.get("mysql") or {}).get("enabled", True):
        cmd.append("--no-mysql")
    handle = open(scenario_dir / "monitor.log", "ab")
    return subprocess.Popen(cmd, cwd=str(HERE), stdout=handle,
                            stderr=subprocess.STDOUT)


def stop_monitor(proc):
    if proc is None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Locust stage
# ---------------------------------------------------------------------------

def locust_env(cfg, stage, tokens, timeout):
    env = os.environ.copy()
    env.update({
        "FPMS_GROUPS": ",".join(stage["groups"]),
        "FPMS_TOKENS": str(tokens),
        "FPMS_TIMEOUT": str(timeout),
        "FPMS_PACING_MIN": str(cfg["http"].get("pacing_min_s", 1)),
        "FPMS_PACING_MAX": str(cfg["http"].get("pacing_max_s", 3)),
        "FPMS_TAG": stage["name"],
        "FPMS_WRITES": "1" if stage["writes"] else "0",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUNBUFFERED": "1",
    })
    if stage.get("machine_tokens"):
        env["FPMS_MACHINE_TOKENS"] = str(common.machine_tokens_path())
    return env


def read_stats(prefix):
    path = Path(str(prefix) + "_stats.csv")
    if not path.exists():
        return None, []
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    aggregated = next((row for row in rows
                       if row.get("Name") == "Aggregated"), None)
    return aggregated, rows


def number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def run_stage(cfg, stage, scenario_dir, tokens, timeout):
    stage_dir = scenario_dir / "stages" / stage["name"]
    stage_dir.mkdir(parents=True, exist_ok=True)
    prefix = stage_dir / "locust"
    log_path = stage_dir / "locust.log"

    cmd = [
        sys.executable, "-m", "locust",
        "-f", str(HERE / stage.get("locust_file", "locustfile.py")),
        "--headless",
        "-u", str(stage["users"]),
        "-r", str(stage["spawn_rate"]),
        "-t", f"{stage['duration_s']}s",
        "--host", cfg["target"]["base_url"],
        "--csv", str(prefix),
        "--csv-full-history",
        "--only-summary",
        "--loglevel", "WARNING",
    ]
    log(f">>> {stage['name']}: users={stage['users']} "
        f"duration={common.human_duration(stage['duration_s'])} "
        f"rate={stage['spawn_rate']} writes={'yes' if stage['writes'] else 'no'}")
    started = time.monotonic()
    exit_code = None
    timed_out = False
    with open(log_path, "wb") as handle:
        proc = subprocess.Popen(
            cmd, cwd=str(HERE), env=locust_env(cfg, stage, tokens, timeout),
            stdout=handle, stderr=subprocess.STDOUT)
        try:
            exit_code = proc.wait(timeout=stage["duration_s"] + 240)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            proc.wait()
    elapsed = round(time.monotonic() - started, 1)

    aggregated, rows = read_stats(prefix)
    meta = {
        "name": stage["name"],
        "label": stage["label"],
        "users": stage["users"],
        "duration_s": stage["duration_s"],
        "spawn_rate": stage["spawn_rate"],
        "groups": stage["groups"],
        "writes": stage["writes"],
        "exit_code": exit_code,
        "timed_out": timed_out,
        "elapsed_s": elapsed,
        "skipped": False,
        "requests": int(number(aggregated.get("Request Count"))) if aggregated else 0,
        "failures": int(float(aggregated.get("Failure Count", 0))) if aggregated else 0,
        "rps": number(aggregated.get("Requests/s")) if aggregated else 0,
        "avg_ms": number(aggregated.get("Average Response Time")) if aggregated else 0,
        "p95_ms": number(aggregated.get("95%")) if aggregated else 0,
        "p99_ms": number(aggregated.get("99%")) if aggregated else 0,
    }
    meta["fail_pct"] = round(
        meta["failures"] / meta["requests"] * 100, 2) if meta["requests"] else 0
    (stage_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"<<< {stage['name']}: requests={meta['requests']} "
        f"failures={meta['failures']} ({meta['fail_pct']}%) "
        f"rps={meta['rps']:.1f} avg={meta['avg_ms']:.0f}ms "
        f"p95={meta['p95_ms']:.0f}ms")
    return meta


def stage_exceeded(meta, cfg):
    stop = (cfg.get("safety") or {}).get("stop") or {}
    if not meta or not meta.get("requests"):
        return False, ""
    if meta["fail_pct"] > float(stop.get("error_rate_pct", 20)):
        return True, f"error rate {meta['fail_pct']}%"
    if meta["p95_ms"] > float(stop.get("p95_ms", 10000)):
        return True, f"p95 {meta['p95_ms']:.0f}ms"
    return False, ""


# ---------------------------------------------------------------------------
# Scenario
# ---------------------------------------------------------------------------

def scenario_duration(stages):
    total = sum(stage["duration_s"] for stage in stages)
    total += 15 * max(0, len(stages) - 1)
    return total


def run_scenario(cfg, key, run_dir, tokens, args):
    test = cfg["tests"][key]
    stages = expand_stages(key, test)
    scenario_dir = run_dir / key
    scenario_dir.mkdir(parents=True, exist_ok=True)
    log(common.header(key))

    monitor = start_monitor(cfg, scenario_dir, scenario_duration(stages))
    health_failures = 0
    stop_reason = ""
    executed = []
    try:
        for index, stage in enumerate(stages):
            reason = stage_skip_reason(stage, cfg, args.allow_high_load)
            if reason:
                log(f"~ {stage['name']} skipped: {reason}")
                stage_dir = scenario_dir / "stages" / stage["name"]
                stage_dir.mkdir(parents=True, exist_ok=True)
                (stage_dir / "meta.json").write_text(
                    json.dumps({"name": stage["name"], "skipped": True,
                                "reason": reason, "users": stage["users"]},
                               ensure_ascii=False, indent=2), encoding="utf-8")
                continue
            meta = run_stage(cfg, stage, scenario_dir, tokens,
                             args.timeout or cfg["safety"].get("http_timeout_s", 60))
            executed.append(meta)
            exceeded, why = stage_exceeded(meta, cfg)
            if exceeded:
                stop_reason = f"{stage['name']}: {why}"
                log(f"Stop gate: {stop_reason}")
                break
            if not health_ok(cfg["target"]["base_url"],
                             cfg["target"].get("health_path", "/health")):
                health_failures += 1
                log(f"/health check failed ({health_failures})")
                if health_failures >= int(
                        ((cfg.get("safety") or {}).get("stop") or {})
                        .get("consecutive_health_failures", 3)):
                    stop_reason = "consecutive /health failures"
                    break
            else:
                health_failures = 0
            if index < len(stages) - 1:
                time.sleep(10)
    finally:
        stop_monitor(monitor)

    (scenario_dir / "scenario.json").write_text(json.dumps({
        "test": key,
        "label": test.get("label", ""),
        "stages": len(stages),
        "executed": len(executed),
        "stop_reason": stop_reason,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    if stop_reason:
        log(f"Scenario stopped: {stop_reason}")

    report = subprocess.run(
        [sys.executable, str(HERE / "report.py"),
         "--dir", str(scenario_dir), "--config", cfg["_path"]],
        cwd=str(HERE), capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    if report.returncode != 0:
        log("Could not generate the report:")
        print(report.stdout[-2000:])
        print(report.stderr[-2000:])
    else:
        for line in report.stdout.strip().splitlines()[-6:]:
            log(line)


# ---------------------------------------------------------------------------
# Doctor / list
# ---------------------------------------------------------------------------

def doctor(cfg):
    common.print_section("Readiness check (Doctor)")
    problems = []

    def check(label, ok, detail=""):
        mark = "OK" if ok else "MISSING"
        print(f"  [{mark:7}] {label:<22} {detail}")
        if not ok:
            problems.append(label)

    check("Python", sys.version_info >= (3, 10),
          f"{sys.version.split()[0]} at {sys.executable}")
    for module in ("locust", "psutil", "yaml", "pymysql"):
        try:
            __import__(module)
            check(module, True, "installed")
        except ImportError:
            check(module, False, "run RUN_LOAD_TESTS.bat to install it")
    check("config.yaml", Path(cfg["_path"]).exists(), cfg["_path"])
    base_url = cfg["target"]["base_url"]
    check("host", common.host_allowed(base_url, cfg.get("safety") or {}),
          base_url)
    python, version = common.find_project_python()
    check("project Python", python is not None,
          f"{python} (Django {version})" if python else ".venv not found")
    tokens = common.tokens_path(cfg)
    rows = common.load_json(tokens, [])
    check("tokens file", bool(rows), f"{len(rows)} tokens in {tokens}"
          if rows else f"missing ({tokens}) - created on first run")
    _scheme, host, port = common.parse_base_url(base_url)
    running = port_open(host, port)
    check("server", running or common.is_local_host(host),
          f"listening on {host}:{port}" if running else
          ("the runner will start it" if common.is_local_host(host)
           else "remote server - make sure it runs"))
    database = (cfg.get("provision") or {}).get("database", "fpms_load")
    check("isolated database", database.endswith("_load"),
          f"{database}" if database.endswith("_load")
          else f"{database} - writes will be disabled (must end with _load)")
    try:
        import pymysql
        settings = common.db_settings()
        conn = pymysql.connect(host=settings["host"], port=settings["port"],
                               user=settings["user"],
                               password=settings["password"],
                               connect_timeout=3)
        conn.close()
        check("MySQL", True, f"{settings['host']}:{settings['port']}")
    except Exception as error:
        check("MySQL", False, common.redact(str(error)))

    print()
    if problems:
        print("Missing: " + ", ".join(problems))
        return 1
    print("Everything needed is available. Run RUN_LOAD_TESTS.bat without "
          "arguments to open the menu.")
    return 0


def print_list(cfg):
    print(common.header("Scenarios and stages"))
    for key in cfg["run_all_order"]:
        test = cfg["tests"].get(key)
        if not test:
            continue
        stages = expand_stages(key, test)
        total = scenario_duration(stages)
        print(f"\n{key} "
              f"({len(stages)} stages, ~{common.human_duration(total)})")
        for stage in stages:
            print(f"    {stage['name']:<24} users={stage['users']:<4} "
                  f"{common.human_duration(stage['duration_s']):<10} "
                  f"rate={stage['spawn_rate']:<4} "
                  f"{'write' if stage['writes'] else ''}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="FPMS load-testing runner", add_help=True)
    parser.add_argument("--config", default=None)
    parser.add_argument("--tokens", default=None)
    parser.add_argument("--test", default=None)
    parser.add_argument("--tests", default=None,
                        help="comma separated scenario keys")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--profile", default=None,
                        choices=["quick", "standard", "full"])
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--allow-high-load", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--no-monitor", action="store_true")
    parser.add_argument("--no-server", action="store_true")
    parser.add_argument("--keep-server", action="store_true")
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument("--provision", action="store_true")
    parser.add_argument("--rebuild-db", action="store_true")
    parser.add_argument("--timeout", type=float, default=None)
    return parser.parse_args(argv)


def select_tests(cfg, args):
    if args.test:
        keys = [args.test]
    elif args.tests:
        keys = [key.strip() for key in args.tests.split(",") if key.strip()]
    elif args.all:
        keys = list(cfg["run_all_order"])
    elif args.profile:
        keys = list((cfg.get("profiles") or {}).get(args.profile, []))
    else:
        keys = list((cfg.get("profiles") or {}).get("quick", []))
    unknown = [key for key in keys if key not in (cfg.get("tests") or {})]
    if unknown:
        raise SystemExit(f"Unknown scenario: {', '.join(unknown)}")
    return keys


def confirm_target(cfg, args):
    base_url = cfg["target"]["base_url"]
    safety = cfg.get("safety") or {}
    if not common.host_allowed(base_url, safety):
        raise SystemExit(
            f"Target refused: {base_url}. Add it to allowed_hosts or enable "
            "allow_other_hosts deliberately.")
    if not safety.get("confirm_before_start", True) or args.yes:
        return
    print(f"\nTarget: {base_url}")
    print("Make sure this is a test server, not production. Type yes to continue: ", end="")
    try:
        answer = input()
    except EOFError:
        raise SystemExit("No interactive input; use --yes for automation.")
    if answer.strip().lower() not in ("yes", "y"):
        raise SystemExit("Run cancelled.")


def main(argv=None):
    common.ensure_utf8_console()
    args = parse_args(argv)
    cfg = common.load_config(args.config)
    if args.tokens:
        os.environ["FPMS_TOKENS"] = args.tokens
    tokens = common.tokens_path(cfg)

    if args.list:
        print_list(cfg)
        return 0
    if args.doctor:
        return doctor(cfg)

    keys = select_tests(cfg, args)
    if not args.dry_run:
        confirm_target(cfg, args)

    planned = []
    for key in keys:
        for stage in expand_stages(key, cfg["tests"][key]):
            planned.append((key, stage))
    max_users = max((stage["users"] for _key, stage in planned), default=0)
    high = int((cfg.get("safety") or {}).get("high_load_users", 100))
    if max_users >= high and not args.allow_high_load and not args.dry_run:
        print(f"Highest planned load is {max_users} users; stages >= {high} "
              "will be skipped without --allow-high-load.")

    if args.dry_run:
        print(common.header("Preview only (dry run)"))
        for key, stage in planned:
            reason = stage_skip_reason(stage, cfg, args.allow_high_load)
            mark = f"skipped: {reason}" if reason else "will run"
            print(f"  {key:<16} {stage['name']:<24} "
                  f"users={stage['users']:<4} "
                  f"{common.human_duration(stage['duration_s'])} - {mark}")
        print(f"\nTotal: {len(planned)} stages, "
              f"~{common.human_duration(sum(s['duration_s'] for _k, s in planned))}")
        return 0

    run_dir = RESULTS / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    snapshot = {key: value for key, value in cfg.items() if key != "_path"}
    common.save_json(run_dir / "config_snapshot.json", snapshot)
    log(f"Results folder: {run_dir}")

    if args.provision or args.rebuild_db or not tokens.exists():
        provision_args = [sys.executable, str(HERE / "provision.py"),
                          "--config", cfg["_path"]]
        if args.rebuild_db:
            provision_args.append("--rebuild")
        log("Preparing the load-test database and tokens ...")
        result = subprocess.run(provision_args, cwd=str(HERE))
        if result.returncode != 0:
            raise SystemExit("Provisioning failed.")
        if not tokens.exists():
            raise SystemExit(f"Tokens file is missing: {tokens}")

    needs_machine_tokens = any(
        cfg["tests"][key].get("machine_tokens") for key in keys)
    if needs_machine_tokens and not common.machine_tokens_path().exists():
        log("Preparing machine API tokens ...")
        result = subprocess.run(
            [sys.executable, str(HERE / "provision.py"),
             "--config", cfg["_path"], "--machine-tokens"], cwd=str(HERE))
        if result.returncode != 0:
            raise SystemExit("Machine-token provisioning failed.")

    server = None
    mysql_original = tune_mysql(cfg) if not args.no_server else None
    wrote_database = False
    try:
        if not args.no_server:
            server = start_server(cfg, run_dir)
        for key in keys:
            if cfg["tests"][key].get("writes"):
                wrote_database = True
            run_scenario(cfg, key, run_dir, tokens, args)

        log("Generating the overall report ...")
        subprocess.run(
            [sys.executable, str(HERE / "report.py"),
             "--summary", str(run_dir), "--config", cfg["_path"]],
            cwd=str(HERE))
        summary_path = run_dir / "summary.html"
        if summary_path.exists() and not args.no_open:
            try:
                os.startfile(summary_path)  # noqa: S606 - user asked for a report
            except (AttributeError, OSError):
                pass
        log(f"Done. Results in {run_dir}")
    finally:
        if server is not None and not args.keep_server:
            kill_tree(server.pid)
            log("Test server stopped.")
        restore_mysql(mysql_original)
        if wrote_database and not args.no_reset:
            log("Rebuilding the load-test database after the write tests ...")
            subprocess.run(
                [sys.executable, str(HERE / "provision.py"),
                 "--config", cfg["_path"], "--rebuild", "--quiet"],
                cwd=str(HERE))
            # Machine tokens belong to the users that were just recreated.
            common.machine_tokens_path().unlink(missing_ok=True)
            log("Load-test database cleaned and tokens regenerated for the "
                "next run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
