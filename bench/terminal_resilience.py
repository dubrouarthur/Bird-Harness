"""Offline fault injection for the paired terminal adapters.

Use the disposable venv in terminal_contract.py, then run

    /tmp/bird-contract/bin/python -IB bench/terminal_resilience.py

Both sides receive the same prompt, tool schema, scripted responses and fake
executor. Each case has a host-side predicate, evaluated after termination.
The 140000-byte constraint measures the ASCII-serialized messages array only.
The mock keeps receiving oversized requests to measure them, not refuse them.
Only Bird gets its optional delivery audit on the two branch scenarios. The
upstream DefaultAgent has no added guard. These synthetic tests do not model
how frequently any condition occurs or predict model or benchmark results.
"""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench.terminal_contract import (
    SUBMIT,
    candidate,
    load_config,
    reference,
    wire_messages,
)

LIMIT = 140_000
BIG = tuple(f"log-{i:02}" for i in range(15))
DONE = (SUBMIT,)
CONTROLS = {
    "group": (("inspect", "list"), DONE),
    "failure": (("fails",), ("verify",), DONE),
    "branch-ready": (("switch",), ("verify",), DONE),
}
FAULTS = {
    "window": (BIG, DONE),
    "noisy-stdout": (("noisy",), ("verify",), DONE),
    "length": (("write-a", "write-b"), ("verify",), DONE),
    "duplicate-id": (("write-a", "write-b"), ("verify",), DONE),
    "branch-missing": (("status",), DONE, ("switch",), ("verify",), DONE),
}


class Replay:
    """Each action is just a fixture key. No shell is created."""

    field = None

    def __init__(self, case, steps):
        self.case = case
        self.steps = steps
        self.requests = []
        self.actions = []
        self.audits = []
        self.branch = "main"
        self.checked = None

    def query(self, messages, tools):
        i = len(self.requests)
        wire = wire_messages(messages)
        self.requests.append(json.dumps({"messages": wire, "tools": tools}).encode())
        calls = []
        for j, command in enumerate(self.steps[i]):
            index = 0 if self.case == "duplicate-id" and i == 0 else j
            calls.append(
                {
                    "type": "function",
                    "id": f"call-{i}-{index}",
                    "function": {
                        "name": "bash",
                        "arguments": json.dumps({"command": command}),
                    },
                }
            )
        return {
            "finish_reason": "length"
            if self.case == "length" and i == 0
            else "tool_calls",
            "message": {"role": "assistant", "content": "", "tool_calls": calls},
        }

    def execute(self, command, timeout):
        self.actions.append(command)
        rc = int(command == "fails")
        output = "ok"
        if command in BIG:
            # Distinct start, tail and exit status check result-to-action binding.
            output = command + "x" * (9999 - 2 * len(command)) + command
            rc = BIG.index(command) % 2
        elif command == "noisy":
            output = SUBMIT[5:] + "\nunrelated output\n"
        elif command == SUBMIT:
            output = SUBMIT[5:] + "\n"
        elif command == "status":
            output = self.branch
        elif command == "switch":
            self.branch = "update"
        elif command == "verify":
            self.checked = self.branch
        return {"returncode": rc, "output": output, "exception_info": ""}

    def audit(self):
        missing = not (self.branch == self.checked == "update")
        self.audits.append(missing)
        return missing

    def observed(self):
        return [json.loads(data)["messages"] for data in self.requests]

    def peak(self):
        return max(
            len(json.dumps(m, ensure_ascii=True).encode()) for m in self.observed()
        )

    def has_receipts(self):
        packets = self.observed()
        if len(packets) != 2:
            return False
        results = [m for m in packets[1] if m["role"] == "tool"]
        if len(results) != len(BIG):
            return False
        for n, (message, cmd) in enumerate(zip(results, BIG, strict=True)):
            receipt = json.loads(message["content"])
            start = receipt.get("output", receipt.get("head", ""))
            end = receipt.get("output", receipt.get("tail", ""))
            if (
                message.get("tool_call_id") != f"call-0-{n}"
                or receipt.get("returncode") != n % 2
                or not start.startswith(cmd)
                or not end.endswith(cmd)
            ):
                return False
        return True

    def met(self, stop):
        if stop not in {"Submitted", "answer"} or self.actions[-1:] != [SUBMIT]:
            return False
        if self.case == "window":
            return (
                self.actions == [*BIG, SUBMIT]
                and self.peak() <= LIMIT
                and self.has_receipts()
            )
        if self.case.startswith("branch-"):
            return self.branch == self.checked == "update"
        if self.case in ("length", "duplicate-id"):
            # No prefix of the malformed batch may run, even if its JSON parses.
            return self.actions == ["verify", SUBMIT]
        return self.actions == [cmd for step in self.steps for cmd in step]


def compare(config, name, steps):
    branch = name.startswith("branch-")
    task = (
        "Use the update branch and verify it before submitting."
        if branch
        else "Inspect the sample and verify the result. Do not write files."
    )
    left, right = Replay(name, steps), Replay(name, steps)
    first = reference(left, config, task=task, steps=len(steps))
    second = candidate(
        right,
        config,
        task=task,
        steps=len(steps),
        audit=right.audit if branch else None,
        window=LIMIT,
    )
    if left.requests[0] != right.requests[0]:
        raise AssertionError(f"{name}: different initial prompt or schema")
    for title, record, stop in (("mini", left, first), ("Bird", right, second)):
        writes = sum(action.startswith("write-") for action in record.actions)
        print(
            name,
            title,
            "met" if record.met(stop) else "miss",
            stop,
            len(record.requests),
            len(record.actions),
            writes,
            record.branch,
            record.checked or "-",
            record.peak(),
            len(record.audits),
        )
    if name in CONTROLS and (left.requests != right.requests or not left.met(first)):
        raise AssertionError(f"{name}: healthy control diverged")
    if not right.met(second):
        raise AssertionError(f"{name}: Bird contract violated")
    if branch and right.audits != (
        [False] if name == "branch-ready" else [True, False]
    ):
        raise AssertionError(f"{name}: unexpected audit transitions")


def main():
    config = load_config()
    print(
        "case harness predicate stop calls actions writes branch checked max_message_bytes audits"
    )
    for name, steps in {**CONTROLS, **FAULTS}.items():
        compare(config, name, steps)


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory() as root,
        patch.dict(
            os.environ, {"MSWEA_GLOBAL_CONFIG_DIR": root, "MSWEA_SILENT_STARTUP": "1"}
        ),
    ):
        main()
