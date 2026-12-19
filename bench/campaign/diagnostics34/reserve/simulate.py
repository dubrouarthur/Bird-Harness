"""Offline next-call arithmetic on the exported v033 trial totals. Never authorizes a request."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from pathlib import Path
import re

TRIALS = Path(__file__).resolve().parents[2] / "twelve/trials.csv"
SNAPSHOT = "a77d0f023aee2b41d506f73b2219df78d2cde3c0bd398251954714d3e1b3b4a7"

# Monetary units throughout are whole nano-USD. No cache discount for a future request.
INPUT = 1_048_576
OUTPUT = 393_216
INPUT_RATE, OUTPUT_RATE = 40, 300
INPUT_COST = INPUT * INPUT_RATE
FULL_COST = INPUT_COST + OUTPUT * OUTPUT_RATE
SESSION, BATCH = 212_000_000, 1_300_000_000
SESSION_HOLD, BATCH_HOLD = 160_000_000, 170_000_000
MARGIN = SESSION_HOLD - FULL_COST
WIDE_MARGIN = BATCH_HOLD - FULL_COST
MAX_ACTIVE = 4


def nanos(s: str) -> int:
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,9})?", s):
        raise ValueError("Expected USD to at most nine decimal places")
    dollars, _, fraction = s.partition(".")
    return int(dollars)*10**9 + int(fraction.ljust(9, "0"))


@dataclass(frozen=True)
class Trial:
    task: str
    attempt: int
    spent: int


def totals():
    data = TRIALS.read_bytes()
    if sha256(data).hexdigest() != SNAPSHOT:
        raise ValueError("Different exported trial snapshot")
    rows = list(csv.DictReader(StringIO(data.decode("utf-8"))))
    stops = [Trial(r["task"], int(r["attempt"]), nanos(r["usd_with_reserves"]))
             for r in rows if r["stop"] == "budget"]
    return sum(nanos(r["usd_with_reserves"]) for r in rows), stops


@dataclass(frozen=True)
class Proposal:
    max_output: int
    worst_bill: int
    session_hold: int
    batch_hold: int


def simulate(session_spent: int, batch_spent: int, *, local=False, wide=False, active=0,
             uncertain=False, minimum=1) -> Proposal | None:
    """One request per session at a time. Batch spent excludes other open holds.

    A missing receipt invalidates the simulated continuation. Holds never get
    released on a timeout. No inference path, credential or currency conversion.
    """
    if any(type(n) is not int for n in (session_spent, batch_spent, active, minimum)):
        raise ValueError("Use exact integers")
    if not 0 <= session_spent <= batch_spent or active < 0 or not 1 <= minimum <= OUTPUT:
        raise ValueError("Invalid snapshot or token minimum")
    if any(type(flag) is not bool for flag in (local, wide, uncertain)) or (wide and not local):
        raise ValueError("Choose a supported profile")
    if uncertain or active >= MAX_ACTIVE or batch_spent + (active+1)*BATCH_HOLD > BATCH:
        return None
    margin = WIDE_MARGIN if wide else MARGIN
    left = SESSION - session_spent
    # The reference request is all or nothing. Only the local variant reduces max_output.
    output = min(OUTPUT, (left - INPUT_COST - margin)//OUTPUT_RATE) if local else OUTPUT
    if output < minimum:
        return None
    worst = INPUT_COST + output*OUTPUT_RATE
    held = worst + margin
    if held > left or not worst < held <= BATCH_HOLD:
        return None
    return Proposal(output, worst, held, BATCH_HOLD)


def compare():
    spent, stops = totals()
    serial_spent = spent
    out = StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(["task", "attempt", "session_spent_nusd", "remaining_nusd", "reference_max_output",
                    "local_max_output", "local_worst_bill_nusd", "local_session_hold_nusd",
                    "local_wide_max_output", "serial_pre_batch_left_nusd", "serial_local_max_output"])
    for row in stops:
        fixed = simulate(row.spent, spent)
        adaptive = simulate(row.spent, spent, local=True)
        wide = simulate(row.spent, spent, local=True, wide=True)
        serial = simulate(row.spent, serial_spent, local=True)
        table.writerow([row.task, row.attempt, row.spent, SESSION-row.spent,
                        fixed.max_output if fixed else 0,
                        adaptive.max_output if adaptive else 0,
                        adaptive.worst_bill if adaptive else 0,
                        adaptive.session_hold if adaptive else 0,
                        wide.max_output if wide else 0,
                        BATCH-serial_spent, serial.max_output if serial else 0])
        if serial:
            # Assume an exact receipt at full tariff, then release the excess hold.
            # No partial or missing receipt is treated this way.
            serial_spent += serial.worst_bill
    return out.getvalue()


if __name__ == "__main__":
    print(compare(), end="")
