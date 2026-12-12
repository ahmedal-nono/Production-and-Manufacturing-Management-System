"""Shared helpers for the FPMS load-testing harness.

Nothing here talks to the network or the database: it only handles paths,
configuration, .env parsing, secret redaction and small formatting helpers
used by the runner, monitor and report.
"""

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
DEFAULT_CONFIG = HERE / "config.yaml"
DEFAULT_TOKENS = HERE / "tokens.local.json"

# Used by the isolated load-test server and by token generation so the JWT
# signatures match. Never a production secret.
LOAD_SECRET_KEY = (
    "loadtest-only-secret-key-do-not-use-in-production-0123456789")


# ---------------------------------------------------------------------------
# .env parsing (the same simple KEY=VALUE format Django's settings.py reads)
# ---------------------------------------------------------------------------

def load_env_file(path):
    values = {}
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return values
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def merged_env():
    """load-testing/.env, then the project .env, then the real environment."""
    values = load_env_file(PROJECT_ROOT / ".env")
    values.update(load_env_file(HERE / ".env"))
    values.update({k: v for k, v in os.environ.items() if v})
    return values


def db_settings():
    """Database connection details, without printing any secret."""
    env = merged_env()

    def pick(*names, default=""):
        for name in names:
            value = env.get(name)
            if value:
                return value
        return default

    return {
        "host": pick("FPMS_DB_HOST", "DB_HOST", default="127.0.0.1"),
        "port": int(pick("FPMS_DB_PORT", "DB_PORT", default="3306")),
        "user": pick("FPMS_DB_USER", "DB_USER", default="root"),
        "password": pick("FPMS_DB_PASSWORD", "DB_PASSWORD"),
        "name": pick("FPMS_DB_NAME", "DB_NAME", default="fpms"),
    }


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def load_config(path=None):
    import yaml

    path = Path(path or os.environ.get("FPMS_CONFIG") or DEFAULT_CONFIG)
    with path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    config["_path"] = str(path)
    return config


def tokens_path(config=None):
    env = os.environ.get("FPMS_TOKENS")
    if env:
        return Path(env)
    if config:
        name = (config.get("tokens") or {}).get("file")
        if name:
            return (HERE / name).resolve()
    return DEFAULT_TOKENS


def machine_tokens_path():
    return Path(os.environ.get("FPMS_MACHINE_TOKENS")
                or HERE / "machine_tokens.local.json")


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError, OSError):
        return default


# ---------------------------------------------------------------------------
# Secrets
# ---------------------------------------------------------------------------

_REDACTIONS = (
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]+"), r"\1***"),
    (re.compile(r"(?i)((?:access|refresh|api)[_-]?token\"?\s*[:=]\s*\"?)[^\",\s]+"), r"\1***"),
    (re.compile(r"(?i)(\"token\"\s*:\s*\")[^\"]+"), r"\1***"),
    (re.compile(r"(?i)((?:password|passwd|secret)\"?\s*[:=]\s*\"?)[^\",\s]+"), r"\1***"),
)


def redact(text):
    """Mask tokens/passwords before anything reaches a log or a report."""
    if text is None:
        return ""
    text = str(text)
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------

def parse_duration(value):
    """'90s' / '2m' / '1h' / 90 -> seconds."""
    if isinstance(value, (int, float)):
        return int(value)
    match = re.match(r"^\s*(\d+(?:\.\d+)?)\s*([smh]?)\s*$", str(value))
    if not match:
        raise ValueError(f"unsupported duration: {value!r}")
    amount = float(match.group(1))
    unit = match.group(2) or "s"
    return int(amount * {"s": 1, "m": 60, "h": 3600}[unit])


def human_duration(seconds):
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes, rest = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {rest}s" if rest else f"{minutes}m"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m" if minutes else f"{hours}h"


def parse_base_url(url):
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if not parsed.scheme or not parsed.hostname:
        raise ValueError(f"invalid base_url: {url!r}")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return parsed.scheme, parsed.hostname, port


def is_local_host(hostname):
    return hostname in ("127.0.0.1", "localhost", "::1", "0.0.0.0")


def host_allowed(url, safety):
    _, hostname, _ = parse_base_url(url)
    allowed = safety.get("allowed_hosts") or []
    return hostname in allowed or bool(safety.get("allow_other_hosts"))


def header(title):
    line = "=" * 72
    return f"{line}\n{title}\n{line}"


def print_section(title):
    print()
    print(header(title))


def find_project_python(project_root=PROJECT_ROOT):
    """Locate a Python interpreter that can import Django for this project."""
    import subprocess

    candidates = []
    explicit = os.environ.get("FPMS_PYTHON")
    if explicit:
        candidates.append(explicit)
    if os.name == "nt":
        candidates.append(str(Path(project_root) / ".venv" / "Scripts" / "python.exe"))
    else:
        candidates.append(str(Path(project_root) / ".venv" / "bin" / "python"))
        candidates.append(str(Path(project_root) / ".venv" / "bin" / "python3"))
    candidates.extend(["python", "python3"])

    for candidate in candidates:
        try:
            probe = subprocess.run(
                [candidate, "-c", "import django, sys; print(sys.version.split()[0])"],
                capture_output=True, text=True, timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if probe.returncode == 0:
            return candidate, probe.stdout.strip()
    return None, None


def python_supports(executable, module):
    import subprocess

    try:
        probe = subprocess.run([executable, "-c", f"import {module}"],
                               capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return probe.returncode == 0


def ensure_utf8_console():
    """Arabic output on a Windows console without UnicodeEncodeError."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
