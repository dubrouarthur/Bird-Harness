"""Offline collection of first H147 attempts. Do not retry missing verdicts.

Run python -m random20.collect147 LOGS. Each file 33d.json, 33f.json or
343.json is a JSON list of filtered host records for the exact linked job.
Missing files are pending. Keep log fragments outside the repository. No
inference request, network operation or automatic ledger write is performed.
The optional incident147 line contains only the sanitized cumulative counters,
identity and stop classification described in protocol150.md. The exception
itself and candidate response are never part of these filtered inputs.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from random20 import collect139 as base

TELEMETRY = frozenset(
    {
        "retained_ranges",
        "edit_previews",
        "refused_resume",
        "refused_browser_retry",
        "refused_browser_incomplete",
        "refused_probe",
        "refused_repeat",
        "refused_failing_test",
        "refused_idle",
    }
)


def campaign(record):
    base.need(set(record) == {"revision", "jobs"}, "run definition")
    base.need(
        re.fullmatch(r"[a-f0-9]{40}", record["revision"])
        and record["revision"]
        not in {v for k, v in base.ledger.PILOTS.items() if k != 147},
        "revision",
    )
    jobs = record["jobs"]
    base.need(set(jobs) == set(base.JOBS), "job labels")
    base.need(
        all(
            isinstance(j, str) and j not in {old[0] for old in base.JOBS.values()}
            for j in jobs.values()
        ),
        "historic job",
    )
    return base.Campaign(
        147,
        record["revision"],
        {k: (j, base.JOBS[k][1]) for k, j in jobs.items()},
        TELEMETRY,
        ("provider_401", "unexpected_stop"),
    )


def collect(inputs, prior, definition):
    delta, audit = base.collect(inputs, prior, campaign=campaign(definition))
    for row in delta:
        counts = row.get("counters", {})
        refused = sum(v for k, v in counts.items() if k.startswith("refused_"))
        base.need(refused == counts.get("runs_refused", 0), "refusal breakdown")
    return delta, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument(
        "--prior", type=Path, default=base.ledger.HERE / "receipts89.json"
    )
    args = parser.parse_args()
    definition = base.parse((base.ledger.HERE / "run147.json").read_text())
    inputs = {
        k: base.parse(path.read_text())
        for k in definition["jobs"]
        if (path := args.logs / (k + ".json")).is_file()
    }
    delta, audit = collect(inputs, base.parse(args.prior.read_text()), definition)
    print(json.dumps(delta, indent=2))
    print(json.dumps(audit, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()
