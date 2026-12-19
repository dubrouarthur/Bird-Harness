"""Local differential test planner. Pure data, no I/O, execution or permissions.

A passing suite is insufficient when it accepts the old behavior too. A witness
must distinguish the submitted state from a specified counterfactual. This
module consumes outcomes from an independent test host. It cannot certify that
the requirements, implementation, sandbox or test host are trustworthy.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

_NAME = re.compile(r"[A-Za-z0-9._-]{1,64}")
_SHA = re.compile(r"[0-9a-f]{64}")
_OUTCOMES = ("pass", "fail", "unknown")


@dataclass(frozen=True)
class Receipt:
    """One immutable snapshot, one pinned environment and one frozen probe set."""

    tree: str
    context: str
    values: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Review:
    """Advice only. Never remove changes or accept, execute or publish a patch."""

    action: str
    uncovered: tuple[str, ...] = ()
    witnesses: tuple[str, ...] = ()
    regressions: tuple[str, ...] = ()


def _valid(receipt):
    if not isinstance(receipt, Receipt):
        return False
    if not all(isinstance(s, str) and _SHA.fullmatch(s) for s in (receipt.tree, receipt.context)):
        return False
    if type(receipt.values) is not tuple or not 1 <= len(receipt.values) <= 12:
        return False
    seen = set()
    for pair in receipt.values:
        if type(pair) is not tuple or len(pair) != 2:
            return False
        key, value = pair
        if not isinstance(key, str) or not _NAME.fullmatch(key) or key in seen or value not in _OUTCOMES:
            return False
        seen.add(key)
    return True


def _cover(kills, covered):
    # At most 4,096 subsets. Pick the smallest witness set, then lexical order.
    useful = sorted(name for name, ids in kills.items() if ids)
    for count in range(1, len(useful) + 1):
        for chosen in itertools.combinations(useful, count):
            if set().union(*(kills[name] for name in chosen)) == covered:
                return chosen
    return ()


def review(base: Receipt, working: Receipt, delivered: Receipt, without: dict[str, Receipt]) -> Review:
    """Check delivery before trying to fix more code. One missing group per variant.

    The host must build the variants from the same candidate and in the same
    environment. A fail means a behavioral assertion mismatch. Timeouts,
    broken builds, missing tests, and exceptions must all map to unknown.
    """
    if type(without) is not dict or not 1 <= len(without) <= 8 or any(
        not isinstance(k, str) or not _NAME.fullmatch(k) or k == "base" for k in without
    ):
        return Review("unverified")
    all_rows = (base, working, delivered, *without.values())
    if not all(_valid(x) for x in all_rows):
        return Review("unverified")
    names = set(dict(base.values))
    seen = {}
    for item in all_rows:
        values = dict(item.values)
        if item.context != base.context or set(values) != names:
            return Review("unverified")
        if item.tree in seen and seen[item.tree] != values:
            return Review("unstable")
        seen[item.tree] = values
    w, d = dict(working.values), dict(delivered.values)
    if "unknown" in (*w.values(), *d.values()):
        return Review("unverified")
    if w != d or working.tree != delivered.tree:
        # A newer local change may actually be worse. Never auto-commit it.
        regressions = tuple(sorted(k for k in names if w[k] == "fail" and d[k] == "pass"))
        if regressions:
            return Review("inspect_working_regression", regressions=regressions)
        if all(v == "pass" for v in w.values()) and "fail" in d.values():
            return Review("inspect_delivery")
        return Review("inspect_difference")
    if "fail" in d.values():
        return Review("repair", regressions=tuple(sorted(k for k in names if d[k] == "fail")))
    if "unknown" in dict(base.values).values():
        return Review("unverified")
    if len({x.tree for x in without.values()}) != len(without) or any(
        x.tree == working.tree or "unknown" in dict(x.values).values() for x in without.values()
    ):
        return Review("unverified")
    # Probes are evaluated against the base too. An interaction between changes
    # can hide an omission even when the baseline is correctly rejected.
    variants = {"base": base, **without}
    kills = {k: {label for label, item in variants.items() if dict(item.values)[k] == "fail"} for k in names}
    covered = set().union(*kills.values())
    blind = tuple(sorted(set(variants) - covered))
    return Review("request_probe" if blind else "distinguished", blind, _cover(kills, covered))
