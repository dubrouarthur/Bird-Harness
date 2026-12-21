"""Offline standalone black box. All files and receipts are generated from scratch.

Set PYTHONPATH to the target checkout. Use --gate to require post-stage
visibility and the English and French verification reminders. The optional
verification controls are descriptive only. Requests are fully scripted.
"""

import argparse
import csv
import json
import os
import shlex
import subprocess
import sys
import tempfile
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from birds import standalone as cli

# Run by absolute path in a clean checkout, with PYTHONPATH set to its root.
if Path(cli.__file__).resolve().parent.parent != Path.cwd().resolve():
    raise RuntimeError("Run from the root of the candidate repository.")

ASK = {
    "en": "Fix the length adjustment. Manually verify the result before finishing.",
    "fr": "Corrige la longueur. Vérifie manuellement le résultat avant de terminer.",
    "facultatif": "Corrige la longueur. La vérification est facultative.",
    "optional": "Fix the length adjustment. Verification is optional.",
}
TEST = "python3 -B -c 'from size import adjust; assert adjust(13)==17; print(14217)'"


def do(command):
    return ("project_run", {"command": command})


def git(*args):
    return subprocess.check_output(
        ["git", *args], text=True, stderr=subprocess.PIPE, timeout=10
    )


def run(kind, probe=None, verify=False, repeat=1):
    with (
        tempfile.TemporaryDirectory() as home,
        chdir(home),
        patch.dict(
            os.environ,
            {"HOME": home, "LANG": "C.UTF-8", "PATH": "/usr/bin:/bin", "TMPDIR": home},
            clear=True,
        ),
    ):
        Path("repo").mkdir()
        with chdir("repo"):
            git("init", "-b", "main", "-q")
            p = Path("size.py")
            p.write_text("def adjust(size):\n    return size + 2\n")
            git("add", "size.py")
            git(
                "-c",
                "user.name=Local",
                "-c",
                "user.email=local@example.invalid",
                "commit",
                "-qm",
                "fixture",
            )
            head = git("rev-parse", "HEAD")
            red = subprocess.run(
                shlex.split(TEST), check=False, capture_output=True, timeout=10
            )
            assert red.returncode == 1 and b"AssertionError" in red.stderr
            actions = [
                ("project_read", {"path": "size.py"}),
                (
                    "project_edit",
                    {
                        "path": "size.py",
                        "edits": [{"old": "size + 2", "new": "size + 4"}],
                    },
                ),
            ]
            if probe:
                actions += [do(probe)] * repeat + [do("git add size.py"), do(probe)]
            if verify:
                actions += [do(TEST)]
            history = []

            def reply(payload, timeout):
                n = len(history)
                assert n < 30 and timeout is None
                history.append(payload["messages"][-1]["content"] or "")
                if n >= len(actions):
                    return {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "content": "Adjusted.",
                                },
                                "finish_reason": "stop",
                            }
                        ]
                    }
                kind, args = actions[n]
                call = {
                    "id": f"call-{n}",
                    "type": "function",
                    "function": {"name": kind, "arguments": json.dumps(args)},
                }
                return {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": None,
                                "tool_calls": [call],
                            },
                            "finish_reason": "tool_calls",
                        }
                    ]
                }

            trace = Path(home).resolve() / "trace.json"
            result = cli.session(
                ASK[kind],
                model="fixture",
                effort="high",
                prefix=[
                    "env",
                    "-i",
                    f"HOME={home}",
                    "PATH=/usr/bin:/bin",
                    "LANG=C.UTF-8",
                    f"TMPDIR={home}",
                ],
                transport=reply,
                trajectory=trace,
                external_limits=True,
                context_window=1048576,
                max_output_tokens=393216,
            )
            steps = json.loads(trace.read_text())["steps"]
            outputs = [
                obs["content"]
                for s in steps
                for obs in s.get("observation", {}).get("results", [])
            ]
            assert git("rev-parse", "HEAD") == head
            assert p.read_text() == "def adjust(size):\n    return size + 4\n"
            assert git("status", "--short") == (
                "M  size.py\n" if probe else " M size.py\n"
            )
            assert subprocess.check_output(shlex.split(TEST), timeout=10) == b"14217\n"
            target = "M  size.py" if probe == "git status --short" else "1 file changed"
            assert (
                len(history) == result["provider_requests"]
                and result["stop"] == "answer"
            )
            assert sum("14217" in x for x in outputs) == int(verify)
            return [
                kind,
                probe or "-",
                repeat if probe else 0,
                int(verify),
                len(history),
                len(outputs),
                result.get("stop"),
                int(bool(result["outstanding"])),
                result["work_counters"]["runs_refused"],
                result["work_counters"]["gates"],
                int(any(target in x for x in outputs)),
                sum("14217" in x for x in outputs),
            ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args()
    rows = []
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "language",
            "git_probe",
            "pre_stage_calls",
            "check_scripted",
            "sends",
            "observations",
            "stop",
            "outstanding",
            "refused",
            "gates",
            "observed_staged",
            "check_passed",
        ]
    )
    for probe in ("git diff --cached --stat", "git status --short"):
        for repeat in (1, 2, 3):
            rows.append(run("en", probe, True, repeat=repeat))
            writer.writerow(rows[-1])
            sys.stdout.flush()
    for kind in ASK:
        for probe, verify in [
            (None, False),
            ("git status --short", False),
            (None, True),
        ]:
            rows.append(run(kind, probe, verify))
            writer.writerow(rows[-1])
            sys.stdout.flush()
    if args.gate:
        if any(not r[10] for r in rows if r[1] != "-"):
            raise SystemExit("Missing staged observation")
        if any(not r[9] for r in rows if r[0] in ("en", "fr") and not r[3]):
            raise SystemExit("Missing verification reminder")
        if any(r[9] or not r[11] for r in rows if r[3]):
            raise SystemExit("Verification not recognized")
