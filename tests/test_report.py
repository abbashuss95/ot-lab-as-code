import io
from pathlib import Path

import openpyxl

from otlab import report
from otlab.alerts import load_folder

SAMPLES = Path(__file__).resolve().parent.parent / "samples/logs"


def test_sample_run_is_fully_detected():
    result = report.analyse(load_folder(SAMPLES))
    assert all(r["suricata"] and r["zeek"] for r in result["rows"])
    assert result["from_hmi"] == [] and result["unknown"] == []


def test_excel_opens_and_has_the_three_sheets():
    data = report.build_xlsx(report.analyse(load_folder(SAMPLES)))
    wb = openpyxl.load_workbook(io.BytesIO(data))
    assert wb.sheetnames == ["Coverage", "OTCC controls", "Alerts"]
    assert wb["Coverage"].max_row == 5
    assert wb["Coverage"]["H2"].value == "Detected by Suricata and Zeek"


def test_empty_run_says_so():
    result = report.analyse([])
    assert all(r["verdict"].startswith("No alert seen") for r in result["rows"])
    assert "No alerts yet" in report.build_html(result, "now", "test")


def test_only_lab_notices_count_as_alerts():
    from otlab.alerts import from_zeek_notice

    assert from_zeek_notice({"ts": 1.0, "note": "CaptureLoss::Too_Little_Traffic", "msg": "Only observed 0 TCP ACKs"}) is None
    assert from_zeek_notice({"ts": 1.0, "note": "OTLab::Listen_Only_Command", "msg": "x"})["detection"] == "zeek:OTLab::Listen_Only_Command"
