"""Build the lab report: which scenarios were detected, by which sensor, and which OTCC controls apply.

Used by the HMI (http://localhost:8080/report) and from the command line on saved logs:

    python -m otlab.report samples/logs -o examples
"""

from __future__ import annotations

import argparse
import html
from datetime import datetime, timezone
from pathlib import Path

from . import xlsx
from .alerts import load_folder
from .catalog import ANY_SCENARIO, ATTACK_ICS, DETECTIONS, HMI_IP, OTCC, SCENARIOS, attack_url


def _utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def analyse(alerts: list[dict]) -> dict:
    """Work out, per scenario, what each sensor caught."""
    by_detection: dict[str, list[dict]] = {}
    for a in alerts:
        if a.get("detection"):
            by_detection.setdefault(a["detection"], []).append(a)
    rows = []
    for s in SCENARIOS:
        hits = {d: by_detection.get(d, []) for d in s["detections"]}
        suricata = any(v for d, v in hits.items() if d.startswith("suricata:"))
        zeek = any(v for d, v in hits.items() if d.startswith("zeek:"))
        first = min((a["time"] for v in hits.values() for a in v), default=None)
        if suricata and zeek:
            verdict = "Detected by Suricata and Zeek"
        elif suricata or zeek:
            verdict = "Detected by " + ("Suricata" if suricata else "Zeek") + " only"
        else:
            verdict = "No alert seen (not run yet, or missed)"
        rows.append({"scenario": s, "hits": hits, "suricata": suricata, "zeek": zeek, "first": first, "verdict": verdict})
    from_hmi = [a for a in alerts if a.get("src") == HMI_IP]
    unknown = [a for a in alerts if not a.get("detection")]
    return {
        "rows": rows,
        "alerts": alerts,
        "from_hmi": from_hmi,
        "unknown": unknown,
        "any": {d: by_detection.get(d, []) for d in ANY_SCENARIO},
    }


def _scenarios_for(detection: str | None) -> str:
    if detection in ANY_SCENARIO:
        return "any"
    return ", ".join(str(s["number"]) for s in SCENARIOS if detection in s["detections"]) or "-"


def build_xlsx(result: dict) -> bytes:
    coverage = [
        [
            "#",
            "Scenario",
            "What happened",
            "ATT&CK for ICS",
            "Expected detections",
            "Suricata",
            "Zeek",
            "Result",
            "OTCC: would prevent",
            "OTCC: would detect",
            "In plain words (GRC)",
            "بالعربي",
        ]
    ]
    for r in result["rows"]:
        s = r["scenario"]
        coverage.append(
            [
                s["number"],
                s["title"],
                s["what"],
                "\n".join(f"{t} {ATTACK_ICS[t]}" for t in s["attack"]),
                "\n".join(f"{d}: {DETECTIONS[d]}" for d in s["detections"]),
                "yes" if r["suricata"] else "no",
                "yes" if r["zeek"] else "no",
                r["verdict"],
                "\n".join(f"{c} {OTCC[c]}" for c in s["otcc_prevent"]),
                "\n".join(f"{c} {OTCC[c]}" for c in s["otcc_detect"] + s.get("otcc_respond", [])),
                s["grc"],
                s["grc_ar"],
            ]
        )
    controls = [["OTCC control", "Paraphrased title (not the official text)", "Role", "Scenarios"]]
    roles: dict[tuple[str, str], list[str]] = {}
    for s in SCENARIOS:
        for key, role in (("otcc_prevent", "prevent"), ("otcc_detect", "detect"), ("otcc_respond", "respond")):
            for c in s.get(key, []):
                roles.setdefault((c, role), []).append(str(s["number"]))
    for (c, role), nums in sorted(roles.items(), key=lambda kv: ([int(x) for x in kv[0][0].split("-")], kv[0][1])):
        controls.append([c, OTCC[c], role, ", ".join(nums)])
    alerts = [["Time (UTC)", "Sensor", "Rule", "Message", "Source", "Destination", "Scenario"]]
    for a in result["alerts"]:
        alerts.append(
            [_utc(a["time"]), a["sensor"], a["rule"], a["message"], a["src"], a["dst"], _scenarios_for(a.get("detection"))]
        )
    return xlsx.workbook(
        [
            ("Coverage", [4, 30, 50, 34, 50, 10, 10, 26, 50, 50, 50, 50], coverage),
            ("OTCC controls", [14, 70, 10, 12], controls),
            ("Alerts", [22, 10, 34, 56, 14, 14, 10], alerts),
        ]
    )


CSS = """
body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;margin:0;background:#f6f7f9;color:#1b1f24}
main{max-width:1100px;margin:auto;padding:24px}
h1{font-size:24px;margin:0 0 4px} h2{font-size:18px;margin:28px 0 8px}
.sub{color:#59636e;margin:0 0 16px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.card{background:#fff;border:1px solid #d8dee4;border-radius:10px;padding:14px}
.card h3{margin:0 0 6px;font-size:15px}
.ok{color:#1a7f37;font-weight:600} .part{color:#9a6700;font-weight:600} .no{color:#59636e;font-weight:600}
table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #d8dee4;font-size:13.5px}
th,td{border-bottom:1px solid #e5e9ed;padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eef2f6}
.ar{direction:rtl;text-align:right;color:#3b434b}
code{font-size:12.5px;background:#eef2f6;padding:1px 4px;border-radius:4px}
a{color:#0b5cad}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
.tw table{min-width:720px}
@media (max-width:600px){main{padding:14px}}
@media print{
@page{size:A4 landscape;margin:12mm}
body{background:#fff}
main{max-width:none;padding:0}
.tw{overflow:visible}
.tw table{min-width:0}
td code{overflow-wrap:anywhere;word-break:break-all}
th{white-space:nowrap}
tr,.card{break-inside:avoid}
h2{break-after:avoid}
}
.note{font-size:13px;color:#59636e}
"""


def build_html(result: dict, generated: str, source: str) -> str:
    e = html.escape
    cards = []
    for r in result["rows"]:
        s = r["scenario"]
        cls = "ok" if r["suricata"] and r["zeek"] else "part" if r["suricata"] or r["zeek"] else "no"
        cards.append(
            f'<div class="card"><h3>{s["number"]}. {e(s["title"])}</h3>'
            f'<div class="{cls}">{e(r["verdict"])}</div>'
            f'<div class="ar">{e(s["title_ar"])}</div></div>'
        )
    rows = []
    for r in result["rows"]:
        s = r["scenario"]
        attack = "<br>".join(f'<a href="{attack_url(t)}">{t}</a> {e(ATTACK_ICS[t])}' for t in s["attack"])
        dets = "<br>".join(
            f"{'&#10003;' if r['hits'][d] else '&#10007;'} <code>{e(d)}</code> {e(DETECTIONS[d])}"
            + (f" ({len(r['hits'][d])})" if r["hits"][d] else "")
            for d in s["detections"]
        )
        prevent = "<br>".join(f"<b>{c}</b> {e(OTCC[c])}" for c in s["otcc_prevent"])
        detect = "<br>".join(f"<b>{c}</b> {e(OTCC[c])}" for c in s["otcc_detect"] + s.get("otcc_respond", []))
        rows.append(
            f"<tr><td>{s['number']}</td><td><b>{e(s['title'])}</b><br>{e(s['what'])}"
            f'<div class="ar">{e(s["what_ar"])}</div></td><td>{attack}</td><td>{dets}</td>'
            f"<td>{prevent}</td><td>{detect}</td></tr>"
        )
    grc = "".join(
        f"<tr><td>{r['scenario']['number']}</td><td>{e(r['scenario']['grc'])}</td>"
        f'<td class="ar">{e(r["scenario"]["grc_ar"])}</td></tr>'
        for r in result["rows"]
    )
    alerts = (
        "".join(
            f"<tr><td>{_utc(a['time'])}</td><td>{e(a['sensor'])}</td><td><code>{e(a['rule'])}</code></td>"
            f"<td>{e(a['message'])}</td><td>{e(a['src'])}</td><td>{e(a['dst'])}</td><td>{_scenarios_for(a.get('detection'))}</td></tr>"
            for a in result["alerts"]
        )
        or '<tr><td colspan="7">No alerts yet. Run a scenario from the intruder page.</td></tr>'
    )
    hmi = len(result["from_hmi"])
    baseline = (
        '<p class="ok">Normal operation from the HMI raised no alerts.</p>'
        if not hmi
        else f'<p class="part">{hmi} alert(s) came from the approved HMI ({HMI_IP}). Those are false positives to tune.</p>'
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OT lab report</title><link rel="icon" href="data:,"><style>{CSS}</style></head><body><main>
<h1>OT lab report: what the sensors caught</h1>
<p class="sub">Generated {e(generated)} from {e(source)}. {len(result["alerts"])} alerts in total.</p>
<p class="ar">تقرير المختبر: لكل سيناريو هجوم، هل كشفه Suricata وZeek، ووش ضوابط OTCC اللي كانت بتمنعه أو تكشفه.</p>
<div class="cards">{"".join(cards)}</div>
{baseline}
<h2>Scenarios, detections and controls</h2>
<div class="tw"><table><tr><th>#</th><th>What happened</th><th>ATT&amp;CK for ICS</th><th>Detections (count)</th><th>OTCC: would prevent</th><th>OTCC: would detect or recover</th></tr>
{"".join(rows)}</table></div>
<p class="note">OTCC titles are short paraphrases from the otcc-mapping project, not the official text. Read the NCA document before relying on a control.
ATT&amp;CK IDs follow ATT&amp;CK for ICS v20.</p>
<h2>For GRC: the finding in plain words</h2>
<div class="tw"><table><tr><th>#</th><th>Finding</th><th class="ar">بالعربي</th></tr>{grc}</table></div>
<h2>All alerts</h2>
<div class="tw"><table><tr><th>Time</th><th>Sensor</th><th>Rule</th><th>Message</th><th>Source</th><th>Destination</th><th>Scenario</th></tr>{alerts}</table></div>
</main></body></html>
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build the lab report from saved sensor logs")
    parser.add_argument("logs", help="folder with suricata/eve.json and zeek/notice.log")
    parser.add_argument("-o", "--out", default="output")
    parser.add_argument("--generated", help="text for the 'generated' line (default: now)")
    args = parser.parse_args(argv)
    alerts = load_folder(args.logs)
    result = analyse(alerts)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    generated = args.generated or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (out / "lab-report.html").write_text(build_html(result, generated, args.logs), encoding="utf-8")
    (out / "lab-report.xlsx").write_bytes(build_xlsx(result))
    for r in result["rows"]:
        print(f"{r['scenario']['number']}. {r['scenario']['title']}: {r['verdict']}")
    print(f"Wrote {out / 'lab-report.html'} and {out / 'lab-report.xlsx'}")


if __name__ == "__main__":
    main()
