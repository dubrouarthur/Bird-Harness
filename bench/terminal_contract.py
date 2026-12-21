"""Offline transcript check against the upstream mini-swe-agent 2.4.6 controller.

From this checkout, install the reference only in a disposable environment:

    python3.12 -m venv /tmp/bird-contract
    /tmp/bird-contract/bin/python -m pip install mini-swe-agent==2.4.6
    /tmp/bird-contract/bin/python -IB bench/terminal_contract.py

The test imports the reference prompt, schema, parser, renderer and DefaultAgent.
The provider and all command results are scripted in memory. The test compares
the bytes at the shared chat adapter boundary for well-formed calls. It does
not test LiteLLM, HTTP, sandbox semantics, tool rejection or model quality.
"""

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

TASK = "Check the workspace, inspect the sample and run local tests. No network."
# Fix template variables rather than embedding details of the host in the hash.
PLATFORM = {
    "system": "Linux",
    "release": "6.1",
    "version": "fixture",
    "machine": "x86_64",
}
SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
STEPS = (
    ("pwd", "ls"),
    ("special",),
    ("error",),
    ("long",),
    ("boundary", "silent"),
    ("exception",),
    (SUBMIT,),
)
DEFAULT_STEPS = len(STEPS)
RESULTS = {
    "pwd": (0, "/work\n"),
    "ls": (0, "a.py\ntest_a.py\n"),
    "special": (0, "<abc> & 'xyz' été\f\n"),
    "error": (1, "Failure at line 42"),
    "long": (0, "a" * 7000 + "b" * 5000),
    "boundary": (0, "c" * 10000),
    "silent": (0, ""),
    "exception": (1, "test failed"),
    SUBMIT: (0, SUBMIT[5:] + "\n"),
}


def wire_messages(messages):
    # mini attaches local bookkeeping (extra). Project both loops onto
    # the same provider fields, preserving tool order and argument bytes.
    wire = []
    for message in messages:
        fields = (
            "role",
            "content",
            "tool_calls",
            "tool_call_id",
            "reasoning",
            "reasoning_content",
        )
        if set(message).difference(fields, {"extra"}):
            raise AssertionError("unrecognized message field")
        row = {key: message[key] for key in fields if key in message}
        wire.append(row)
    return wire


class Script:
    """Only these synthetic inputs and observations are available to each loop."""

    def __init__(self, field):
        self.field = field
        self.requests = []
        self.executed = []

    def execute(self, command, timeout):
        self.executed.append(command)
        rc, output = RESULTS[command]
        return {
            "output": output,
            "returncode": rc,
            "exception_info": "timeout" if command == "exception" else "",
        }

    def query(self, messages, tools):
        i = len(self.requests)
        wire = wire_messages(messages)
        retained = [
            (key, m[key])
            for m in wire
            for key in ("reasoning", "reasoning_content")
            if key in m
        ]
        expected = (
            [(self.field, f"fixture-{n}") for n in range(i)] if self.field else []
        )
        if retained != expected:
            raise AssertionError(f"unexpected continuation at request {i + 1}")
        payload = {
            "model": "fixture",
            "temperature": 0,
            "max_tokens": 16384,
            "messages": wire,
            "tools": tools,
        }
        self.requests.append(json.dumps(payload).encode())
        calls = [
            {
                "id": f"run{i}_{j}",
                "type": "function",
                "function": {
                    "name": "bash",
                    "arguments": json.dumps({"command": command}),
                },
            }
            for j, command in enumerate(STEPS[i])
        ]
        message = {
            "role": "assistant",
            "content": "Checking." if i % 2 else "",
            "tool_calls": calls,
        }
        # Simulate a provider returning metadata even in the disabled arm.
        message[self.field or "reasoning"] = f"fixture-{i}"
        return {"finish_reason": "tool_calls", "message": message}


def reference(script, config, *, task=TASK, steps=DEFAULT_STEPS):
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.environments.local import LocalEnvironment
    from minisweagent.models.utils.actions_toolcall import (
        BASH_TOOL,
        format_toolcall_observation_messages,
        parse_toolcall_actions,
    )

    class Model:
        @staticmethod
        def serialize():
            return {}

        @staticmethod
        def get_template_vars():
            return {}

        @staticmethod
        def format_message(**kwargs):
            return kwargs

        @staticmethod
        def query(messages):
            choice = script.query(messages, [BASH_TOOL])
            answer = choice["message"]
            if script.field is None:
                # Match the requested adapter policy before entering mini history.
                answer.pop("reasoning", None)
            actions = parse_toolcall_actions(
                [
                    SimpleNamespace(
                        id=c["id"], function=SimpleNamespace(**c["function"])
                    )
                    for c in answer["tool_calls"]
                ],
                format_error_template=config["model"]["format_error_template"],
                template_kwargs={"finish_reason": choice["finish_reason"]},
            )
            return {**answer, "extra": {"actions": actions}}

        @staticmethod
        def format_observation_messages(message, outputs, template_vars):
            return format_toolcall_observation_messages(
                actions=message["extra"]["actions"],
                outputs=outputs,
                observation_template=config["model"]["observation_template"],
                template_vars=template_vars,
            )

    class Environment:
        @staticmethod
        def serialize():
            return {}

        @staticmethod
        def get_template_vars():
            return PLATFORM.copy()

        def execute(self, action):
            result = script.execute(action["command"], 30)
            LocalEnvironment._check_finished(self, result)
            return result

    agent = DefaultAgent(
        Model(),
        Environment(),
        step_limit=steps,
        cost_limit=0,
        output_path=None,
        system_template=config["agent"]["system_template"],
        instance_template=config["agent"]["instance_template"],
    )
    return agent.run(task=task).get("exit_status")


def candidate(
    script, config, *, task=TASK, steps=DEFAULT_STEPS, audit=None, window=140000
):
    from jinja2 import StrictUndefined, Template
    from minisweagent.models.utils.actions_toolcall import BASH_TOOL

    from birds.harness.native_terminal import run
    from birds.harness.shell_format import ShellFormat

    def render(key):
        template = Template(config["agent"][key], undefined=StrictUndefined)
        return template.render(task=task, **PLATFORM)

    return run(
        render("instance_template"),
        query=script.query,
        execute=script.execute,
        shell=ShellFormat(render("system_template"), BASH_TOOL, SUBMIT),
        continuation=script.field,
        max_steps=steps,
        window_chars=window,
        audit=audit,
    )["stop"]


def check(config, field):
    left, right = Script(field), Script(field)
    if reference(left, config) != "Submitted":
        raise AssertionError("upstream controller did not submit")
    if candidate(right, config) != "answer":
        raise AssertionError("Bird did not submit")
    expected = [cmd for step in STEPS for cmd in step]
    if left.executed != expected or right.executed != expected:
        raise AssertionError("wrong order or number of simulated commands")
    if len(left.requests) != len(STEPS) or len(right.requests) != len(STEPS):
        raise AssertionError("wrong number of model requests")
    for n, (a, b) in enumerate(zip(left.requests, right.requests, strict=True), 1):
        if a != b:
            raise AssertionError(
                f"{field or 'off'} request {n} differs ({len(a)} vs {len(b)} bytes)"
            )
    data = b"".join(left.requests)
    print(
        f"{field or 'off'}: {len(STEPS)} matching requests, {len(expected)} simulated commands, "
        f"{len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}"
    )


def load_config():
    try:
        import minisweagent
        import yaml
    except ImportError as exc:
        raise SystemExit(
            "Install mini-swe-agent==2.4.6 in a disposable environment. "
            f"Missing dependency: {exc.name}."
        ) from exc

    if minisweagent.__version__ != "2.4.6":
        raise SystemExit("Install mini-swe-agent==2.4.6 in a disposable environment.")
    config = Path(minisweagent.__file__).parent / "config" / "mini.yaml"
    return yaml.safe_load(config.read_text(encoding="utf-8"))


def main():
    params = load_config()
    for field in (None, "reasoning", "reasoning_content"):
        check(params, field)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with (
        tempfile.TemporaryDirectory() as root,
        patch.dict(
            os.environ, {"MSWEA_GLOBAL_CONFIG_DIR": root, "MSWEA_SILENT_STARTUP": "1"}
        ),
    ):
        main()
