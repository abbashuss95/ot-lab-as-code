import re
from pathlib import Path

from otlab import intruder
from otlab.catalog import ANY_SCENARIO, ATTACK_ICS, DETECTIONS, OTCC, SCENARIOS

ROOT = Path(__file__).resolve().parent.parent
RULES = (ROOT / "sensors/suricata/ot-lab.rules").read_text()
ZEEK = (ROOT / "sensors/zeek/ot-lab.zeek").read_text()


def test_every_detection_exists_in_the_sensors():
    sids = set(re.findall(r"\bsid:(\d+);", RULES))
    for d in DETECTIONS:
        sensor, name = d.split(":", 1)
        if sensor == "suricata":
            assert name in sids, d
        else:
            assert re.search(rf"\b{name.split('::')[1]}\b", ZEEK), d
    assert sids == {d.split(":")[1] for d in DETECTIONS if d.startswith("suricata:")}


def test_scenarios_are_complete():
    assert [s["id"] for s in SCENARIOS] == list(intruder.RUNNERS)
    for s in SCENARIOS:
        assert all(t in ATTACK_ICS for t in s["attack"])
        assert all(d in DETECTIONS for d in s["detections"])
        assert any(d.startswith("suricata:") for d in s["detections"]) and any(d.startswith("zeek:") for d in s["detections"])
        for key in ("otcc_prevent", "otcc_detect", "otcc_respond"):
            assert all(c in OTCC for c in s.get(key, []))
        for key in ("title", "what", "impact", "see", "try", "grc"):
            assert s[key] and s[key + "_ar"], (s["id"], key)
    assert all(d in DETECTIONS for d in ANY_SCENARIO)


def test_addresses_agree_across_files():
    compose = (ROOT / "docker-compose.yml").read_text()
    suricata = (ROOT / "sensors/suricata/suricata.yaml").read_text()
    for ip in ("10.77.0.10", "10.77.0.20", "10.77.0.66"):
        assert ip in compose
    assert 'MODBUS_MASTERS: "[10.77.0.20]"' in suricata
    assert "{ 10.77.0.20 }" in ZEEK
