"""Offline history on three shared Terminal-Bench tasks, not an official ranking.

Run from bench/campaign with python -B -m trends.fixed_score. The 25 frozen
Harness Hub controls alone set both scales. Historical variants never compete
against each other. The 70/30 score uses simulated Hub prices, while usd is
the local total for all nine attempts including failures.
"""
import csv
import hashlib
import io
from decimal import Context, Decimal as D, localcontext

from next24 import compare
from round34 import report as series34
from round35 import report as series35
from trends import progress

# SQLite has budget interruptions in 33 and 34. Drop it from *every* series.
TASKS = ("cancel-async-tasks", "constraints-scheduling", "sparql-university")
ARCHIVES = {
    "26": ("three26.csv", "31fba93196084a85d67c0e2057f6f1cee06937c673f37b3e37e99746e259923d"),
    "27": ("three27.csv", "629817f8bbea6f56b71842c2ecd8c4f5f03d95ff2a3b6a2e6ed82ca6ed26e067"),
    "32": ("six_tasks/trials.csv", "faee452e109c791cafba113d4ef35cf0987dc6ef0b43315c6c5a8ce1a8c0de8e"),
    "33": ("twelve/trials.csv", "a77d0f023aee2b41d506f73b2219df78d2cde3c0bd398251954714d3e1b3b4a7"),
    # Series 34 has no revision column. Do not mix in a different trial log.
    "34": ("round34/trials.csv", "76ba2edc4286921181feb8b06108184eaa82d992447b727d1ceba62f94a44dd8"),
    "35": ("round35/trials.csv", "1632f7e63a4af922a6516bcb5a605cb150df65c326af468eb390fe8c81c38578"),
}


def _read(label):
    path, digest = ARCHIVES[label]
    text = (progress.ROOT / path).read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != digest:
        raise ValueError(f"Trial archive changed for series {label}")
    return list(csv.DictReader(io.StringIO(text)))


def _trials():
    for label in ("26", "27", "32", "33"):
        records = _read(label)
        protocol = "local-task-clock-fp-unknown" if label in ("26", "27") else "local-task-clock-fp8-reported"
        expected = ("Qwen4-35B-A3B", "high", protocol, progress.VERSIONS[label])
        if any((r["model"], r["effort"], r["protocol"], r["candidate"]) != expected for r in records):
            raise ValueError(f"Wrong run for series {label}")
        yield label, records
    records = _read("34")
    series34.validate(records)
    yield "34", records
    reference, candidate = series35.validate(_read("35"))
    yield "35-ref", reference
    yield "35", candidate


def _rank(value, controls):
    # Compare before rounding. Series 34 is 0.00158 above Oh My Pi.
    tie = "=" if value in controls else ""
    return f"{tie}{1 + sum(x > value for x in controls)}/{1 + len(controls)}"


def _point(label, records, panel):
    trials = [r for r in records if r["task"] in TASKS]
    progress.verify_keys(trials, TASKS)
    if any(r["stop"] not in {"answer", "stuck", "local_deadline"}
           or r["verdict"] not in {"pass", "fail"} or r.get("panel", "terminal") != "terminal"
           or D(r.get("reserve_usd", "0")) != 0 for r in trials):
        raise ValueError(f"Unsettled or ineligible terminal trial in series {label}")
    prices = [D(r["usd_with_reserves"]) for r in trials]
    if any(not x.is_finite() or x <= 0 for x in prices):
        raise ValueError(f"Invalid price in series {label}")
    wins = series34.wins(trials)
    result = dict(label=label, wins=wins, score=None, rank="", usd=sum(prices))
    # Early receipts cannot reconstruct the cached-token count at the pinned prices.
    # Their quantization was also unrecorded. Never infer a zero score or cost.
    if label in ("26", "27"):
        return result

    # Later series require exact receipt reconstruction. Let any error surface.
    _, simulated = compare.sensitivity(trials)
    if simulated <= 0:
        raise ValueError("Invalid simulated cost")
    best_rate = max(row["rate"] for row in panel.values())
    cheapest = min(row["hlb_usd_per_trial"] for row in panel.values())
    rate = D(wins) / len(trials)
    price = simulated / len(trials)
    score = 70 * rate / best_rate + 30 * cheapest / price
    result.update(score=score, rank=_rank(score, [p["relative"] for p in panel.values()]))
    return result


def rows():
    """Return one point per recorded version. Score remains unrounded for plotting."""
    with localcontext(Context(prec=28)):
        data, groups = compare.inputs()
        if not set(TASKS) <= set(groups[compare.prices.TB]):
            raise ValueError("Fixed task outside the reference panel")
        panel = compare.numbers(data, TASKS)
        if len(panel) != 25 or any(p["scored"] != 9 for p in panel.values()):
            raise ValueError("Incomplete public references")
        return [_point(label, trials, panel) for label, trials in _trials()]


if __name__ == "__main__":
    for point in rows():
        print(point["label"], f'{point["wins"]}/9',
              "n/a" if point["score"] is None else f'{point["score"]:.2f}',
              point["rank"] or "n/a", f'{point["usd"]:.9f}')
