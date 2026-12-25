"""The operator screen (HMI) on http://localhost:8080.

It is the only approved Modbus master in the lab: it reads the PLC once a second,
shows the tank, and shows the alerts that Suricata and Zeek raise. Its one button
that writes to the PLC, Restore normal, is ordinary operation and must not alert.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import plc, report
from .alerts import AlertReader
from .catalog import ANY_SCENARIO, SCENARIOS
from .modbus import DIAG_RESTART_COMMUNICATIONS, ModbusClient, ModbusError

WEB = Path(__file__).with_name("web")


class Hmi:
    def __init__(self, target: str, port: int, logs: Path):
        self.target, self.port, self.logs = target, port, logs
        self.reader = AlertReader(logs / "suricata", logs / "zeek")
        self.lock = threading.Lock()
        self.client: ModbusClient | None = None
        self.state: dict = {"connected": False}
        self.history: list[tuple[float, int]] = []
        self.last_ok = 0.0

    # -- reading the PLC -------------------------------------------------
    def _client(self) -> ModbusClient:
        if self.client is None:
            self.client = ModbusClient(self.target, self.port, timeout=1.5).connect()
        return self.client

    def poll_once(self) -> None:
        with self.lock:
            try:
                mb = self._client()
                coils = mb.read_coils(0, 3)
                inputs = mb.read_discrete_inputs(0, 4)
                holding = mb.read_holding_registers(0, 2)
                regs = mb.read_input_registers(0, 3)
            except (OSError, ModbusError, ConnectionError):
                if self.client:
                    self.client.close()
                self.client = None
                self.state = {**self.state, "connected": False}
                return
            now = time.time()
            self.last_ok = now
            self.state = {
                "connected": True,
                "level": regs[plc.IR_LEVEL],
                "inflow": regs[plc.IR_INFLOW],
                "outflow": regs[plc.IR_OUTFLOW],
                "auto": coils[plc.COIL_AUTO],
                "manual_pump": coils[plc.COIL_MANUAL_PUMP],
                "inlet_open": coils[plc.COIL_INLET_OPEN],
                "pump_running": inputs[plc.DI_PUMP_RUNNING],
                "high_alarm": inputs[plc.DI_HIGH_ALARM],
                "low_alarm": inputs[plc.DI_LOW_ALARM],
                "overflow": inputs[plc.DI_OVERFLOW],
                "start_level": holding[plc.HR_START_LEVEL],
                "stop_level": holding[plc.HR_STOP_LEVEL],
            }
            self.history.append((now, regs[plc.IR_LEVEL]))
            del self.history[:-180]

    def loop(self) -> None:
        while True:
            self.poll_once()
            self.reader.poll()
            time.sleep(1)

    # -- the one approved write ------------------------------------------
    def restore(self) -> str:
        with self.lock:
            if self.client:
                self.client.close()
                self.client = None
            try:
                # Leaves listen-only mode if an attacker forced it. Silent if it was silent.
                with ModbusClient(self.target, self.port, timeout=1.5) as mb:
                    mb.diagnostics(DIAG_RESTART_COMMUNICATIONS, expect_reply=False)
                    time.sleep(0.3)
                with ModbusClient(self.target, self.port, timeout=1.5) as mb:
                    mb.write_registers(plc.HR_START_LEVEL, [plc.DEFAULT_START_LEVEL, plc.DEFAULT_STOP_LEVEL])
                    mb.write_coil(plc.COIL_AUTO, True)
                    mb.write_coil(plc.COIL_MANUAL_PUMP, False)
                    mb.write_coil(plc.COIL_INLET_OPEN, True)
            except (OSError, ModbusError, ConnectionError) as exc:
                return f"Could not restore: {exc}"
        return "Restored: pump in automatic, start level 80 %, stop level 30 %, inlet open."

    # -- what the page shows ---------------------------------------------
    def snapshot(self) -> dict:
        now = time.time()
        alerts = []
        for a in self.reader.visible()[-60:]:
            scen = [s for s in SCENARIOS if a.get("detection") in s["detections"]]
            alerts.append(
                {
                    **a,
                    "scenario": scen[0]["number"] if scen else ("any" if a.get("detection") in ANY_SCENARIO else None),
                    "attack": scen[0]["attack"] if scen else [],
                }
            )
        sensors = {k: (None if v is None else round(now - v)) for k, v in self.reader.sensor_seen().items()}
        return {
            **self.state,
            "silent_for": None if self.state.get("connected") or not self.last_ok else round(now - self.last_ok),
            "history": [v for _, v in self.history],
            "alerts": list(reversed(alerts)),
            "sensors": sensors,
        }

    def report_result(self) -> dict:
        return report.analyse(sorted(self.reader.alerts, key=lambda a: a["time"]))

    def newest_capture(self) -> Path | None:
        files = sorted((self.logs / "suricata").glob("lab.pcap*"), key=lambda p: p.stat().st_mtime)
        return files[-1] if files else None


class _Handler(BaseHTTPRequestHandler):
    server_version = "hmi"

    def log_message(self, fmt, *args):
        pass

    @property
    def hmi(self) -> Hmi:
        return self.server.hmi  # type: ignore[attr-defined]

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data) -> None:
        self._send(200, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, (WEB / "hmi.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/state":
            self._json(self.hmi.snapshot())
        elif path == "/api/scenarios":
            self._json(SCENARIOS)
        elif path == "/api/report":
            result = self.hmi.report_result()
            self._json(
                {
                    "scenarios": [
                        {
                            "number": r["scenario"]["number"],
                            "id": r["scenario"]["id"],
                            "title": r["scenario"]["title"],
                            "suricata": r["suricata"],
                            "zeek": r["zeek"],
                            "verdict": r["verdict"],
                        }
                        for r in result["rows"]
                    ],
                    "alerts": result["alerts"],
                    "from_hmi": len(result["from_hmi"]),
                }
            )
        elif path == "/report":
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            body = report.build_html(self.hmi.report_result(), now, "the running lab").encode()
            self._send(200, body, "text/html; charset=utf-8")
        elif path == "/report.xlsx":
            body = report.build_xlsx(self.hmi.report_result())
            self._send(
                200,
                body,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                {"Content-Disposition": 'attachment; filename="ot-lab-report.xlsx"'},
            )
        elif path == "/capture.pcap":
            pcap = self.hmi.newest_capture()
            if not pcap:
                self._send(404, b"No capture yet. Suricata writes one once traffic flows.", "text/plain")
                return
            self._send(
                200,
                pcap.read_bytes(),
                "application/vnd.tcpdump.pcap",
                {"Content-Disposition": 'attachment; filename="ot-lab.pcap"'},
            )
        elif path == "/healthz":
            self._send(200, b"ok", "text/plain")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path == "/api/restore":
            self._json({"message": self.hmi.restore()})
        elif self.path == "/api/clear":
            self.hmi.reader.cleared_at = time.time()
            self._json({"message": "Alert list cleared. The report still has every alert."})
        else:
            self._send(404, b"not found", "text/plain")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Operator screen for the OT lab")
    parser.add_argument("--target", default="10.77.0.10")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--logs", default="/logs", help="folder with suricata/ and zeek/ log folders")
    parser.add_argument("--listen", default="0.0.0.0")
    parser.add_argument("--web-port", type=int, default=8080)
    args = parser.parse_args(argv)
    hmi = Hmi(args.target, args.port, Path(args.logs))
    threading.Thread(target=hmi.loop, daemon=True).start()
    httpd = ThreadingHTTPServer((args.listen, args.web_port), _Handler)
    httpd.hmi = hmi  # type: ignore[attr-defined]
    print(f"HMI on http://{args.listen}:{args.web_port}, reading PLC {args.target}:{args.port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
