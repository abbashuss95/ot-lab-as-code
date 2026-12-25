"""Check a printed PDF of the report: nothing cut off and nothing touching the paper's edge.

    python scripts/check_print.py lab-report.pdf

Fails if any character sits closer than 8 mm to an edge of the page, or if text that
must be in the report (every column heading and every scenario title) is missing,
which is what happens when a wide table is cut off at the right edge when printed.
Needs pdfplumber (pip install pdfplumber).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lab"))
from otlab.catalog import SCENARIOS  # noqa: E402

MM = 72 / 25.4
MARGIN = 8 * MM
REQUIRED = [
    "What happened",
    "ATT&CK for ICS",
    "Detections (count)",
    "OTCC: would prevent",
    "OTCC: would detect or recover",
    "Destination",
    "Scenario",
    *[s["title"] for s in SCENARIOS],
]


def main(path: str) -> int:
    problems, text = [], []
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            text.append(page.extract_text() or "")
            for c in page.chars:
                if not c["text"].strip():
                    continue
                if c["x0"] < MARGIN or c["x1"] > page.width - MARGIN or c["top"] < MARGIN or c["bottom"] > page.height - MARGIN:
                    problems.append(f"page {n}: '{c['text']}' at x={c['x0']:.0f}-{c['x1']:.0f}, y={c['top']:.0f}, too close to the edge")
                    break
    # Every word of every required phrase must appear whole. A table cut off at the edge,
    # or a heading broken in the middle of a word, leaves only part of it.
    words = set(re.findall(r"[\w&:()%.-]+", " ".join(text)))
    for phrase in REQUIRED:
        missing = [w for w in re.findall(r"[\w&:()%.-]+", phrase) if w not in words]
        if missing:
            problems.append(f"missing or cut off: {phrase!r} (no whole word {missing})")
    for p in problems:
        print("FAIL", p)
    print(f"{len(pdf.pages)} pages checked: {'OK' if not problems else f'{len(problems)} problem(s)'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
