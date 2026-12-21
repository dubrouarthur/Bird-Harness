"""Measure whether a proposed router changes an *eligible* decision in frozen replay.

No outcomes or identifiers are passed to the predictor. This cannot tell us what
the model would have done with different guidance. Never treat a flip as a win.
"""

from collections import Counter
from . import diagnose as d


def compare_policy(propose):
    """Call propose(history) at the point where a forecast can affect the message."""
    d.frozen()
    prefixes = {}
    for r in d.load("decisions.csv", d.REQUESTS):
        prefixes.setdefault((r["arm"], r["task"]), []).append(r["group"])
    stats = Counter()
    for r in d.load("signals.csv", d.SIGNALS):
        # Recovery is selected by evidence, not the forecast. Exclude it.
        if r["reason"] != "slice" or r["delivered"] != "1":
            continue
        key = (r["arm"], r["task"])
        prior = tuple(prefixes[key][: int(r["request"]) - 1])
        proposed = propose(prior)
        if type(proposed) is not str or proposed not in (
            "read",
            "edit",
            "other",
            "run",
        ):
            raise ValueError("Expected one fixed category")
        stats["eligible"] += 1
        stats["different_label"] += int(proposed != r["hybrid"])
        stats["different_guidance"] += int(
            (proposed == "edit") != (r["hybrid"] == "edit")
        )
    return dict(stats)


if __name__ == "__main__":
    print(compare_policy(lambda _: "edit"))
