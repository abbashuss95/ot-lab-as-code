"""Check that the whole lab works: run every scenario and confirm both sensors caught it.

    docker compose exec hmi python -m otlab.selftest

It uses the same buttons you would press: the intruder page's API and the HMI's
Restore button. It exits with code 1 if anything is missing, which is what CI checks.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request

HMI = "http://127.0.0.1:8080"
INTRUDER = "http://10.77.0.66:8081"


def _get(url: str):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)


def _post(url: str, timeout: float = 60):
    req = urllib.request.Request(url, method="POST", data=b"")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def wait_for(what: str, test, timeout: float) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if test():
                return True
        except OSError:
            pass
        time.sleep(1)
    print(f"  timed out waiting for {what}")
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run every scenario and check the sensors caught it")
    parser.add_argument("--baseline", type=float, default=20, help="seconds of normal traffic first (must stay quiet)")
    parser.add_argument("--watch", type=float, default=5, help="seconds to watch after each scenario")
    args = parser.parse_args(argv)
    ok = True

    print("1. Waiting for the PLC and both sensors ...")
    ok &= wait_for("the PLC", lambda: _get(HMI + "/api/state")["connected"], 60)
    ok &= wait_for(
        "Suricata and Zeek",
        lambda: all(v is not None and v < 40 for v in _get(HMI + "/api/state")["sensors"].values()),
        90,
    )
    before = len(_get(HMI + "/api/report")["alerts"])
    print(f"2. Normal operation for {args.baseline:.0f} s, including a Restore from the HMI (must raise no alert) ...")
    _post(HMI + "/api/restore")
    time.sleep(args.baseline)
    quiet = _get(HMI + "/api/report")
    new = quiet["alerts"][before:]
    if new:
        ok = False
        print(f"  FAIL: {len(new)} alert(s) during normal operation: {[a['message'] for a in new]}")
    else:
        print("  ok: no alerts")

    for scenario in _get(INTRUDER + "/api/scenarios"):
        result = _post(f"{INTRUDER}/api/run/{scenario['id']}")
        print(f"3.{scenario['number']} {scenario['title']}: {result['log'][-1]}")
        time.sleep(args.watch)
        _post(HMI + "/api/restore")
        time.sleep(2)

    print("4. Waiting for the sensors to write their last alerts ...")

    def all_detected() -> bool:
        return all(r["suricata"] and r["zeek"] for r in _get(HMI + "/api/report")["scenarios"])

    wait_for("every scenario to be detected by both sensors", all_detected, 30)
    report = _get(HMI + "/api/report")
    print()
    print(f"{'#':<3}{'Scenario':<56}{'Suricata':<10}{'Zeek':<6}")
    for r in report["scenarios"]:
        print(f"{r['number']:<3}{r['title']:<56}{'yes' if r['suricata'] else 'NO':<10}{'yes' if r['zeek'] else 'NO':<6}")
        ok &= r["suricata"] and r["zeek"]
    if report["from_hmi"]:
        ok = False
        print(f"FAIL: {report['from_hmi']} alert(s) came from the approved HMI")
    print()
    print("PASS: every scenario was caught by both sensors, and normal operation stayed quiet." if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
