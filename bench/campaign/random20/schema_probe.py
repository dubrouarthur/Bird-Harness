"""Generate schema-valid raw history. Measure schema conformance of prompts after early compaction."""

import sys, json
from pathlib import Path

src = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[3]
)
sys.path.insert(0, str(src))
from birds import standalone as stand
from birds.canvas import work
from jsonschema import Draft202012Validator

S = {
    t["function"]["name"]: Draft202012Validator(t["function"]["parameters"])
    for t in stand.SCHEMAS
}


def report(history):
    wire = json.loads(stand.Messages().apply_chat_template(history))["messages"]
    calls = [c["function"] for m in wire for c in m.get("tool_calls", [])]
    assert len(calls) == sum(m["role"] == "tool" for m in wire)
    invalid = sum(not S[f["name"]].is_valid(json.loads(f["arguments"])) for f in calls)
    return len(calls), invalid


n = 36
h = [dict(role="user", content="Implement and verify.")]
for i in range(n):
    path = f"src/file{i}.py"
    if i % 3 == 0:
        name = "project_edit"
        args = {
            "path": path,
            "edits": [{"old": "# orig\n" * 247, "new": "# revised\n" * 247}],
        }
    elif i % 3 == 1:
        name = "project_write"
        args = {"path": path, "content": "# module\n" * 228}
    else:
        name = "project_read"
        args = {"path": path}
    h.extend(
        [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {"type": "function", "function": dict(name=name, arguments=args)}
                ],
            },
            {
                "role": "tool",
                "content": "Saved"
                if name != "project_read"
                else "Total lines: 250\n" + ("a" * 2300),
            },
        ]
    )
print("baseline", report(h))
assert work.microcompact(h, 0, early=True)
view = work._model_view(getattr(work, "_history_view", lambda rows: rows)(h))
print("final", report(view))
