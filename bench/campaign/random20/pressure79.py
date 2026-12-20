"""Offline retention checks. No recorded trajectory or external task is loaded."""

import collections
import contextlib
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from token_count79 import count as token_count

CONFIGS = {
    "short": (12288, 3),
    "long": (16384, 135),
    "default": (65536, 135),
    "tight": (12288, 135),
    "oversized": (8192, 220),
}
SUMMARY = (
    "MODEL_MEMORY_SAMPLE. The units were inspected in sequence. No implementation "
    "has been committed yet. Preserve source requirements. Continue the checks."
)
START = "INITIAL_REQUIREMENT"
MIDDLE = "MID_REQUIREMENT"
TAIL = "FINAL_REQUIREMENT"


PREFIX = "[Earlier project_read requests, with reported total lines. File contents cleared. Reopen as needed.]\n"
CLEARED = "[old result cleared to save room: call the tool again if you still need it]"


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def inspect(msgs, known):
    order = []
    direct = cleared = indexed = index_count = 0
    pending = []

    def remember(path, total=None):
        if path not in known or (
            total is not None and (type(total) is not int or total != 28)
        ):
            raise ValueError("Unexpected path or reported total")
        order.append([path, total] if total is not None else path)

    for row in msgs:
        text = row.get("content") or ""
        role = row.get("role")
        if pending and role != "tool":
            raise ValueError("Tool observations not adjacent to their calls")
        if "[Earlier project_read" in text:
            if (
                role != "assistant"
                or row.get("tool_calls")
                or not text.startswith(PREFIX)
            ):
                raise ValueError(
                    "Wrong role, mixed content or invalid read index header"
                )
            data = json.loads(text[len(PREFIX) :])
            if not isinstance(data, list) or not data:
                raise ValueError("Index must contain one non-empty JSON array")
            index_count += 1
            for item in data:
                if (
                    not isinstance(item, list)
                    or len(item) != 2
                    or type(item[1]) is not int
                ):
                    raise ValueError("Malformed index record")
                remember(*item)
                indexed += 1
        for call in row.get("tool_calls") or []:
            if role != "assistant" or not call.get("id"):
                raise ValueError("Bad call id or role")
            fn = call["function"]
            args = fn["arguments"]
            args = json.loads(args) if isinstance(args, str) else args
            path = args["path"] if fn["name"] == "project_read" else None
            pending.append((call["id"], path))
        if role == "tool":
            if not pending or pending[0][0] != row.get("tool_call_id"):
                raise ValueError("Unexpected tool result or tool id")
            _, path = pending.pop(0)
            if path is None:
                continue
            direct += 1
            if CLEARED in text:
                if text != "Total lines: 28\n" + CLEARED:
                    raise ValueError("Unknown cleared read format")
                remember(path, 28)
                cleared += 1
            else:
                remember(path)
    if pending:
        raise ValueError("Orphan tool call")
    paths = [x[0] if isinstance(x, list) else x for x in order]
    if paths != sorted(set(paths)):
        raise ValueError("Duplicated or reordered file")
    # Only the deterministic synthetic request ledger is persisted, never the messages.
    return {
        "message_bytes": len(encode(msgs)),
        "direct": direct,
        "cleared": cleared,
        "indexed": indexed,
        "indexes": index_count,
        "occurrences": direct + indexed,
        "order": order,
    }


def request(count):
    lines = [
        f"- [ ] R{i:04d} · Unité {i} « éligible » — garder les seuils exacts, conserver les lignes vides et le tri stable.\n"
        for i in range(count)
    ]
    middle = MIDDLE + "\n\n```python\nassert quantity.CAP == 12\n```\n\n"
    return (
        START
        + "\n\n# Capacity\n\nRaise the limit to 12. Verify behavior.\n\n"
        + "".join(lines[: count // 2])
        + middle
        + "".join(lines[count // 2 :])
        + "\n"
        + TAIL
        + "\nUse a new branch from main and commit your changes.\n"
    )


def git(*args):
    return subprocess.check_output(["git", *args], timeout=10).decode().strip()


def cell(pkg, label, mode):
    sys.path.insert(0, str(pkg))
    from birds import standalone

    assert Path(standalone.__file__).resolve() == pkg / "birds/standalone.py"
    window, nr = CONFIGS[mode]
    task = request(nr)
    with tempfile.TemporaryDirectory() as temp, contextlib.chdir(temp):
        git("init", "-q", "-b", "main")
        git("config", "--local", "user.name", "Synthetic")
        git("config", "--local", "user.email", "fixture@example.invalid")
        Path("quantity.py").write_text("CAP=10\n")
        Path("test_capacity.py").write_text(
            "import unittest, quantity\nclass Capacity(unittest.TestCase):\n"
            " def test_cap(self): self.assertEqual(quantity.CAP,12)\n"
        )
        Path("units").mkdir()
        files = [f"units/unit{i:03d}.py" for i in range(100)]
        for i, p in enumerate(files):
            Path(p).write_text(
                "".join(
                    f"ENTRY_{i:03d}_{j:03d} = {i + j}  # synthetic reference text for unit {i}\n"
                    for j in range(28)
                )
            )
        git("add", "--", "units", "quantity.py", "test_capacity.py")
        git("commit", "-qm", "Initial state")
        original = git("rev-parse", "HEAD")

        def run(command):
            return "project_run", {"command": command}

        steps = [run("git switch -c capacity")]
        steps.extend(("project_read", {"path": file}) for file in files)
        steps.append(
            (
                "project_edit",
                {"path": "quantity.py", "edits": [{"old": "CAP=10", "new": "CAP=12"}]},
            )
        )
        steps.extend(
            map(
                run,
                [
                    "python3 -m unittest -q test_capacity",
                    "git status --short",
                    "git add -- quantity.py",
                    "git commit -m capacity -- quantity.py",
                ],
            )
        )
        c = collections.Counter()
        prior_system = None
        sends = []
        code = standalone.Project.rpc.__code__

        def observe(frame, event, value):
            if event != "return":
                return
            if (
                frame.f_code is code
                and frame.f_locals["name"] == "project_read"
                and not frame.f_locals["args"].get("full")
            ):
                c["reads"] += 1
            if (
                frame.f_code.co_name in {"microcompact", "handoff", "shrink_messages"}
                and value is True
            ):
                c[frame.f_code.co_name] += 1

        def provider(payload, timeout):
            nonlocal prior_system
            c["calls"] += 1
            if c["calls"] > 230:
                raise RuntimeError("Unexpected retry count")
            msgs = payload["messages"]
            item = inspect(msgs, files[: c["reads"]])
            observer = sys.getprofile()
            sys.setprofile(None)
            try:
                item["prompt_tokens"] = token_count(payload)
            finally:
                sys.setprofile(observer)
            for key, value in item.items():
                if key != "order":
                    c[key] += value
            sends.append(
                dict(
                    call=c["calls"],
                    proposed=c["proposals"],
                    reads=c["reads"],
                    summary=int(not payload.get("tools")),
                    **item,
                )
            )
            c["max_messages"] = max(c["max_messages"], len(msgs))
            if prior_system is None:
                prior_system = msgs[0]
            c["system_changed"] += int(
                msgs[0] != prior_system or msgs[0].get("role") != "system"
            )
            full = [m for m in msgs if m.get("content") == task]
            intact = len(full) == 1 and full[0]["role"] == "user" and msgs[1] == full[0]
            c["intact"] += int(intact)
            c["after_100"] += int(c["reads"] >= 100)
            c["after_100_intact"] += int(c["reads"] >= 100 and intact)
            pending = []
            for m in msgs:
                role = m["role"]
                text = m.get("content") or ""
                if role == "user" and text.startswith(START):
                    c["middle"] += int(MIDDLE in text)
                    c["tail"] += int(TAIL in text)
                if "MODEL_MEMORY_SAMPLE" in text:
                    c["summary_as_user"] += int(role == "user")
                    c["summary_as_assistant"] += int(role == "assistant")
                    c["summary_in_harness"] += int("<bird-harness>" in text)
                if role == "assistant":
                    pending.extend([t["id"] for t in m.get("tool_calls", [])])
                if role == "tool":
                    if not pending or m.get("tool_call_id") != pending[0]:
                        c["unpaired"] += 1
                    elif pending:
                        pending.pop(0)
            c["unpaired"] += len(pending)
            if not payload.get("tools"):
                c["summaries"] += 1
                return {
                    "choices": [
                        {"message": {"content": SUMMARY}, "finish_reason": "stop"}
                    ]
                }
            i = c["proposals"]
            if i >= len(steps):
                return {
                    "choices": [
                        {"message": {"content": "Complete."}, "finish_reason": "stop"}
                    ]
                }
            c["proposals"] += 1
            name, args = steps[i]
            tool = {
                "id": f"t{i}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
            return {
                "choices": [
                    {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
                ]
            }

        sys.setprofile(observe)
        try:
            result = standalone.session(
                task,
                model="offline-fixed",
                effort="high",
                transport=provider,
                prefix=[],
                external_limits=True,
                context_window=window,
                max_output_tokens=2048,
            )
        finally:
            sys.setprofile(None)
        committed = (
            git("rev-parse", "HEAD") != original
            and git("rev-parse", "main") == original
            and git("diff", "--name-only", original, "HEAD") == "quantity.py"
            and git("show", "HEAD:quantity.py") == "CAP=12"
            and not git("status", "--porcelain")
        )
        counters = [
            "prompt_tokens",
            "message_bytes",
            "occurrences",
            "direct",
            "cleared",
            "indexed",
            "indexes",
            "reads",
            "proposals",
            "calls",
            "intact",
            "middle",
            "tail",
            "after_100",
            "after_100_intact",
            "system_changed",
            "unpaired",
            "microcompact",
            "handoff",
            "shrink_messages",
            "summaries",
            "summary_as_user",
            "summary_as_assistant",
            "summary_in_harness",
            "max_messages",
        ]
        return dict(
            sends=sends,
            build=label,
            mode=mode,
            window=window,
            request_chars=len(task),
            **{k: c[k] for k in counters},
            stop=result["stop"],
            outstanding=int(bool(result["outstanding"])),
            committed=int(committed),
            request_sha256=hashlib.sha256(task.encode()).hexdigest(),
        )


def main():
    pkg = Path(sys.argv[1]).resolve()
    from birds import standalone

    if standalone.VERSION not in {"0.1.7.dev78", "0.1.7.dev79"}:
        raise ValueError("Use a pinned source directory in PYTHONPATH")
    label = "i" + standalone.VERSION[-2:]
    digest = hashlib.sha256()
    for f in sorted((pkg / "birds").rglob("*.py")):
        digest.update(
            f.relative_to(pkg).as_posix().encode()
            + b"\0"
            + hashlib.sha256(f.read_bytes()).digest()
        )
    with tempfile.TemporaryDirectory() as home:
        os.environ.clear()
        os.environ.update(
            HOME=home,
            LANG="C.UTF-8",
            GIT_CONFIG_NOSYSTEM="1",
            PYTHONDONTWRITEBYTECODE="1",
            PATH=str(Path(sys.executable).parent) + ":/usr/bin:/bin",
        )
        writer = None
        for mode in ("default", "short", "long", "tight", "oversized"):
            report = cell(pkg, label, mode)
            report.pop("sends")
            report["package_py_sha256"] = digest.hexdigest()
            if writer is None:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=report.keys(), lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(report)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
