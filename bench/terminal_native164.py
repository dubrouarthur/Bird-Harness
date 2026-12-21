"""Replay a synthetic task through mini 2.4.6's CLI and Bird's public solve().

Run only in a disposable Linux environment with litellm==1.103.5 and
mini-swe-agent==2.4.6 installed. No real endpoint, credential or benchmark.
The fixture emits fixed commands only and uses a private loopback endpoint.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from birds.harness.terminal_chat import ChatRoute, solve_matched

MODEL = "Qwen/Qwen4-35B-A3B-FP8"
TASK = "Check two local strings, exercise an error and finish. No file edits."
STEPS = [
    ["printf apple", "printf orange"],
    [],
    ["printf 'second line\\n'"],
    ["printf 'failed\\n'; exit 2"],
    [],
    [],
    ["echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"],
]
OUTPUTS = [("apple", 0), ("orange", 0), ("second line\n", 0),
           ("failed\n", 2), ("COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT\n", 0)]


def choice(i):
    calls = [
        dict(id=f"c{i}_{j}", type="function", function=dict(
            name="bash", arguments=json.dumps(dict(command=cmd))))
        for j, cmd in enumerate(STEPS[i])
    ]
    if not calls:
        end = {1: "stop", 4: "length", 5: "tool_calls"}[i]
        return dict(index=0, finish_reason=end, message=dict(role="assistant", content="fixture"))
    msg = dict(role="assistant", tool_calls=calls)
    if i == 0:
        msg["content"] = None
    if i == 2:
        msg.update(content="", reasoning_content="synthetic")
    if i == 3:
        msg["content"] = "Checking."
    return dict(index=0, finish_reason="tool_calls", message=msg)


def reference(folder):
    requests = []

    class Local(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions" or len(requests) >= len(STEPS):
                return self.send_error(400)
            row = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = dict(id="chatcmpl-demo", object="chat.completion", created=1,
                         model=MODEL, choices=[choice(len(requests))],
                         usage=dict(prompt_tokens=20, completion_tokens=8, total_tokens=28))
            requests.append(row)
            body = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    config = folder / "override.yaml"
    config.write_text("model:\n  model_kwargs:\n    reasoning_effort: high\n")
    model = "openai/" + MODEL
    registry = folder / "registry.json"
    registry.write_text(json.dumps({model: dict(litellm_provider="openai", mode="chat",
                         supports_reasoning=True, supports_function_calling=True)}))
    with HTTPServer(("127.0.0.1", 0), Local) as server:
        url = f"http://127.0.0.1:{server.server_port}/v1"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(
                [shutil.which("mini"), "--yolo", "--model=" + model, "--task=" + TASK,
                 "--output=" + str(folder / "trace.json"), "--cost-limit", "0",
                 "-c", "mini", "-c", "model.model_kwargs.timeout=30", "-c", str(config),
                 "-c", f"model.litellm_model_registry={registry}", "--exit-immediately"],
                check=True, timeout=60, cwd=folder, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env=dict(HOME=str(folder), PATH=os.environ["PATH"], MSWEA_CONFIGURED="true",
                         MSWEA_GLOBAL_CONFIG_DIR=str(folder / "config"),
                         MSWEA_COST_TRACKING="ignore_errors", OPENAI_API_KEY="fixture",
                         OPENAI_BASE_URL=url, OPENAI_API_BASE=url, LITELLM_LOCAL_MODEL_COST_MAP="True"),
            )
        finally:
            server.shutdown()
            thread.join()
    assert len(requests) == len(STEPS)
    return requests


def candidate(enabled, route):
    requests = []
    executed = []

    def send(body, seconds_left):
        assert 0 < seconds_left <= 60
        i = len(requests)
        requests.append(body)
        return dict(model=MODEL, choices=[choice(i)], usage=dict(prompt_tokens=20, completion_tokens=8))

    def perform(cmd, timeout):
        text, code = OUTPUTS[len(executed)]
        executed.append(cmd)
        return dict(output=text, returncode=code)

    identity = {k: getattr(platform, k)() for k in ("system", "release", "version", "machine")}
    result = solve_matched(TASK, route=route, send=send, execute=perform,
                           sandbox_platform=identity, timeout_guidance=enabled,
                           seconds=60, window_chars=140000, max_steps=len(STEPS))
    assert result["cuts"] == 1 and result["rejected"] == 2
    assert result["missing_tool_batch"] == 1 and result["text_only"] == 3
    assert result["usage_blocks"][0]["output"] == 8 * len(STEPS)
    assert executed == [cmd for step in STEPS for cmd in step]
    assert result["stop"] == "answer" and result["calls"] == len(STEPS)
    return requests


def main():
    assert version("mini-swe-agent") == "2.4.6" and version("litellm") == "1.103.5"
    with tempfile.TemporaryDirectory() as work:
        upstream = reference(Path(work))
    route = ChatRoute(MODEL)
    for enabled in (False, True):
        for i, (left, right) in enumerate(zip(upstream, candidate(enabled, route), strict=True)):
            # Compare at both the CLI and provider boundaries. No metadata is removed.
            assert not {"max_tokens", "max_completion_tokens"}.intersection(left)
            assert not {"max_tokens", "max_completion_tokens"}.intersection(right)
            if left != right or route.project(left, alias=MODEL) != right:
                raise AssertionError(f"request {i+1}: native and Bird request objects differ")
        print(f"mini native CLI: {len(upstream)} full request objects matched, "
              f"no output cap, timeout_guidance={enabled}")


if __name__ == "__main__":
    main()
