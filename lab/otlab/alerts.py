"""Read alerts from Suricata (eve.json) and Zeek (notice.log) and put them in one simple shape.

Both sensors write one JSON object per line. This module turns them into:

    {"time": 1735111234.5, "sensor": "suricata", "rule": "9000201",
     "message": "...", "src": "10.77.0.66", "dst": "10.77.0.10",
     "detection": "suricata:9000201"}
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from .catalog import detection_id


def _suricata_time(text: str) -> float:
    # 2026-12-25T08:30:01.123456+0000
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()


def from_suricata(record: dict) -> dict | None:
    if record.get("event_type") != "alert":
        return None
    alert = record.get("alert", {})
    event = {
        "time": _suricata_time(record["timestamp"]),
        "sensor": "suricata",
        "rule": str(alert.get("signature_id")),
        "message": alert.get("signature", ""),
        "src": record.get("src_ip", ""),
        "dst": record.get("dest_ip", ""),
    }
    event["detection"] = detection_id(event)
    return event


def from_zeek_notice(record: dict) -> dict | None:
    note = record.get("note")
    # Only the lab's own notices. Zeek's built-in ones (such as capture loss) are not attacks.
    if not note or not note.startswith("OTLab::"):
        return None
    event = {
        "time": float(record["ts"]),
        "sensor": "zeek",
        "rule": note,
        "message": record.get("msg", ""),
        "src": record.get("src") or record.get("id.orig_h", ""),
        "dst": record.get("dst") or record.get("id.resp_h", ""),
    }
    event["detection"] = detection_id(event)
    return event


class _Follower:
    """Reads a growing file from where it stopped last time. Copes with the file being recreated."""

    def __init__(self, path: Path):
        self.path = path
        self.offset = 0
        self.inode = None
        self.partial = b""

    def new_lines(self) -> list[str]:
        try:
            st = self.path.stat()
        except FileNotFoundError:
            return []
        if st.st_ino != self.inode or st.st_size < self.offset:
            self.inode, self.offset, self.partial = st.st_ino, 0, b""
        if st.st_size == self.offset:
            return []
        with self.path.open("rb") as fh:
            fh.seek(self.offset)
            data = self.partial + fh.read()
            self.offset = fh.tell()
        *lines, self.partial = data.split(b"\n")
        return [line.decode("utf-8", "replace") for line in lines if line.strip()]


class AlertReader:
    """Collects alerts from the sensor log folders. Call poll() as often as you like."""

    def __init__(self, suricata_dir: str | os.PathLike, zeek_dir: str | os.PathLike):
        self.suricata_dir = Path(suricata_dir)
        self.zeek_dir = Path(zeek_dir)
        self._eve = _Follower(self.suricata_dir / "eve.json")
        self._notice = _Follower(self.zeek_dir / "notice.log")
        self.alerts: list[dict] = []
        self.cleared_at = 0.0

    def poll(self) -> list[dict]:
        for line in self._eve.new_lines():
            self._add(line, from_suricata)
        for line in self._notice.new_lines():
            self._add(line, from_zeek_notice)
        return self.alerts

    def _add(self, line: str, parse) -> None:
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            return
        event = parse(record)
        if event:
            self.alerts.append(event)

    def visible(self) -> list[dict]:
        return [a for a in self.alerts if a["time"] >= self.cleared_at]

    def sensor_seen(self) -> dict[str, float | None]:
        """When each sensor last wrote anything (file modification time), for the HMI's health lights."""
        out: dict[str, float | None] = {}
        for name, folder in (("suricata", self.suricata_dir), ("zeek", self.zeek_dir)):
            times = [p.stat().st_mtime for p in folder.glob("*") if p.is_file()] if folder.is_dir() else []
            out[name] = max(times) if times else None
        return out


def load_folder(folder: str | os.PathLike) -> list[dict]:
    """Read saved logs (suricata/eve.json and zeek/notice.log under one folder), oldest first."""
    folder = Path(folder)
    reader = AlertReader(folder / "suricata", folder / "zeek")
    return sorted(reader.poll(), key=lambda a: (a["time"], a["sensor"], a["rule"]))
