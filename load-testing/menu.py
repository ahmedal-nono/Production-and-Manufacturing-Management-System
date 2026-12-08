"""Interactive menu for the FPMS load-testing harness.

Double-click RUN_LOAD_TESTS.bat (or run it with runner arguments) and pick a
scenario. Every expensive choice asks for confirmation first.

The console is English on purpose: cmd.exe cannot render Arabic reliably.
The HTML report is Arabic.
"""

import subprocess
import sys

import common

HERE = common.HERE
RUNNER = HERE / "runner.py"


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def yes(prompt):
    return ask(prompt + " [yes/N]: ").lower() in ("yes", "y")


def call_runner(args):
    return subprocess.call([sys.executable, str(RUNNER), *args])


def max_users(cfg, keys):
    from runner import expand_stages

    return max((stage["users"] for key in keys
                for stage in expand_stages(key, cfg["tests"][key])),
               default=0)


def run_selection(cfg, keys, profile_label=""):
    if not keys:
        print("Nothing selected.")
        return
    print()
    print(f"Selected{profile_label}: " + ", ".join(keys))
    print(f"Target: {cfg['target']['base_url']}")
    if not yes("Is this a test environment (not production)?"):
        print("Cancelled.")
        return
    args = ["--yes"]
    high = int((cfg.get("safety") or {}).get("high_load_users", 100))
    if max_users(cfg, keys) >= high:
        if not yes(f"Load will reach {high}+ users. Continue?"):
            print("Cancelled.")
            return
        args.append("--allow-high-load")
    args += ["--tests", ",".join(keys)]
    call_runner(args)


def main(argv):
    common.ensure_utf8_console()
    if argv:
        from runner import main as runner_main
        return runner_main(argv)

    cfg = common.load_config()
    order = list(cfg.get("run_all_order") or [])
    tests = cfg.get("tests") or {}

    while True:
        print()
        print("=" * 68)
        print("  FPMS - Load and endurance tests")
        print(f"  Target: {cfg['target']['base_url']}")
        print("=" * 68)
        for index, key in enumerate(order, start=1):
            print(f"  {index:2}. {key}")
        print("   A. Run everything (full profile)")
        print("   Q. Quick profile (smoke + baseline)")
        print("   S. Standard profile")
        print("   D. Doctor (readiness check)")
        print("   L. List stages without running")
        print("   H. How to read the metrics")
        print("   0. Exit")
        choice = ask("Choice: ")

        if choice == "0":
            return 0
        if choice.lower() in ("a", "q", "s"):
            profile = {"a": "full", "q": "quick", "s": "standard"}[choice.lower()]
            keys = list((cfg.get("profiles") or {}).get(profile, []))
            run_selection(cfg, keys, f" ({profile})")
        elif choice.lower() == "d":
            call_runner(["--doctor"])
        elif choice.lower() == "l":
            call_runner(["--list"])
        elif choice.lower() == "h":
            print("""
  avg : mean response time - can hide bad outliers.
  p50 : median.
  p90 : 90% of requests were faster than this.
  p95 : the main user-experience indicator.
  p99 : worst 1% - exposes intermittent bottlenecks.
  RPS : requests per second (not the same as users).
  fail%: requests answered with 4xx/5xx or timed out.
  A stop gate protects the server; a success target judges performance -
  a run can pass the first and fail the second on purpose.
""")
        elif choice.isdigit() and 1 <= int(choice) <= len(order):
            run_selection(cfg, [order[int(choice) - 1]])
        else:
            print("Unknown choice.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
