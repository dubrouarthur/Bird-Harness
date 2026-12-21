"""Audit internal DeepSeek trials. No client, shell or network is needed."""

import csv
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

from ovh154 import summary as prev

from .fixtures import tasks

BASE = Path(__file__).parent
SHA = "4839883a3a8f5c859440339f87056dc73ecfd25aba1472dbcafbcaf51af67323"
URL = "https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh155"
ARMS = ("117", "154", "155", "156", "mini")
BASELINE = tuple(h for h in ARMS if h != "156")
LABELS = ("H117", "H154", "H155", "H156", "mini*")
PROFILES = {
    "probe": (tasks, ("117", "154"), 1),
    "git4": (tasks, BASELINE, 1),
    "git8": (tasks, ARMS, 1),
    "local": (prev.tasks, ("155",), 3),
}
GIT = ("workspace_ok", "expected_diff", "delivery_ok", "committed_ok", "clean")
METER = ("calls_metered", "input_tokens", "output_tokens")


def identity(row):
    return row["panel"], row["task"], row["arm"], int(row["attempt"])


def verify(rows):
    expected = {
        (profile, n, h, r)
        for profile, (suite, arms, reps) in PROFILES.items()
        for n in suite
        for h in arms
        for r in range(1, reps + 1)
    }
    table = {}
    for row in rows:
        key = identity(row)
        if key not in expected or key in table:
            raise ValueError("Invalid or repeated trial")
        profile, n, h, _r = key
        sha = hashlib.sha256(json.dumps(PROFILES[profile][0][n]).encode()).hexdigest()
        if sha != row["fixture_sha"]:
            raise ValueError("Changed exercise")
        if any(int(row[k]) < 1 for k in METER) or not 0 <= int(
            row["length_finishes"]
        ) <= int(row["calls_metered"]):
            raise ValueError("Bad metering")
        graded = row["verdict"] in ("pass", "fail")
        if (not graded and row["verdict"] != "ungraded") or graded == (
            row["stop"] == "interrupted"
        ):
            raise ValueError("Ambiguous verdict")
        if profile == "probe" and graded:
            raise ValueError("Transport diagnostic cannot be scored")
        if graded and profile in ("git4", "git8"):
            if any(row[k] not in ("0", "1") for k in GIT):
                raise ValueError("Missing Git check")
            if (row["verdict"] == "pass") != (
                row["delivery_ok"] == row["committed_ok"] == "1"
            ):
                raise ValueError("Verdict inconsistent with commit")
            if row["delivery_ok"] == "1" and (
                row["clean"] != "1"
                or row["expected_diff"] != "1"
                or row["workspace_ok"] != row["committed_ok"]
            ):
                raise ValueError("Dirty or mismatched submission")
        elif any(row[k] for k in GIT):
            raise ValueError("No submission to grade")
        if (
            profile.startswith("git")
            and h != "mini"
            and (
                row["repair_second"] not in ("0", "1")
                or not int(row["repair_second"])
                <= int(row["repair_total"])
                <= int(row["calls_metered"])
            )
        ):
            raise ValueError("Invalid local repair count")
        if row["route"] and (
            h != "156"
            or any(
                v not in ("check", "review", "reproduce") for v in row["route"].split()
            )
        ):
            raise ValueError("Unrecognized route")
        table[key] = row
    if table.keys() != expected:
        raise ValueError("Missing receipt")
    return table


def frozen():
    p = BASE / "trials.csv"
    if hashlib.sha256(p.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unknown digest")
    return verify(csv.DictReader(p.read_text().splitlines()))


def compare(data, profile, arms=None):
    if profile == "probe":
        raise ValueError("No competitive result")
    if arms is None:
        arms = ARMS if profile == "git8" else BASELINE
    if not arms or len(set(arms)) != len(arms) or any(h not in ARMS for h in arms):
        raise ValueError("Unknown arm")
    suite, _, reps = PROFILES[profile]
    matched = {h: [] for h in arms}
    old = prev.frozen() if profile == "local" else None
    for n in suite:
        for i in range(1, reps + 1):
            group = {}
            for h in arms:
                if old and h != "155":
                    r = old[n, i, h]
                    group[h] = {**r, "calls_metered": r["calls"]}
                else:
                    group[h] = data[profile, n, h, i]
            if all(x["verdict"] in ("pass", "fail") for x in group.values()):
                for h in arms:
                    matched[h].append(group[h])
    return matched


def metrics(rows):
    def total(k):
        return sum(int(row[k]) for row in rows)

    return (
        total("calls_metered"),
        total("input_tokens") * prev.PRICE_IN + total("output_tokens") * prev.PRICE_OUT,
    )


def totals(rows):
    if not rows or any(r["verdict"] not in ("pass", "fail") for r in rows):
        raise ValueError("Scores need independent verdicts")
    return sum(r["verdict"] == "pass" for r in rows), len(rows), *metrics(rows)


def result(data, profile, arms=None):
    if arms is None:
        arms = ARMS if profile == "git8" else BASELINE
    matched = compare(data, profile, arms)
    if not matched[arms[0]]:
        return "—"
    return " · ".join(
        f"{LABELS[ARMS.index(h)]} {v}/{n} ({c})"
        for h, rs in matched.items()
        for v, n, c, _ in [totals(rs)]
    )


def brief(en):
    d = frozen()
    title = (
        "OVH DeepSeek · internal Git pilot"
        if en
        else "DeepSeek sur OVH · pilote Git interne"
    )
    subtitle = (
        "Shared verdicts, calls in parentheses. "
        if en
        else "Verdicts communs, appels entre parenthèses. "
    )
    note = (
        "Adapted mini-swe-agent. Outside Harness Hub. Details, missing scores and costs"
        if en
        else "mini-swe-agent adapté. Hors Harness Hub. Détail, essais sans note et coûts"
    )
    return (
        f"**{title}.** {subtitle}"
        + f"8K · {result(d, 'git8')}. "
        + f"[* {note}]({URL})."
    )


def chart(data):
    rows = []
    for label, k in [
        ("Python · no Git", "local"),
        ("Git · 4,096 tokens", "git4"),
        ("Git · 8,192 tokens", "git8"),
    ]:
        rows.append((label, compare(data, k)))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 936 515" role="img">',
        "<title>OVH DeepSeek · matched delivery scores and model calls</title>",
        '<rect width="936" height="515" rx="14" fill="#f6f8fa"/>',
        '<g font-family="DejaVu Sans,sans-serif" fill="#182638">',
        '<text x="25" y="34" font-size="20" font-weight="700">Delivery success and inference · matched trials</text>',
        '<text x="25" y="59" font-size="13" fill="#41546b">Each panel has its own task intersection. Bars show the share of accepted deliveries.</text>',
    ]
    for j, (label, matched) in enumerate(rows):
        x = 25 + j * 303
        svg.append(
            f'<text x="{x}" y="101" font-size="16" font-weight="bold">{escape(label)}</text>'
        )
        for i, (h, rs) in enumerate(matched.items()):
            if not rs:
                continue
            w, n, c, usd = totals(rs)
            y = 134 + i * 63
            svg.extend(
                [
                    f'<text x="{x}" y="{y}" font-size="14" font-weight="bold">{LABELS[ARMS.index(h)]}</text>',
                    f'<text x="{x + 267}" y="{y}" text-anchor="end" font-size="14" font-weight="bold">{w}/{n}</text>',
                    f'<rect x="{x}" y="{y + 8}" width="267" height="8" rx="3" fill="#dce2ec"/>',
                    f'<rect x="{x}" y="{y + 8}" width="{267 * w / n:.2f}" height="8" rx="3" fill="{("#1a7667" if h in ("155", "156") else "#4d6488")}"/>',
                    f'<text x="{x}" y="{y + 34}" font-size="12" fill="#354a65">{c} calls · USD {usd:.4f}</text>',
                ]
            )
    svg.append(
        '<text x="25" y="462" font-size="12">* Adapted mini-swe-agent 2.4.6. Estimated inference cost for matched trials only. Unscored runs are listed separately.</text>'
    )
    svg.append(
        '<text x="25" y="486" font-size="12">Internal development tasks only. The Git profiles also differ in call limits and deadlines. No Harness Hub rank.</text></g></svg>'
    )
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    d = frozen()
    for k in ("local", "git4", "git8"):
        print(k, result(d, k))
        print(k, "H117 / H155", result(d, k, ("117", "155")))
        for h, rs in compare(d, k).items():
            if rs:
                print(h, totals(rs))
    for p in PROFILES:
        rows = [r for k, r in d.items() if k[0] == p]
        missing = [r for r in rows if r["verdict"] == "ungraded"]
        print(
            p,
            "new receipts",
            len(rows),
            metrics(rows),
            "ungraded",
            len(missing),
            metrics(missing),
        )
