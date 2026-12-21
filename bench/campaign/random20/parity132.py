"""Reproduce the external launcher / direct controller comparison with no model or network."""

import itertools
import json
import os
import re
import tempfile
from contextlib import chdir
from pathlib import Path

from random20.transport132 import project132, trace_counts132

from birds import standalone as cli

PRIVATE = "omit-synthetic-field"
OLD = {"name": "project_write", "arguments": PRIVATE}
MODERN = {"name": "project_read", "arguments": json.dumps({"path": "example.py"})}


def packet(old=OLD, reason="tool_calls", modern=True, content=None, *, metrics=None):
    msg = {
        "role": "assistant",
        "content": content,
        "function_call": old,
        "reasoning_content": PRIVATE,
    }
    if modern:
        msg["tool_calls"] = [{"type": "function", "function": MODERN}]
    return {
        "choices": [{"finish_reason": reason, "message": msg}],
        "usage": {"prompt_tokens": 2500, "completion_tokens": 9, **(metrics or {})},
    }


def legacy(data):
    choice = data["choices"][0]
    message = {
        k: v
        for k, v in choice["message"].items()
        if k in ("role", "content", "tool_calls")
    }
    return {"choices": [{"finish_reason": choice["finish_reason"], "message": message}]}


def direct(data):
    return data


def fixed(data):
    return project132(data, True)


def compare():
    def decode(data):
        return cli.decode_response(data, diagnostics=True, native=True, repo_tools=True)

    original = patched = total = 0
    for inputs in itertools.product(
        (None, {}, False, "", 0, True, OLD),
        (
            None,
            "function_call",
            "length",
            "max_tokens",
            "tool_calls",
            "stop",
            "think_budget",
        ),
        (True, False),
        (None, "", "All done."),
    ):
        data = packet(*inputs)
        expected = decode(data)
        total += 1
        original += expected != decode(legacy(data))
        patched += expected != decode(fixed(data))
    return total, original, patched


def exercise(first, route, window):
    requests = []

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) > 4:
            raise RuntimeError("unexpected loop")
        return route(
            first if len(requests) == 1 else packet(None, "stop", False, "Done.")
        )

    out = cli.session(
        "Inspect the sample file.",
        model="fixture",
        effort="high",
        transport=send,
        prefix=[
            "env",
            "-i",
            f"HOME={os.getcwd()}",
            "PATH=/usr/bin:/bin",
            "LANG=C.UTF-8",
        ],
        external_limits=True,
        context_window=window,
        max_output_tokens=393216 if window == 1048576 else 8192,
    )
    if PRIVATE in json.dumps([out, requests]):
        raise ValueError("unexpected forwarding")
    return out["calls"], requests


def route_probe(route, root, cache):
    # All choices are scripted. Model-visible text and tool dispatch are
    # measured separately. Never infer a read from an archive offer.
    from random20.logs130 import fixture

    Path("example.py").write_text(
        "".join(f"value_{i:03} = 'example number {i:03}'\n" for i in range(120))
    )
    Path("compile.log").write_text(fixture(600000))
    requests = []
    trace = root / "trace.json"
    if trace.exists():
        trace.unlink()

    def send(payload, timeout):
        requests.append(payload)
        n = len(requests)
        if n > 8:
            raise RuntimeError("unexpected loop")
        if n >= 5:
            return route(packet(None, "stop", False, "Failure reported."))
        name = "project_read"
        args = {"path": "example.py"}
        if n == 1:
            args.update(start=1, to_line=120)
        if n == 3:
            name, args = "project_run", {"command": "cat compile.log; exit 1"}
        if n == 4:
            name = "project_output"
            content = payload["messages"][-1]["content"]
            args = json.loads(re.search(r"via project_output (\{[^}]+\})", content)[1])
        metrics = (
            {} if cache is None else {"prompt_tokens_details": {"cached_tokens": cache}}
        )
        data = packet(None, metrics=metrics)
        data["choices"][0]["message"]["tool_calls"][0]["function"] = {
            "name": name,
            "arguments": json.dumps(args),
        }
        return route(data)

    result = cli.session(
        "Inspect the sample and compiler diagnostic.",
        model="fixture",
        effort="high",
        transport=send,
        external_limits=True,
        trajectory=trace,
        prefix=["env", "-i", f"HOME={root}", "PATH=/usr/bin:/bin", "LANG=C.UTF-8"],
        context_window=1048576,
        max_output_tokens=393216,
    )
    if result["calls"] != 4 or trace_counts132(trace) != {
        "trace_output_calls": 1,
        "trace_plan_calls": 0,
        "trace_run_calls": 1,
    }:
        raise ValueError("unexpected dispatch")
    if "src/convert.rs:47:21" not in str(requests[4]["messages"]):
        raise ValueError("missing location")
    copies = sum(
        "value_119" in m.get("content", "")
        for m in requests[2]["messages"]
        if m["role"] == "tool"
    )
    return copies, len(requests)


def run():
    print("cells / historical differences / corrected differences", *compare())
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        Path("example.py").write_text("value = 1\n")
        parent = Path.cwd()
        (parent / "repo").mkdir()
        for cache in (None, 0, 128):
            with chdir(parent / "repo"):
                observations = [
                    route_probe(route, parent, cache)
                    for route in (direct, legacy, fixed)
                ]
                if observations[0] != observations[2]:
                    raise ValueError("different tool view")
                print("reported cache, (copies, requests)", cache, observations)
        for label, p in (
            ("mixed", packet()),
            ("legacy", packet(OLD, "stop", False, "Done.")),
            ("cut", packet(OLD, "length", False, "Partial.")),
            ("modern", packet(None)),
        ):
            runs = [exercise(p, route, 1048576) for route in (direct, legacy, fixed)]
            if runs[0] != runs[2]:
                raise ValueError("direct and adapted payloads differ")
            print(
                label,
                "actions / requests, direct, historical, corrected",
                [(n, len(reqs)) for n, reqs in runs],
            )
        for window in (8192, 65536, 1048576):
            runs = [
                exercise(packet(None), route, window)
                for route in (direct, legacy, fixed)
            ]
            if runs[0] != runs[2]:
                raise ValueError("different request")
            print(
                "window / cap on second call",
                window,
                [reqs[1]["max_tokens"] for _, reqs in runs],
            )


if __name__ == "__main__":
    run()
