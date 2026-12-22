"""Both score columns must be derived from the exact same independent verdicts."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
SLOTS = {15: ("FastAPI", 137, 3134), 7: ("Bandit", 69, 282), 9: ("Clack", 82, 643)}
REVISION = "0b6c0c87dc39b41c4d9ddd01ee114465013437b8"
JOB = "6b2a6a0d1ba84414f28a8c96"


def test_public_diagnostic1662():
    with (HERE / "schedule.csv").open(newline="", encoding="utf-8") as file:
        schedule = {int(r["slot"]): r for r in csv.DictReader(file)}
    cli = json.loads((HERE / "diagnostic1662.json").read_text())
    sdk = json.loads((HERE / "snapshot166-ds11.json").read_text())
    assert cli["source"] == REVISION and cli["job"] == JOB and cli["provisional"] is True
    assert cli["slots"] == list(SLOTS) and cli["attempt"] == 1
    common = {row["slot"] for row in cli["verdicts"]}
    assert common and common <= SLOTS.keys() and len(common) == len(cli["verdicts"])
    assert [r["slot"] for r in cli["ungraded"]] == [s for s in SLOTS if s not in common]
    assert all(r.keys() <= {"slot", "phase", "error"} for r in cli["ungraded"])

    for path in ["README.md", "docs/fr.md"]:
        panel = (ROOT / path).read_text(encoding="utf-8").split("### H166.2 · DeepSWE 1.1 · ", 1)[1].split("### ", 1)[0]
        assert JOB in panel and REVISION in panel and f"{len(common)}/3" in panel
        assert ("../" if path.startswith("docs") else "](") + "bench/campaign/random20/diagnostic1662.json" in panel
        table = [[v.strip() for v in line.strip("|").split("|")] for line in panel.splitlines() if line.startswith("|")]
        assert len(table) == 7
        for arm, col, revision, profile in [
            (sdk, 1, "142e21e25a78531afe7a9837e33f32e70a381088", "openhands-sdk-bird-1.62.0"),
            (cli, 2, REVISION, "bird-cycle-166.2"),
        ]:
            rows = [r for r in arm["verdicts"] if r["slot"] in common]
            assert {r["slot"] for r in rows} == common and len(rows) == len(common)
            for i, (slot, (name, f2p, p2p)) in enumerate(SLOTS.items(), 2):
                assert name == table[i][0] and schedule[slot]["task"].startswith(name.lower() + "-")
                assert schedule[slot]["benchmark"] == "deep-swe" and schedule[slot]["attempt"] == "1"
                if slot not in common:
                    assert table[i][col] == "—"
                    continue
                r, = [v for v in rows if v["slot"] == slot]
                assert (r["harness"], r["v"], r["revision"], r["profile"]) == ("bird", 166, revision, profile)
                assert (r["model"], r["effort"], r["attempt"], r["network"]) == (
                    "Qwen/Qwen4-35B-A3B:pearl-research", "high", 1, "loopback")
                assert not r.get("apply_failed") and r["stop"] != "time"
                if arm is cli:
                    assert r["local_loopback"] and 0 < r["counters"]["model_decisions"] <= r["calls"]
                assert (r["f2p_total"], r["p2p_total"]) == (f2p, p2p)
                assert 0 <= r["f2p_passed"] <= f2p and 0 <= r["p2p_passed"] <= p2p
                assert r["reward"] == int(r["f2p_passed"] == f2p and r["p2p_passed"] == p2p)
                cell = f"{r['f2p_passed']}/{f2p} · {r['p2p_passed']}/{p2p}"
                assert table[i][col] == (f"**{cell}**" if r["reward"] else cell)
            assert table[-2][col] == f"{sum(int(r['reward']) for r in rows)}/{len(rows)}"
            calls, nano = sum(r["calls"] for r in rows), sum(r["nano"] for r in rows)
            assert table[-1][col].replace(",", ".") == f"{calls} · ${nano / 1e9:.4f}"


def test_repeated_pair_and_final_review_counts():
    earlier = json.loads((HERE / "diagnostic1661.json").read_text())
    current = json.loads((HERE / "diagnostic1662.json").read_text())
    assert [r["slot"] for r in earlier["ungraded"]] == [9]
    for arm, expected in ((earlier, (0, 304)), (current, (1, 363))):
        pair = [r for r in arm["verdicts"] if r["slot"] in {7, 15}]
        assert sorted(r["slot"] for r in pair) == [7, 15]
        assert (sum(r["reward"] for r in pair), sum(r["calls"] for r in pair)) == expected
    clack, = [r for r in current["verdicts"] if r["slot"] == 9]
    assert (clack["counters"]["open_checks"], clack["counters"]["stale_checks"]) == (11, 10)
    sdk = json.loads((HERE / "snapshot166-ds11.json").read_text())
    for arm, expected_calls in ((current, 243), (sdk, 127)):
        fastapi, = [r for r in arm["verdicts"] if r["slot"] == 15]
        assert fastapi["calls"] == expected_calls
