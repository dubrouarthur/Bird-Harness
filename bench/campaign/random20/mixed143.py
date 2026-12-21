"""Offline cross-check. Does a later green result erase a current failure?"""

import json
import os
import tempfile
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from birds import standalone as cli
from birds.canvas import work_evidence

MOD = """import unittest
from calc import triple
class Example(unittest.TestCase):
    def test_value(self):
        self.assertEqual(triple({n}), {answer})
"""
BAD = "def triple(x): return 3 * abs(x)\n"
GOOD = "def triple(x): return 3 * x\n"


def probe(order, repair):
    with (
        tempfile.TemporaryDirectory() as home,
        chdir(home),
        patch.dict(
            os.environ,
            {"HOME": home, "PATH": "/usr/bin:/bin", "TMPDIR": home},
            clear=True,
        ),
    ):
        Path("test_left.py").write_text(MOD.format(n=-3, answer=-9))
        Path("test_right.py").write_text(MOD.format(n=4, answer=12))
        actions = [("project_write", {"path": "calc.py", "content": BAD})]

        def check(side):
            return ("project_run", {"command": "python3 -m unittest -q test_" + side})

        actions.extend(check(side) for side in order)
        if repair:
            actions.extend(
                [
                    ("project_write", {"path": "calc.py", "content": GOOD}),
                    check("left"),
                    check("right"),
                ]
            )
        observed, sent = [], []
        rpc = cli.Project.rpc

        def execute(self, name, args):
            reply = rpc(self, name, args)
            if name == "project_run":
                observed.append((args["command"], reply["exit"]))
            return reply

        def send(payload, timeout):
            i = len(sent)
            sent.append(i)
            assert i < len(actions) + 8
            if i < len(actions):
                name, arguments = actions[i]
                call = {
                    "id": f"step{i}",
                    "type": "function",
                    "function": {"name": name, "arguments": arguments},
                }
                return {
                    "choices": [
                        {
                            "message": {"tool_calls": [call]},
                            "finish_reason": "tool_calls",
                        }
                    ]
                }
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }

        with patch.object(cli.Project, "rpc", execute):
            result = cli.session(
                "Implement triple. Run the tests.",
                model="fixture",
                effort="high",
                prefix=[],
                transport=send,
                external_limits=True,
            )
        assert observed[:2] == [
            (check(side)[1]["command"], int(side == "left")) for side in order
        ]
        if repair:
            assert [x[1] for x in observed[-2:]] == [0, 0]
        counters = result["work_counters"]
        return {
            "first": order[0],
            "repaired": repair,
            "runs": len(observed),
            "stop": result["stop"],
            "outstanding": bool(result["outstanding"]),
            "failed_here": counters.get("failed_here", 0),
            "open_checks": counters.get("open_checks", 0),
            "extra_turns": len(sent) - len(actions) - 1,
        }


def ledger(stale, failed_first):
    """Synthetic metered receipts only. Preserve current failure across serialization."""
    state = {}

    def record(head, slot, success):
        command = f"pytest -q tests/test_number_{slot}.py"
        receipt = {
            "head": head,
            "command": command,
            "exit": int(not success),
            "ok": success,
            "complete": True,
        }
        state.update(head=head, last_run=receipt)
        work_evidence.observe(
            state,
            {"command": command},
            receipt,
            "1 passed in 0.1s" if success else "1 failed in 0.1s",
            long_repository=True,
        )

    for i in range(stale):
        record("before", i, True)
    for okay in (not failed_first, failed_first):
        record("after", stale + int(okay), okay)
    state = json.loads(json.dumps(state))
    rows = work_evidence.pending(state, "after")
    assert len(rows) == stale + 1 and not work_evidence.current_test(state, "after")
    for lang, label in (("en", "failed"), ("fr", "échec")):
        first_visible = work_evidence.summary(state, "after", lang).split(",")[0]
        assert label in first_visible and "test_number_" not in first_visible
    record("after", stale, True)
    assert len(work_evidence.pending(state, "after")) == stale
    assert work_evidence.current_test(state, "after") == (stale == 0)


if __name__ == "__main__":
    if Path(cli.__file__).resolve().parent.parent != Path.cwd().resolve():
        raise SystemExit("Run from the root of the candidate repository.")
    rows = [
        probe(order, repair)
        for order in [("left", "right"), ("right", "left")]
        for repair in [False, True]
    ]
    for stale in (0, 4, 12, 17, 64, 126):
        for first in (True, False):
            ledger(stale, first)
    print(json.dumps(rows, indent=2))
    if any(r["outstanding"] == r["repaired"] or r["stop"] != "answer" for r in rows):
        raise SystemExit("Review current and resolved checks")
