"""Synthetic model on 127.0.0.1, real terminal and file I/O, no inference."""

import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from openhands.sdk.security.confirmation_policy import NeverConfirm

from worker import local_model, session


def tool(uid, name, **kwargs):
    return {
        "id": uid,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(kwargs)},
    }


def smoke():
    for value in (
        "https://example.org/v1",
        "http://127.0.0.1:42@external/v1",
        "http://localhost:5000/v1",
        "http://[::1]:4/v1?redirect=1",
    ):
        try:
            local_model(
                url=value, model="openai/mock", context_window=32768, effort="high"
            )
        except ValueError:
            continue
        raise AssertionError("Invalid relay was accepted")

    script = [
        [
            tool("fail", "terminal", command="false"),
            tool("early", "finish", message="Not yet"),
        ],
        [tool("write", "terminal", command="printf 'sample-data' > result.txt")],
        [tool("read", "terminal", command="cat result.txt")],
        [
            tool("end", "finish", message="Checked"),
            tool("late", "terminal", command="touch should-not-exist"),
        ],
    ]
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions" or len(requests) >= len(script):
                self.send_error(400)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(body)
            i = len(requests)
            msg = {"role": "assistant", "content": None, "tool_calls": script[i - 1]}
            data = json.dumps(
                {
                    "id": f"chatcmpl-{i}",
                    "object": "chat.completion",
                    "created": 1700000000,
                    "model": body["model"],
                    "choices": [
                        {"index": 0, "message": msg, "finish_reason": "tool_calls"}
                    ],
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 10,
                        "total_tokens": 20,
                    },
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with (
        tempfile.TemporaryDirectory() as tmp,
        HTTPServer(("127.0.0.1", 0), Handler) as server,
    ):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        folder = Path(tmp)
        rows = []
        try:
            llm = local_model(
                url=f"http://127.0.0.1:{server.server_port}/v1",
                model="openai/mock",
                context_window=32768,
                effort="high",
            )
            with session(
                llm=llm, workspace=folder, policy=NeverConfirm(), write=rows.append
            ) as conv:
                conv.send_message(
                    "Run a fixed terminal test in this disposable folder."
                )
                conv.run()
                assert conv.state.execution_status.value == "finished", rows
        finally:
            server.shutdown()
            thread.join()
        assert len(requests) == 4, rows
        assert all(r["messages"][0]["role"] == "system" for r in requests)
        assert any(
            "sample-data" in str(m.get("content")) and m.get("tool_call_id") == "read"
            for m in requests[-1]["messages"]
        )
        assert (folder / "result.txt").read_text() == "sample-data"
        assert not (folder / "should-not-exist").exists()
        assert "sample-data" not in repr(rows)
        assert rows[-1] == {"event": "end", "actions": 5, "unresolved": 0}, rows
        assert any(r.get("status") == "error" for r in rows), rows
        print("PASS 4 scripted model replies, 5 actions, command failed, no replay")


if __name__ == "__main__":
    smoke()
