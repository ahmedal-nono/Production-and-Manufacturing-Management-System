"""Arabic HTML report for FPMS load runs.

Two modes:
    python report.py --dir <scenario results dir>   # one scenario report
    python report.py --summary <run dir>            # cross-scenario summary

Reads the raw Locust CSV files, the monitor JSON and the stage metadata;
writes report.html (and result.json for a scenario) next to the inputs.
No JavaScript, printable RTL layout, brand colours of FPMS.
"""

import argparse
import csv
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import common  # noqa: E402
import endpoints as ep  # noqa: E402

DEFAULT_THRESHOLDS = {"avg_ms": 1000, "p95_ms": 2000, "p99_ms": 5000,
                     "error_rate_pct": 1.0}

FAILURE_LABELS = {
    "timeout": "مهلة",
    "connection": "اتصال",
    "auth_or_permission_401": "مصادقة 401",
    "auth_or_permission_403": "صلاحية 403",
    "not_found": "غير موجود 404",
    "other": "أخرى",
}

VERDICT_PASS = "ناجح"
VERDICT_WARN = "لم يحقق الأهداف"
VERDICT_STOP = "متوقف أو غير مكتمل"

VERDICT_EN = {
    VERDICT_PASS: "passed",
    VERDICT_WARN: "below targets",
    VERDICT_STOP: "stopped/incomplete",
}

MISSING_LABELS = {
    "django_process": "عملية خادم Django لم تُعثر عليها (runserver/waitress)",
    "mysql_stats": "إحصاءات MySQL غير متاحة (تحقق من بيانات الاتصال)",
    "health_unreachable": "فحص /health لم يستجب",
}


def arabic_reason(reason):
    """Translate the runner's compact English reasons for the Arabic report."""
    if not reason:
        return reason
    match = re.search(r"over hard cap \((\d+)\)", reason)
    if match:
        return f"يتجاوز السقف الأقصى ({match.group(1)})"
    match = re.search(r"high load \((\d+) users\) needs confirmation", reason)
    if match:
        return f"حمل مرتفع ({match.group(1)} مستخدم) يحتاج تأكيدًا"
    reason = re.sub(r"error rate ([\d.]+)%", r"نسبة الفشل \1%", reason)
    reason = reason.replace("consecutive /health failures",
                            "فشل /health المتتالي")
    return reason


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def read_csv(path):
    try:
        with Path(path).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    except OSError:
        return []


def read_monitor(scenario_dir):
    return common.load_json(Path(scenario_dir) / "monitor.json", {}) or {}


def collect_stages(scenario_dir, thresholds):
    stages = []
    stages_dir = Path(scenario_dir) / "stages"
    for meta_path in sorted(stages_dir.glob("*/meta.json")):
        stage_dir = meta_path.parent
        meta = common.load_json(meta_path, {}) or {}
        rows = read_csv(stage_dir / "locust_stats.csv")
        aggregated = next((row for row in rows
                           if row.get("Name") == "Aggregated"), None)
        stage = {
            "name": meta.get("name", stage_dir.name),
            "label": meta.get("label", ""),
            "users": meta.get("users", 0),
            "duration_s": meta.get("duration_s", 0),
            "skipped": bool(meta.get("skipped")),
            "reason": meta.get("reason", ""),
            "stop_reason": "",
            "rows": rows,
            "ok": False,
            "reasons": [],
        }
        if aggregated:
            requests = int(number(aggregated.get("Request Count")))
            failures = int(number(aggregated.get("Failure Count")))
            stage.update({
                "requests": requests,
                "failures": failures,
                "fail_pct": round(failures / requests * 100, 2) if requests else 0,
                "rps": number(aggregated.get("Requests/s")),
                "avg": number(aggregated.get("Average Response Time")),
                "p50": number(aggregated.get("50%")),
                "p90": number(aggregated.get("90%")),
                "p95": number(aggregated.get("95%")),
                "p99": number(aggregated.get("99%")),
                "max": number(aggregated.get("Max Response Time")),
            })
            if requests <= 0:
                stage["reasons"].append("لا طلبات مسجّلة")
            if stage["fail_pct"] > thresholds["error_rate_pct"]:
                stage["reasons"].append(f"فشل {stage['fail_pct']}%")
            if stage["avg"] > thresholds["avg_ms"]:
                stage["reasons"].append(f"متوسط {stage['avg']:.0f}ms")
            if stage["p95"] > thresholds["p95_ms"]:
                stage["reasons"].append(f"p95 {stage['p95']:.0f}ms")
            if stage["p99"] > thresholds["p99_ms"]:
                stage["reasons"].append(f"p99 {stage['p99']:.0f}ms")
            stage["ok"] = not stage["reasons"]
        else:
            stage.update({"requests": 0, "failures": 0, "fail_pct": 0,
                          "rps": 0, "avg": 0, "p50": 0, "p90": 0,
                          "p95": 0, "p99": 0, "max": 0})
            if not stage["skipped"]:
                stage["reasons"].append("لا ملف إحصاءات")
        stages.append(stage)
    return stages


def aggregate_by(stages, key_of, label_of):
    data = {}
    for stage in stages:
        if stage["skipped"]:
            continue
        for row in stage["rows"]:
            name = row.get("Name")
            if not name or name == "Aggregated":
                continue
            requests = int(number(row.get("Request Count")))
            if requests <= 0:
                continue
            key = key_of(name)
            entry = data.setdefault(key, {
                "requests": 0, "failures": 0, "avg": 0.0, "p95": 0.0,
                "p99": 0.0})
            entry["requests"] += requests
            entry["failures"] += int(number(row.get("Failure Count")))
            for metric, column in (("avg", "Average Response Time"),
                                   ("p95", "95%"), ("p99", "99%")):
                entry[metric] += number(row.get(column)) * requests
    result = []
    for key, entry in data.items():
        count = entry["requests"] or 1
        result.append({
            "key": key,
            "label": label_of(key),
            "requests": entry["requests"],
            "failures": entry["failures"],
            "fail_pct": round(entry["failures"] / count * 100, 2),
            "avg": round(entry["avg"] / count, 1),
            "p95": round(entry["p95"] / count, 1),
            "p99": round(entry["p99"] / count, 1),
        })
    result.sort(key=lambda item: item["p95"], reverse=True)
    return result


def classify_failure(error):
    text = (error or "").lower()
    if "timeout" in text or "timed out" in text:
        return "timeout"
    if "connection" in text or "refused" in text or "reset" in text:
        return "connection"
    match = re.search(r"http (\d{3})", text)
    if match:
        code = match.group(1)
        if code.startswith("5"):
            return f"server_{code}"
        if code in ("401", "403"):
            return f"auth_or_permission_{code}"
        if code == "404":
            return "not_found"
        return f"client_{code}"
    return "other"


def failure_label(key):
    if key in FAILURE_LABELS:
        return FAILURE_LABELS[key]
    if key.startswith("server_"):
        return f"خطأ خادم {key.split('_')[1]}"
    if key.startswith("client_"):
        return f"خطأ عميل {key.split('_')[1]}"
    return key


def collect_failures(stages):
    data = {}
    for stage in stages:
        if stage["skipped"]:
            continue
        path = Path(stage.get("_dir", "")) / "locust_failures.csv"
        for row in read_csv(path):
            name = row.get("Name", "")
            error = row.get("Error", "")
            occurrences = int(number(row.get("Occurrences"), 1))
            kind = classify_failure(error)
            entry = data.setdefault((name, kind), {
                "name": name, "kind": kind, "error": error,
                "occurrences": 0})
            entry["occurrences"] += occurrences
    result = sorted(data.values(), key=lambda item: item["occurrences"],
                    reverse=True)
    return result


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

CSS = """
:root { --brand:#C2410C; --ink:#1E293B; --muted:#64748B; --line:#E2E8F0;
        --ok:#15803D; --warn:#B45309; --bad:#B91C1C; --bg:#F8FAFC; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Tahoma, Arial, sans-serif; color: var(--ink);
       background: var(--bg); margin: 0; padding: 24px; direction: rtl; }
main { max-width: 1100px; margin: 0 auto; background: #fff;
       border: 1px solid var(--line); border-radius: 14px; padding: 32px; }
h1 { color: var(--brand); margin: 0 0 4px; font-size: 26px; }
h2 { border-bottom: 2px solid var(--brand); padding-bottom: 6px;
     margin-top: 34px; font-size: 19px; }
h3 { margin: 22px 0 8px; font-size: 16px; }
.meta { color: var(--muted); font-size: 13px; margin-bottom: 18px; }
.note { background: #FFF7ED; border-right: 4px solid var(--brand);
        padding: 10px 14px; border-radius: 6px; margin: 16px 0;
        font-size: 14px; }
.warn { background: #FEF2F2; border-right-color: var(--bad); }
table { width: 100%; border-collapse: collapse; margin: 10px 0 18px;
        font-size: 13.5px; }
th { background: var(--ink); color: #fff; padding: 8px 10px;
     text-align: right; font-weight: 600; }
td { padding: 7px 10px; border-bottom: 1px solid var(--line); }
tbody tr:nth-child(even) { background: #F1F5F9; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 99px;
         font-size: 12px; font-weight: 700; color: #fff; }
.pass { background: var(--ok); } .warnb { background: var(--warn); }
.fail { background: var(--bad); } .skip { background: var(--muted); }
.bar { position: relative; background: #FFEDD5; border-radius: 4px;
       height: 18px; min-width: 120px; }
.bar span { position: absolute; inset-inline-start: 0; top: 0; bottom: 0;
            background: var(--brand); border-radius: 4px; }
.bar b { position: relative; z-index: 1; font-size: 11px; padding: 0 6px;
         line-height: 18px; color: var(--ink); }
.grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(160px,1fr));
        gap: 10px; margin: 12px 0; }
.card { border: 1px solid var(--line); border-radius: 10px; padding: 12px;
        background: #fff; }
.card small { color: var(--muted); display: block; }
.card b { font-size: 20px; }
.footer { color: var(--muted); font-size: 12px; margin-top: 30px;
          border-top: 1px solid var(--line); padding-top: 10px; }
a { color: var(--brand); }
"""


def esc(value):
    return html.escape(str(value if value is not None else ""))


def badge(text, css_class):
    return f'<span class="badge {css_class}">{esc(text)}</span>'


def verdict_class(verdict):
    return {VERDICT_PASS: "pass", VERDICT_WARN: "warnb"}.get(verdict, "fail")


def bar(value, maximum):
    width = 0 if not maximum else min(100, max(2, value / maximum * 100))
    return (f'<div class="bar"><span style="width:{width:.0f}%"></span>'
            f'<b>{value:,.0f}</b></div>')


def page(title, subtitle, body):
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>{CSS}</style>
</head>
<body><main>
<h1>{esc(title)}</h1>
<div class="meta">{esc(subtitle)}</div>
{body}
<div class="footer">أُنشئ آليًا بواسطة load-testing/report.py - FPMS</div>
</main></body></html>"""


# ---------------------------------------------------------------------------
# Scenario report
# ---------------------------------------------------------------------------

def load_config(config_path):
    try:
        return common.load_config(config_path)
    except Exception:
        return {}


def scenario_thresholds(cfg):
    thresholds = dict(DEFAULT_THRESHOLDS)
    thresholds.update((cfg.get("thresholds") or {}))
    return thresholds


def render_scenario(scenario_dir, cfg):
    scenario_dir = Path(scenario_dir)
    thresholds = scenario_thresholds(cfg)
    stages = collect_stages(scenario_dir, thresholds)
    for stage in stages:
        stage["_dir"] = str(scenario_dir / "stages" / stage["name"])
    scenario_meta = common.load_json(scenario_dir / "scenario.json", {}) or {}
    stop_reason = scenario_meta.get("stop_reason", "")
    monitor = read_monitor(scenario_dir)

    executed = [s for s in stages if not s["skipped"]]
    ran = [s for s in executed if s.get("requests", 0) > 0]
    worst_p95 = max((s.get("p95", 0) for s in ran), default=0)
    max_fail = max((s.get("fail_pct", 0) for s in ran), default=0)
    max_users = max((s.get("users", 0) for s in stages), default=0)

    if stop_reason or not ran or any(not s["skipped"] and s.get("requests", 0) <= 0
                                     for s in stages):
        verdict = VERDICT_STOP
    elif all(s["ok"] for s in ran):
        verdict = VERDICT_PASS
    else:
        verdict = VERDICT_WARN

    base_url = ((cfg.get("target") or {}).get("base_url") or "")
    same_machine = ""
    try:
        _scheme, host, _port = common.parse_base_url(base_url)
        if common.is_local_host(host):
            same_machine = (
                "المولّد والخادم على الجهاز نفسه: الأرقام تصف هذا الجهاز "
                "ولا تمثل قدرة خادم إنتاج منفصل.")
    except ValueError:
        pass

    body = []
    body.append(
        f'<p>الحكم: {badge(verdict, verdict_class(verdict))}</p>')
    body.append('<div class="grid">'
                f'<div class="card"><small>أعلى مستخدمين</small><b>{max_users}</b></div>'
                f'<div class="card"><small>أسوأ p95</small><b>{worst_p95:,.0f} ms</b></div>'
                f'<div class="card"><small>أعلى فشل</small><b>{max_fail:,.1f}%</b></div>'
                f'<div class="card"><small>المراحل</small><b>{len(ran)}/{len(stages)}</b></div>'
                '</div>')
    if same_machine:
        body.append(f'<div class="note">{esc(same_machine)}</div>')
    if stop_reason:
        body.append(
            f'<div class="note warn">توقف مبكر: {esc(arabic_reason(stop_reason))}</div>')

    # per stage
    body.append("<h2>المراحل</h2>")
    if not stages:
        body.append("<p>لا مراحل مسجّلة.</p>")
    else:
        max_p95 = max((s.get("p95", 0) for s in ran), default=1) or 1
        rows = []
        for stage in stages:
            if stage["skipped"]:
                rows.append(
                    f'<tr><td>{esc(stage["name"])}</td><td>{stage["users"]}</td>'
                    f'<td colspan="8">{badge("متخطّى", "skip")} '
                    f'{esc(arabic_reason(stage["reason"]))}</td></tr>')
                continue
            rows.append(
                "<tr>"
                f'<td>{esc(stage["name"])}</td>'
                f'<td>{stage["users"]}</td>'
                f'<td>{stage["requests"]:,}</td>'
                f'<td>{stage["fail_pct"]:.1f}%</td>'
                f'<td>{stage["rps"]:.1f}</td>'
                f'<td>{stage["avg"]:.0f}</td>'
                f'<td>{bar(stage["p95"], max_p95)}</td>'
                f'<td>{stage["p99"]:.0f}</td>'
                f'<td>{badge("ناجح", "pass") if stage["ok"] else badge("تجاوز", "warnb")}'
                f'{("<br><small>" + esc("، ".join(stage["reasons"])) + "</small>") if stage["reasons"] else ""}'
                '</td></tr>')
        body.append(
            "<table><thead><tr><th>المرحلة</th><th>مستخدمون</th><th>طلبات</th>"
            "<th>فشل</th><th>RPS</th><th>متوسط ms</th><th>p95 ms</th>"
            "<th>p99 ms</th><th>الحكم</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>")

    # groups
    groups = aggregate_by(
        stages, ep.group_for_name,
        lambda key: ep.GROUP_LABELS.get(key, key))
    if groups:
        body.append("<h2>حسب المجموعة</h2>")
        body.append(
            "<p><small>قيم p95/p99 لكل مجموعة تقديرية (متوسط موزون بعدد "
            "الطلبات) لأن Locust يحسبها لكل مسار على حدة.</small></p>")
        rows = "".join(
            f'<tr><td>{esc(g["label"])}</td><td>{g["requests"]:,}</td>'
            f'<td>{g["fail_pct"]:.1f}%</td><td>{g["avg"]:.0f}</td>'
            f'<td>{g["p95"]:.0f}</td><td>{g["p99"]:.0f}</td></tr>'
            for g in groups)
        body.append(
            "<table><thead><tr><th>المجموعة</th><th>طلبات</th><th>فشل</th>"
            "<th>متوسط ms</th><th>p95 ms</th><th>p99 ms</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")

    # slowest endpoints
    slow = [item for item in aggregate_by(
        stages, lambda name: name, lambda name: name)
        if item["requests"] >= 10][:15]
    if slow:
        body.append("<h2>أبطأ المسارات (p95)</h2>")
        rows = "".join(
            f'<tr><td dir="ltr" style="text-align:left">{esc(s["label"])}</td>'
            f'<td>{s["requests"]:,}</td><td>{s["fail_pct"]:.1f}%</td>'
            f'<td>{s["avg"]:.0f}</td><td>{s["p95"]:.0f}</td>'
            f'<td>{s["p99"]:.0f}</td></tr>'
            for s in slow)
        body.append(
            "<table><thead><tr><th>المسار</th><th>طلبات</th><th>فشل</th>"
            "<th>متوسط ms</th><th>p95 ms</th><th>p99 ms</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")

    # failures
    failures = collect_failures(stages)
    body.append("<h2>الأخطاء</h2>")
    if failures:
        rows = "".join(
            f'<tr><td dir="ltr" style="text-align:left">{esc(f["name"])}</td>'
            f'<td>{esc(failure_label(f["kind"]))}</td>'
            f'<td dir="ltr" style="text-align:left"><small>{esc(f["error"][:160])}</small></td>'
            f'<td>{f["occurrences"]}</td></tr>'
            for f in failures[:25])
        body.append(
            "<table><thead><tr><th>المسار</th><th>التصنيف</th><th>الرسالة</th>"
            f"<th>التكرار</th></tr></thead><tbody>{rows}</tbody></table>")
    else:
        body.append("<p>لا أخطاء مسجّلة.</p>")

    # server resources
    body.append("<h2>موارد الخادم</h2>")
    if monitor:
        body.append(
            '<div class="grid">'
            f'<div class="card"><small>CPU متوسط / أقصى</small><b>{monitor.get("cpu_avg", 0)}% / {monitor.get("cpu_max", 0)}%</b></div>'
            f'<div class="card"><small>ذاكرة مستخدمة (أقصى)</small><b>{monitor.get("ram_max_mb", 0):,.0f} MB</b></div>'
            f'<div class="card"><small>اتصالات MySQL (أقصى)</small><b>{monitor.get("mysql_conn_max", 0)}</b></div>'
            f'<div class="card"><small>استعلامات/ث (أقصى)</small><b>{monitor.get("mysql_qps_max", 0)}</b></div>'
            f'<div class="card"><small>زمن /health p95</small><b>{monitor.get("health_p95_ms", 0)} ms</b></div>'
            f'<div class="card"><small>خيوط Django (أقصى)</small><b>{monitor.get("django_threads_max", 0)}</b></div>'
            '</div>')
        if monitor.get("missing"):
            body.append('<div class="note">بيانات ناقصة: '
                        + esc("؛ ".join(MISSING_LABELS.get(item, item)
                                        for item in monitor["missing"]))
                        + "</div>")
        if monitor.get("cpu_max", 0) >= 85:
            body.append(
                '<div class="note warn">المعالج مشبع تقريبًا ('
                f'{monitor.get("cpu_max")}%): قد تكون النتائج محدودة بقدرة '
                "جهاز المولّد أكثر من الخادم.</div>")
    else:
        body.append("<p>لم تُجمع عيّنات موارد.</p>")

    # missing data
    notes = []
    if not cfg:
        notes.append("config.yaml لم يُقرأ، استُخدمت القيم الافتراضية للأهداف.")
    if not any(s.get("users", 0) >= 100 for s in ran):
        notes.append("لم تُنفَّذ أي مرحلة بحمل مرتفع (100+).")
    if notes:
        body.append("<h2>ملاحظات</h2><ul>"
                    + "".join(f"<li>{esc(note)}</li>" for note in notes)
                    + "</ul>")

    title = f'تقرير {scenario_meta.get("test", scenario_dir.name)}'
    subtitle = (f'{scenario_meta.get("label", "")} - '
                f'{datetime.now().strftime("%Y-%m-%d %H:%M")} - '
                f'الهدف {base_url}')
    output = page(title, subtitle, "\n".join(body))
    (scenario_dir / "report.html").write_text(output, encoding="utf-8")

    result = {
        "test": scenario_meta.get("test", scenario_dir.name),
        "label": scenario_meta.get("label", ""),
        "verdict": verdict,
        "stop_reason": stop_reason,
        "max_users": max_users,
        "worst_p95": round(worst_p95, 1),
        "max_fail_pct": max_fail,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "stages": [
            {key: stage.get(key) for key in
             ("name", "users", "requests", "failures", "fail_pct", "rps",
              "avg", "p95", "p99", "ok", "skipped", "reason")}
            for stage in stages],
    }
    common.save_json(scenario_dir / "result.json", result)
    print(f'{result["test"]}: {VERDICT_EN.get(verdict, verdict)} '
          f'(worst p95 {worst_p95:.0f}ms)')
    return result


# ---------------------------------------------------------------------------
# Summary report
# ---------------------------------------------------------------------------

def previous_run(current_run):
    results = current_run.parent
    candidates = []
    for path in results.iterdir():
        if not path.is_dir() or path == current_run:
            continue
        if (path / "summary.json").exists():
            candidates.append(path)
    return max(candidates, default=None)


def render_summary(run_dir, cfg):
    run_dir = Path(run_dir)
    entries = []
    for result_path in sorted(run_dir.glob("*/result.json")):
        result = common.load_json(result_path, {}) or {}
        result["_dir"] = result_path.parent.name
        entries.append(result)

    previous = previous_run(run_dir)
    previous_data = {}
    if previous:
        previous_data = (common.load_json(previous / "summary.json", {})
                         or {}).get("tests", {})

    if not entries:
        verdict = VERDICT_STOP
    elif all(entry.get("verdict") == VERDICT_PASS for entry in entries):
        verdict = VERDICT_PASS
    elif any(entry.get("verdict") == VERDICT_STOP for entry in entries):
        verdict = VERDICT_STOP
    else:
        verdict = VERDICT_WARN

    body = [f'<p>الحكم الإجمالي: {badge(verdict, verdict_class(verdict))}</p>']

    body.append("<h2>السيناريوهات</h2>")
    rows = []
    for entry in entries:
        rows.append(
            "<tr>"
            f'<td><a href="{esc(entry["_dir"])}/report.html">'
            f'{esc(entry.get("test"))}</a></td>'
            f'<td>{esc(entry.get("label", ""))}</td>'
            f'<td>{badge(entry.get("verdict", ""), verdict_class(entry.get("verdict", "")))}</td>'
            f'<td>{entry.get("max_users", 0)}</td>'
            f'<td>{entry.get("worst_p95", 0):,.0f}</td>'
            f'<td>{entry.get("max_fail_pct", 0):.1f}%</td>'
            "</tr>")
    body.append(
        "<table><thead><tr><th>السيناريو</th><th>الوصف</th><th>الحكم</th>"
        "<th>أعلى مستخدمين</th><th>أسوأ p95 ms</th><th>أعلى فشل</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>")

    if previous_data:
        body.append("<h2>مقارنة بالتشغيل السابق</h2>")
        rows = []
        for entry in entries:
            old = previous_data.get(entry.get("test"))
            if not old:
                continue
            old_p95 = number(old.get("worst_p95"))
            new_p95 = number(entry.get("worst_p95"))
            delta = new_p95 - old_p95
            arrow = "أسرع" if delta < -1 else ("أبطأ" if delta > 1 else "مماثل")
            rows.append(
                f'<tr><td>{esc(entry.get("test"))}</td>'
                f'<td>{old_p95:,.0f}</td><td>{new_p95:,.0f}</td>'
                f'<td>{delta:+,.0f}</td><td>{arrow}</td></tr>')
        body.append(
            "<table><thead><tr><th>السيناريو</th><th>p95 سابق</th>"
            "<th>p95 حالي</th><th>الفرق</th><th>الاتجاه</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>")
    else:
        body.append("<p><small>لا تشغيل سابق للمقارنة.</small></p>")

    # notes
    notes = []
    for entry in entries:
        if entry.get("verdict") != VERDICT_PASS:
            notes.append(f'{entry.get("test")}: {entry.get("verdict")}'
                         + (f' - {entry["stop_reason"]}'
                            if entry.get("stop_reason") else ""))
    if notes:
        body.append("<h2>ملاحظات</h2><ul>"
                    + "".join(f"<li>{esc(note)}</li>" for note in notes)
                    + "</ul>")

    output = page(
        "التقرير الإجمالي لاختبارات حمل FPMS",
        f'{run_dir.name} - {datetime.now().strftime("%Y-%m-%d %H:%M")}',
        "\n".join(body))
    (run_dir / "summary.html").write_text(output, encoding="utf-8")
    common.save_json(run_dir / "summary.json", {
        "run": run_dir.name,
        "verdict": verdict,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tests": {
            entry.get("test"): {
                "verdict": entry.get("verdict"),
                "worst_p95": entry.get("worst_p95"),
                "max_fail_pct": entry.get("max_fail_pct"),
                "max_users": entry.get("max_users"),
            } for entry in entries},
    })
    print(f"summary: {VERDICT_EN.get(verdict, verdict)} ({len(entries)} scenarios)")
    return verdict


def main(argv=None):
    common.ensure_utf8_console()
    parser = argparse.ArgumentParser(description="FPMS load report")
    parser.add_argument("--dir", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    cfg = load_config(args.config) if args.config else {}
    if args.summary:
        render_summary(Path(args.summary), cfg)
        return 0
    if args.dir:
        render_scenario(Path(args.dir), cfg)
        return 0
    parser.error("need --dir or --summary")
    return 2


if __name__ == "__main__":
    sys.exit(main())
