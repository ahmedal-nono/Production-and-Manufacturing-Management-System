"""Prepare the isolated load-test database and JWT token pool.

Steps (all against fpms_load, never the development database):
  1. create the database (or drop and recreate it with --rebuild)
  2. run Django migrations
  3. seed the feed-mill demo data when the database is empty
  4. create lt-### users and write their JWT access tokens

Usage:
    python provision.py                 # create/keep the database, refresh tokens
    python provision.py --rebuild       # drop, migrate, seed, tokens
    python provision.py --tokens-only
    python provision.py --verify
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import common

HERE = common.HERE
PROJECT = common.PROJECT_ROOT


def log(message):
    print(f"[provision] {message}", flush=True)


def run(cmd, env=None, cwd=None, timeout=1200, quiet=False):
    if not quiet:
        log("$ " + " ".join(str(part) for part in cmd))
    proc = subprocess.run(
        [str(part) for part in cmd], cwd=str(cwd or PROJECT), env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        tail = "\n".join(output.strip().splitlines()[-40:])
        print(tail)
        raise SystemExit(f"command failed ({proc.returncode}): {cmd[0]} ...")
    if not quiet and output.strip():
        for line in output.strip().splitlines()[-20:]:
            print("   " + common.redact(line))
    return output


def django_env(database):
    env = os.environ.copy()
    env["DB_NAME"] = database
    env.setdefault("SECRET_KEY", common.LOAD_SECRET_KEY)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def role_counts(config):
    provision = config.get("provision") or {}
    mix = provision.get("role_mix") or {"operator": 40, "supervisor": 22,
                                        "quality_control_inspector": 15,
                                        "production_planner": 10,
                                        "quality_control_manager": 5,
                                        "production_manager": 5,
                                        "admin": 3}
    total = int(provision.get("token_count", 260))
    min_admin = int(provision.get("min_admin_tokens", 2))
    weights = {name: float(weight) for name, weight in mix.items()
               if float(weight) > 0}
    total = max(total, len(weights))
    weight_sum = sum(weights.values())
    counts = {name: max(1, round(weight / weight_sum * total))
              for name, weight in weights.items()}
    counts["admin"] = max(counts.get("admin", 0), min_admin)
    diff = total - sum(counts.values())
    largest = max(counts, key=lambda name: counts[name])
    counts[largest] += diff
    if counts[largest] < 1:
        counts[largest] = 1
    return counts


def roles_argument(counts):
    return ",".join(f"{name}={count}" for name, count in counts.items())


def verify_tokens(path, expected_total=None):
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"tokens file not found: {path}")
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise SystemExit("tokens file is empty or malformed")
    for index, row in enumerate(rows):
        if not row.get("token") or not row.get("role") or not row.get("user_id"):
            raise SystemExit(f"token row {index} is missing token/role/user_id")
    counts = {}
    for row in rows:
        counts[row["role"]] = counts.get(row["role"], 0) + 1
    if expected_total and len(rows) != expected_total:
        raise SystemExit(
            f"tokens file has {len(rows)} rows, expected {expected_total}")
    log(f"tokens OK: {len(rows)} ({path.name})")
    for role, number in sorted(counts.items()):
        log(f"   {role}: {number}")
    return rows


def main(argv=None):
    common.ensure_utf8_console()
    parser = argparse.ArgumentParser(description="FPMS load-test provisioning")
    parser.add_argument("--config", default=None)
    parser.add_argument("--python", default=None,
                        help="Python of the Django project")
    parser.add_argument("--rebuild", action="store_true",
                        help="drop and recreate the load database")
    parser.add_argument("--tokens-only", action="store_true")
    parser.add_argument("--machine-tokens", action="store_true",
                        help="Also write machine API tokens for the load tests")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    config = common.load_config(args.config)
    database = (config.get("provision") or {}).get("database", "fpms_load")
    tokens_file = common.tokens_path(config)
    counts = role_counts(config)

    if args.verify:
        verify_tokens(tokens_file)
        return 0

    python = args.python or common.find_project_python()[0]
    if not python:
        raise SystemExit(
            "Project Python (Django) was not found. Enable .venv or pass --python.")

    if not args.tokens_only:
        log(f"database: {database}")
        create_cmd = [python, HERE / "django_support" / "create_db.py",
                      "--database", database]
        if args.rebuild:
            create_cmd.append("--drop")
            tokens_file.unlink(missing_ok=True)
        run(create_cmd, env=django_env(database), quiet=args.quiet)

        env = django_env(database)
        run([python, PROJECT / "manage.py", "migrate", "--noinput"],
            env=env, quiet=args.quiet)

        state_output = run(
            [python, HERE / "django_support" / "load_users.py", "state"],
            env=env, quiet=True)
        state = json.loads(state_output.strip().splitlines()[-1])
        log("database state: " + json.dumps(state, ensure_ascii=False))
        if not state.get("orders"):
            log("seeding the feed-mill demo data (first run)...")
            run([python, PROJECT / "manage.py", "seed_feed_demo"],
                env=env, quiet=args.quiet, timeout=1800)

    log("creating load-test users and JWT tokens...")
    run([python, HERE / "django_support" / "load_users.py", "tokens",
         "--out", tokens_file, "--roles", roles_argument(counts)],
        env=django_env(database), quiet=True)
    verify_tokens(tokens_file, sum(counts.values()))

    if args.machine_tokens:
        machine_count = int(
            (config.get("provision") or {}).get("machine_token_count", 12))
        machine_out = HERE / "machine_tokens.local.json"
        log("creating machine API tokens for the load scenarios...")
        run([python, HERE / "django_support" / "machine_tokens.py",
             "--out", machine_out, "--count", str(machine_count)],
            env=django_env(database), quiet=True)
        rows = json.loads(machine_out.read_text(encoding="utf-8"))
        log(f"machine tokens OK: {len(rows)} ({machine_out.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
