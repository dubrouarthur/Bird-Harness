"""Rotate public task names only. This module has no executor or eligibility list."""

import csv
import hashlib
import io
from pathlib import Path

from random20 import draw
from random40 import expansion

FILE = Path(__file__).with_name("schedule.csv")
WIDTHS = (11, 13, 13, 12, 12, 12, 12, 12)
SUITE = "deep-swe"


def groups(inventory):
    """Reuse the two registered cohorts and the original draw order for the tail."""
    first, second = expansion.groups(inventory)
    ranked = sorted(
        (row for row in inventory if row[0] == SUITE),
        key=lambda row: hashlib.sha256(
            bytes.fromhex(draw.SEED) + b"\0" + "\0".join(row).encode()
        ).digest(),
    )
    anchors = [row for row in first if row[0] == SUITE]
    added = [row for row in second if row[0] == SUITE]
    if len(anchors) != 11 or len(added) != WIDTHS[0] or ranked[:22] != anchors + added:
        raise ValueError("The fixed cohorts have changed")
    if len(ranked) != len(anchors) + sum(WIDTHS):
        raise ValueError("Unexpected DeepSWE population")
    start = len(anchors)
    rounds = []
    for width in WIDTHS:
        rounds.append(ranked[start : start + width])
        start += width
    return anchors, rounds


def plan():
    expansion.verify(expansion.HERE / "schedule.csv")
    anchors, rotating = groups(draw.inventory())
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(["stage", "cohort", "task", "attempt"])
    for stage, fresh in enumerate(rotating, 1):
        for cohort, group in (("fixed", anchors), ("rotating", fresh)):
            for attempt in (1, 2, 3):
                for _, task in group:
                    out.writerow([stage, cohort, task, attempt])
    return buf.getvalue()


def verify(path=FILE):
    if path.read_bytes() != plan().encode("utf-8"):
        raise ValueError("DeepSWE schedule differs from the original draw")


if __name__ == "__main__":
    verify()
    print(
        "Verified 8 panels, 108 distinct DeepSWE tasks, 555 planned attempts. No jobs started."
    )
