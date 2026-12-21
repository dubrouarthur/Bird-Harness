"""Offline Git and reader replay with scripted replies and no provider usage fields.

The warm arm reads an actual generated tree of dispatch tables, then asks
Git for a clean-tree receipt before the target reads. It changes no checks
or limits in the agent. Only aggregate counts go to stdout.

Run this same file against each checkout using PYTHONPATH set to its root.
The default covers three profiles × two layouts × three page counts.
Pass --warm 119 to cross the history pressure threshold near the last
pages, or --warm 118 for the just-below-threshold negative control.
Use --all to run all 20 cases and --gate to require the H140 invariants.
These are scripted transport requests, not solved tasks or billed tokens.
"""

import csv
import json
import os
import subprocess
import sys
import tempfile
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

HEADER = (
    "profile",
    "pages",
    "layout",
    "model_requests",
    "target_requests",
    "tool_actions",
    "first_visible",
    "last_visible",
    "micro",
    "full",
    "content_chars",
    "peak_content_chars",
    "offered",
    "status",
)
LONG = (1048576, 393216)
SMALL = (65536, 8192)
ROWS = 120


def git(*args):
    return subprocess.check_output(
        ["git", *args], stderr=subprocess.PIPE, timeout=10, text=True
    ).strip()


def prepare(pages, layout, warm):
    git("init", "-q", "-b", "main")
    selectors = []
    for i in range(warm):
        file = f"catalog_{i:03}.py"
        body = "".join(
            f"route_{i:03}_{j:03} = ('GET', '/catalog/{i:03}/{j:03}', 'handler_{i:03}_{j:03}')\n"
            for j in range(188)
        )
        Path(file).write_text(body)
        selectors.append({"path": file})
    targets = []
    for i in range(pages):
        file = "target.py" if layout == "same" else f"target_{i}.py"
        start = ROWS * i + 1 if layout == "same" else 1
        with Path(file).open("a") as out:
            out.writelines(
                f"var_{ROWS * i + j:04d} = '{'x' * 27}'\n" for j in range(1, ROWS + 1)
            )
        targets.append({"path": file, "start": start, "to_line": start + ROWS - 1})
    git("add", "--", ".")
    git(
        "-c",
        "user.name=Offline Replay",
        "-c",
        "user.email=replay@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    return selectors, targets


def check_pairs(messages):
    """Assistant calls and their tool replies must still match after trimming."""
    pending = []
    for msg in messages:
        if msg["role"] == "tool":
            assert pending and msg["tool_call_id"] == pending.pop(0)
        else:
            assert not pending
            pending = [t["id"] for t in msg.get("tool_calls", [])]
            assert all(pending) and len(pending) == len(set(pending))
    assert not pending


def replay(pages=8, layout="same", *, profile="named-long", warm=0):
    from birds import standalone as cli

    if not __debug__:
        raise RuntimeError("Run without -O so validation stays enabled.")
    assert profile in ("named-long", "named-small", "unnamed-long")
    assert layout in ("same", "distinct") and pages in (6, 7, 8)
    assert not warm or (profile == "named-long" and 110 <= warm <= 124)
    small = profile == "named-small"
    named = profile != "unnamed-long"
    window, output = SMALL if small else LONG
    task = (
        "Fix this bug, create a new branch from main and commit your changes."
        if named
        else "Fix this bug and commit your changes."
    )
    with (
        tempfile.TemporaryDirectory() as d,
        chdir(d),
        patch.dict(
            os.environ,
            {"HOME": d, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            clear=True,
        ),
    ):
        Path("repo").mkdir()
        os.environ.update(
            GIT_AUTHOR_DATE="2020-01-01T00:00:00Z",
            GIT_COMMITTER_DATE="2020-01-01T00:00:00Z",
        )
        with chdir("repo"):
            catalog, targets = prepare(pages, layout, warm)
            root = git("rev-parse", "HEAD")
            issued = []
            sent = []
            visible = []
            offered = False
            warm_turns = 0
            rpc = cli.Project.rpc

            def check_rpc(project, name, args):
                if name not in ("head", "git_receipt", "project_read") and not (
                    name == "project_run"
                    and args.get("command") == "git status --short"
                ):
                    raise AssertionError("unexpected tool")
                return rpc(project, name, args)

            def send(payload, timeout):
                nonlocal warm_turns, offered
                assert timeout is None and len(sent) < 240
                assert payload["reasoning_effort"] == "high"
                if not sent:
                    offered = any(
                        t["function"]["name"] == "project_commit"
                        for t in payload["tools"]
                    )
                    assert offered == named and payload["max_tokens"] == output
                messages = payload["messages"]
                check_pairs(messages)
                contents = [m.get("content") or "" for m in messages]
                tools = [m["content"] for m in messages if m["role"] == "tool"]
                sent.append(sum(map(len, contents)))
                if catalog:
                    batch = [("project_read", x) for x in catalog[:3]]
                    del catalog[:3]
                    warm_turns += 1
                elif warm and warm_turns == (warm + 2) // 3:
                    batch = [("project_run", {"command": "git status --short"})]
                    warm_turns += 1
                else:
                    present = [
                        any(f"var_{ROWS * i + 60:04d} = " in text for text in tools)
                        for i in range(pages)
                    ]
                    visible.append(sum(present))
                    if len(issued) < pages:
                        index = len(issued)
                    elif len(issued) < 22 and not all(present):
                        index = present.index(False)
                    else:
                        return {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "Observed.",
                                    },
                                    "finish_reason": "stop",
                                }
                            ]
                        }
                    issued.append(index)
                    batch = [("project_read", targets[index])]
                calls = [
                    {
                        "id": f"action_{len(sent)}_{n}",
                        "type": "function",
                        "function": {"name": name, "arguments": json.dumps(args)},
                    }
                    for n, (name, args) in enumerate(batch)
                ]
                return {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": None,
                                "tool_calls": calls,
                            },
                            "finish_reason": "tool_calls",
                        }
                    ]
                }

            path = Path(d).resolve() / "trace.json"
            with patch.object(cli.Project, "rpc", check_rpc):
                result = cli.session(
                    task,
                    model="fixture",
                    effort="high",
                    prefix=[
                        "env",
                        "-i",
                        f"HOME={d}",
                        "PATH=/usr/bin:/bin",
                        "LANG=C.UTF-8",
                    ],
                    transport=send,
                    trajectory=path,
                    external_limits=True,
                    context_window=window,
                    max_output_tokens=output,
                )
            assert git("rev-parse", "HEAD") == root and not git("status", "--short")
            steps = json.loads(path.read_text())["steps"]
            tools = [t for s in steps for t in s.get("tool_calls", [])]
            observations = [
                o for s in steps for o in s.get("observation", {}).get("results", [])
            ]
            assert len(tools) == len(observations)
            pending = len(issued) + warm + int(bool(warm)) - len(tools)
            assert pending == 0 or (result["stop"] == "no_progress" and pending == 1)
            for tool, obs in zip(tools, observations, strict=True):
                assert tool["tool_call_id"] == obs["source_call_id"]
                if tool["function_name"] == "project_read":
                    assert (
                        obs["content"].startswith("Total lines:")
                        and "Next page:" not in obs["content"]
                    )
            assert len({t["tool_call_id"] for t in tools}) == len(tools)
            assert len(sent) == result["provider_requests"] and result["stop"] in (
                "answer",
                "no_progress",
            )
            assert (
                result["outstanding"] or result["stop"] == "no_progress"
            )  # Script never claims to have delivered a patch.
            c = result["work_counters"]
            return dict(
                zip(
                    HEADER,
                    (
                        profile if not warm else f"named-long+{warm}",
                        pages,
                        layout,
                        len(sent),
                        len(sent) - warm_turns,
                        len(tools),
                        visible[pages],
                        visible[-1],
                        c["microcompactions"],
                        c["compactions"],
                        sum(sent),
                        max(sent),
                        int(offered),
                        result["stop"],
                    ),
                    strict=True,
                )
            )


def matrix(*, warm=0):
    if warm:
        yield replay(8, "same", warm=warm)
        return
    for profile in ("named-long", "named-small", "unnamed-long"):
        for pages in (6, 7, 8):
            for layout in ("same", "distinct"):
                yield replay(pages, layout, profile=profile)


def check_gate(rows):
    """Fail closed on a changed case mix, a lost marker or a new reread."""
    expected = {
        (p, n, t): 0
        for p in ("named-long", "named-small", "unnamed-long")
        for n in (6, 7, 8)
        for t in ("same", "distinct")
    }
    expected.update({(f"named-long+{k}", 8, "same"): k for k in (118, 119)})
    for r in rows:
        key = (r["profile"], r["pages"], r["layout"])
        if key not in expected:
            raise ValueError(f"Unknown or duplicate case {key}")
        warm = expected.pop(key)
        pages = r["pages"]
        required = {
            "status": "answer",
            "model_requests": pages + 2 + (warm + 2) // 3 + int(bool(warm)),
            "target_requests": pages + 2,
            "tool_actions": pages + warm + int(bool(warm)),
            "first_visible": pages,
            "last_visible": pages,
            "micro": int(warm == 119),
            "full": 0,
            "offered": int(r["profile"] != "unnamed-long"),
        }
        for field, value in required.items():
            if r[field] != value:
                raise ValueError(f"{key} {field} expected {value}, got {r[field]}")
        if warm and r["peak_content_chars"] < 1_500_000:
            raise ValueError(f"{key} insufficient history")
    if expected:
        raise ValueError(f"Missing cases {sorted(expected)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--warm", type=int, default=0, choices=[0, *range(110, 125)])
    choices.add_argument("--all", action="store_true", help="Run all 20 cases.")
    choices.add_argument(
        "--gate", action="store_true", help="Run all 20 and require H140 invariants."
    )
    args = parser.parse_args()
    writer = csv.DictWriter(sys.stdout, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    rows = []
    for warm in (0, 118, 119) if args.gate or args.all else (args.warm,):
        for row in matrix(warm=warm):
            rows.append(row)
            writer.writerow(row)
            sys.stdout.flush()
    if args.gate:
        check_gate(rows)
