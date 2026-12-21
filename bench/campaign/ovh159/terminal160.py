"""Verify the frozen H159 -> H160 host delta, with no submission or I/O.

Only accept the two already registered launch programs. They are never executed
here. Callers must still register distinct jobs, profiles and collectors.
"""

import hashlib
import inspect
import json
from pathlib import Path

REVISION = "ecc7944c57e0030c8f7dddafb1e69bdd81f0e501"
PRIOR = Path(__file__).parent.parent / "random20" / "run159.json"


def enabled160(payload):
    """Check the effective system prompt and tools, never user text or paths."""
    system = [
        row.get("content") or ""
        for row in payload["messages"]
        if row.get("role") == "system"
    ]
    tools = [t.get("function", {}).get("name") for t in payload.get("tools", [])]
    return (
        payload.get("reasoning_effort") == "high"
        and tools.count("project_run") == 1
        and "project_commit" not in tools
        and any(
            "Use project_run for Git." in text
            and "Use up to three independent inspections together." in text
            for text in system
        )
        and all("Keep the investigation short." not in text for text in system)
    )


def candidate(alias, original):
    """Keep billing, network, tasks, timings and scoring unchanged."""
    pins = json.loads(PRIOR.read_bytes())
    if not isinstance(original, bytes) or (
        hashlib.sha256(original).hexdigest() != pins["command_sha256"].get(alias)
    ):
        raise ValueError("unrecognized host")
    source = original.decode()
    if source.count("159") != 10 or source.count(pins["revision"]) != 2:
        raise ValueError("unexpected source")
    source = source.replace("159", "160").replace(pins["revision"], REVISION)
    opening = (
        "    enabled=any(row.get('role')=='system' and 'Keep the investigation short.' "
        "in (row.get('content') or '') for row in data['messages'])"
    )
    marker = "def evaluate(slot,v,worker,task,limit,defaults):"
    if source.count(opening) != 1 or source.count(marker) != 1:
        raise ValueError("unexpected activation test")
    source = source.replace(marker, inspect.getsource(enabled160) + "\n" + marker)
    source = source.replace(opening, "    enabled=enabled160(data)")
    program = source.split("cat > trial160.py <<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    compile(program, "trial160.py", "exec")
    return source.encode()
