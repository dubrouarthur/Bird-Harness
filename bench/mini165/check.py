"""Run both CLIs against identical, synthetic loopback replies in a disposable Linux worker."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
NATIVE = "minisweagent.agents.interactive.InteractiveAgent"
PORT = "bird_mini165.BirdAgent"
END = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
TASK = "Perform local checks on fixed strings. Do not fetch any external resources."


def batch(*cmds, content="ok", finish="tool_calls", **extra):
    calls = [dict(id=f"c{idx}", type="function",
                  function=dict(name="bash", arguments=json.dumps(dict(command=cmd))))
             for idx, cmd in enumerate(cmds)]
    msg = dict(role="assistant", content=content, **extra)
    if calls:
        msg["tool_calls"] = calls
    return dict(index=0, finish_reason=finish, message=msg)


def cases():
    done = batch(END)
    yield "normal", [
        batch("printf a", "printf b", content=None),
        batch("exit 3", "printf c", content="", reasoning_content="synthetic"),
        batch("printf '%s' '<html>&'"), done,
    ], [], "Submitted"
    yield "repeated", [batch("printf same")] * 8 + [done], [], "Submitted"
    yield "cut_and_reset", [
        batch(finish="length"), batch(finish="stop"), batch("true"), batch(),
        batch(finish="length"), done,
    ], [], "Submitted"
    bad = batch("printf notrun")
    bad["message"]["tool_calls"][0]["function"]["arguments"] = "{"
    yield "format_stop", [bad, bad, bad], [], "RepeatedFormatError"
    yield "step_stop", [batch("true")], ["agent.step_limit=1"], "LimitsExceeded"
    yield "timeout_group", [
        batch("printf start; sleep 4", "printf after"), batch("printf more"), done,
    ], ["environment.timeout=1"], "Submitted"
    yield "submit_in_group", [
        batch("printf first", END + "; echo delivered", "printf must_not_run"),
    ], [], "Submitted"
    yield "long_output", [
        batch("printf '%09999d' 1", "printf '%010000d' 2", "printf '%013000d' 3; exit 1"), done,
    ], [], "Submitted"
    # Cross the old 16-call batch and 920k-character history boundaries.
    yield "long_history", [
        batch(*(f"printf '%09995d' {i}" for i in range(17))) for _ in range(6)
    ] + [done], [], "Submitted"


def launch(root, agent, replies, overrides):
    calls = []
    errors = []

    class Local(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions" or len(calls) >= len(replies):
                errors.append("unexpected request")
                self.send_error(400)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = dict(id=f"fixture-{len(calls)}", object="chat.completion", created=1,
                         model=MODEL, choices=[replies[len(calls)]],
                         usage=dict(prompt_tokens=20, completion_tokens=8, total_tokens=28))
            calls.append(body)
            raw = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    root.mkdir()
    trace = root / "trajectory.json"
    override = root / "custom.yaml"
    override.write_text("model:\n  model_kwargs:\n    reasoning_effort: high\n")
    model = "openai/" + MODEL
    registry = root / "registry.json"
    registry.write_text(json.dumps({model: dict(litellm_provider="openai", mode="chat",
                         supports_reasoning=True, supports_function_calling=True)}))
    cmd = [shutil.which("mini"), "--yolo", "--model=" + model, "--task=" + TASK,
           "--output=" + str(trace), "--cost-limit", "0", "-c", "mini",
           "-c", "model.model_kwargs.timeout=3600", "-c", str(override),
           "-c", f"model.litellm_model_registry={registry}", "--exit-immediately"]
    if agent == PORT:
        cmd.extend(["--agent-class", PORT])
    for setting in overrides:
        cmd.extend(["-c", setting])
    with HTTPServer(("127.0.0.1", 0), Local) as server:
        url = f"http://127.0.0.1:{server.server_port}/v1"
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .025}, daemon=True)
        thread.start()
        try:
            env = dict(PATH=os.environ["PATH"], HOME=str(root), PYTHONPATH=str(HERE),
                       PYTHONDONTWRITEBYTECODE="1", LITELLM_LOCAL_MODEL_COST_MAP="True",
                       MSWEA_CONFIGURED="true", MSWEA_COST_TRACKING="ignore_errors",
                       MSWEA_GLOBAL_CONFIG_DIR=str(root / "config"),
                       OPENAI_API_KEY="fixture", OPENAI_BASE_URL=url, OPENAI_API_BASE=url)
            p = subprocess.run(cmd, env=env, cwd=root, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=100)
        finally:
            server.shutdown()
            thread.join()
    assert p.returncode == 0, (agent, p.stderr.decode(errors="replace")[-450:])
    assert not errors and len(calls) == len(replies)
    record = json.loads(trace.read_text())
    info = record["info"]
    assert info["config"]["agent_type"] == agent
    assert info["model_stats"]["api_calls"] == len(calls)
    assert all(r["model"] == MODEL and r["reasoning_effort"] == "high" for r in calls)
    assert all(not set(r).intersection({"max_tokens", "max_completion_tokens"}) for r in calls)
    # Include the final observations even when no later model call sees them.
    events = [{k: v for k, v in msg.items() if k != "extra"} for msg in record["messages"]]
    return calls, events, info["exit_status"], info["submission"], info["model_stats"]


def main():
    assert version("mini-swe-agent") == "2.4.6" and version("litellm") == "1.103.5"
    count = turns = 0
    for name, replies, settings, expected in cases():
        with tempfile.TemporaryDirectory() as work:
            a = launch(Path(work) / "native", NATIVE, replies, settings)
            b = launch(Path(work) / "port", PORT, replies, settings)
            assert a[2] == b[2] == expected, (name, a[2], b[2])
            for i, (left, right) in enumerate(zip(a[0], b[0], strict=True)):
                assert left == right, (name, "request", i + 1)
            assert a[1:] == b[1:], (name, "events, termination or accounting")
            if name == "timeout_group":
                assert '"output": "after"' in a[0][1]["messages"][-1]["content"]
                assert "timed out" in a[0][1]["messages"][-2]["content"]
            if name == "submit_in_group":
                assert a[3] == "delivered\n"
            if name == "long_history":
                assert len(json.dumps(a[0][-1]["messages"])) > 920000
            count += 1
            turns += len(replies)
            print("matched", name, len(replies), expected, flush=True)
    print("verified", count, "cases", turns, "requests")


if __name__ == "__main__":
    main()
