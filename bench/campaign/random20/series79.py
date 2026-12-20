"""Fixed trajectories through both releases. No provider, no shell."""

import csv
import hashlib
import json
import re
import sys
from unittest.mock import patch

from birds import standalone as b


def one(kind, step, width, turns):
    from token_count79 import count

    requests, active, notices = [], [], []
    seen = set()
    counters = []
    sequence = hashlib.sha256()
    total = step * (turns - 1) + width
    data = [
        f"def key_{j:05d}(): return {j * 7}  # synthetic value only"
        for j in range(1, total + 1)
    ]

    def rpc(self, op, args):
        if op == "head":
            return {"head": "rev"}
        if op == "git_receipt":
            return {
                "head": "rev",
                "status": "clean",
                "branch": "main",
                "oid": "a" * 40,
                "changed": False,
            }
        assert op == kind
        lo = len(active) * step + 1
        hi = lo + width - 1
        active.append(lo)
        if op == "project_read":
            assert (args["start"], args["to_line"]) == (lo, hi)
            raw = [f"Total lines: {total}"] + [
                f"{j}: {data[j - 1]}" for j in range(lo, hi + 1)
            ]
            if hi < total:
                raw.append(f"Range complete. To read on: project_read start={hi + 1}")
            return {"head": "rev", "output": "\n".join(raw)}
        assert args["command"] == f"sed -n '{lo},{hi}p' src.py"
        return {
            "head": "rev",
            "output": "\n".join(data[lo - 1 : hi]) + "\n",
            "exit": 0,
            "timed_out": False,
        }

    def send(payload, timeout):
        i = len(requests)
        assert i < turns + 5
        raw = json.dumps(payload, ensure_ascii=False)
        requests.append(len(raw.encode()))
        counters.append(count(payload))
        for row in payload["messages"]:
            if row["role"] == "user":
                match = re.search(
                    r"Review point after (\d+) consecutive", row.get("content", "")
                )
                if match and match[1] not in seen:
                    notices.append(i + 1)
                    seen.add(match[1])
        retained = set(re.findall(r"def key_(\d+)", raw))
        sequence.update(json.dumps(sorted(retained)).encode() + b"\n")
        if i and i <= turns and len(active) == i:
            last = (i - 1) * step + 1
            assert all(f"{j:05d}" in retained for j in range(last, last + width)), (
                i,
                len(retained),
            )
        if i == turns:
            send.final = len(retained)
        if i >= turns:
            return {
                "choices": [
                    {"message": {"content": "Unfinished."}, "finish_reason": "stop"}
                ]
            }
        lo = i * step + 1
        hi = lo + width - 1
        args = (
            {"path": "src.py", "start": lo, "to_line": hi}
            if kind == "project_read"
            else {"command": f"sed -n '{lo},{hi}p' src.py"}
        )
        call = {
            "id": f"id_{i}",
            "type": "function",
            "function": {"name": kind, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    with patch.object(b.Project, "rpc", rpc):
        out = b.session(
            "Fix it and commit your changes.",
            model="fixture",
            prefix=[],
            transport=send,
            effort="high",
            external_limits=True,
            context_window=1048576,
            max_output_tokens=393216,
        )
    assert out["outstanding"] and out["provider_requests"] == len(requests)
    return {
        "build": b.VERSION,
        "kind": kind,
        "step": step,
        "width": width,
        "planned": turns,
        "executed": len(active),
        "calls": len(requests),
        "bytes_in": sum(requests),
        "tokens": sum(counters),
        "visible_sets": sequence.hexdigest(),
        "peak": max(requests),
        "lines": total,
        "last_visible": getattr(send, "final", -1),
        "review_requests": " ".join(map(str, notices)),
        "outstanding": int(bool(out["outstanding"])),
    }


if __name__ == "__main__":
    rows = [
        one(kind, s, w, t)
        for kind in ("project_read", "project_run")
        for s, w, t in (
            (1, 18, 20),
            (6, 25, 20),
            (10, 10, 20),
            (1, 18, 90),
            (1, 48, 90),
            (18, 18, 90),
        )
    ]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
