import json
from unittest.mock import patch

from birds import standalone as b


def run(k, n, rows, requested=True):
    paths = [f"f{j:02d}.py" for j in range(1, n + 1)]
    active = []
    report = []

    def fake(self, kind, args):
        if kind == "head":
            return {"head": "r"}
        if kind == "git_receipt":
            return {
                "head": "r",
                "oid": "a" * 40,
                "branch": "main",
                "status": "clean",
                "changed": False,
            }
        assert kind == "project_read"
        path = args["path"]
        active.append(path)
        lines = [
            f"{j}: def m_{path[:3]}_{j:02d}(): return {j} # marker synthetic data"
            for j in range(1, rows + 1)
        ]
        return {"head": "r", "output": f"Total lines: {rows}\n" + "\n".join(lines)}

    def send(payload, timeout):
        assert len(report) < n + 4
        targets = [i for i in paths if f"m_{i[:3]}_02()" in json.dumps(payload)]
        report.append(
            (
                len(active),
                len(targets),
                [i[:3] for i in targets],
                len(json.dumps(payload)),
            )
        )
        if len(active) == n:
            return {
                "choices": [
                    {"message": {"content": "All done."}, "finish_reason": "stop"}
                ]
            }
        calls = [
            {
                "id": f"id{q}",
                "type": "function",
                "function": {"name": "project_read", "arguments": {"path": q}},
            }
            for q in paths[len(active) : len(active) + k]
        ]
        return {
            "choices": [
                {
                    "message": {"content": None, "tool_calls": calls},
                    "finish_reason": "tool_calls",
                }
            ]
        }

    with patch.object(b.Project, "rpc", fake):
        result = b.session(
            "Fix this bug." + (" Commit your changes." if requested else ""),
            model="fixture",
            effort="high",
            prefix=[],
            transport=send,
            external_limits=True,
            context_window=1048576,
            max_output_tokens=393216,
        )
    assert active == paths and "No new committed change" in result["outstanding"]
    after = next(r for r in report if r[0] == n)
    print(
        k,
        n,
        rows,
        after[1],
        after[-1],
        len(report),
        sum(x[-1] for x in report),
        sep=",",
    )


print("batch,files,lines,markers,bytes_at_observation,requests,total_json_chars")
for n, rows in ((9, 90), (12, 90), (18, 70), (24, 49), (9, 60)):
    for k in (1, 2, 3):
        run(k, n, rows)
