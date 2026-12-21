"""Write native Harbor ATIF traces outside the working copy. POSIX host only."""

from __future__ import annotations

import json
import os
import re
import stat
import threading
import uuid
from pathlib import Path

_PRIVATE = {"reasoning", "reasoning_content", "thinking", "chain_of_thought"}
_SECRET = re.compile(r"(?:^|[_-])(?:token|secret|password|api[_-]?key|authorization|cookie)$", re.I)
_TOKEN = re.compile(r"(?i)\b(?:bearer\s+[^\s'\"]+|(?:hf_|sk-)[a-z0-9_-]{12,})")
_HIDDEN = "[redacted]"


def _clean(value, keys):
    if isinstance(value, dict):
        return {_clean(k, keys): _HIDDEN if _SECRET.search(k) else _clean(v, keys)
                for k, v in value.items() if k.lower() not in _PRIVATE}
    if isinstance(value, list):
        return [_clean(v, keys) for v in value]
    if isinstance(value, str):
        for key in keys:
            value = value.replace(key, _HIDDEN)
        return _TOKEN.sub(_HIDDEN, value)
    return value


def _identity(parent, info):
    return (parent.st_dev, parent.st_ino, info.st_dev, info.st_ino, info.st_ctime_ns,
            info.st_size, info.st_mode, info.st_nlink)


def _write(path, payload, previous):
    if not path.is_absolute() or ".." in path.parts or path.is_relative_to(Path.cwd()):
        raise ValueError("use an absolute log destination outside the task directory")
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    directory = os.open("/", flags)
    try:
        for part in path.parent.parts[1:]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        info = os.fstat(directory)
        if info.st_uid not in (0, os.geteuid()) or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise PermissionError("use a private log directory")
        # Work only in this trusted directory. Publish complete JSON, never truncate in place.
        temp = ".bird-" + uuid.uuid4().hex
        fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        with os.fdopen(fd, "wb") as stream:
            try:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
                if previous is None:
                    # Exclusive creation, even when the existing target is a dangling symlink.
                    os.link(temp, path.name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
                else:
                    current = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
                    if _identity(info, current) != previous:
                        raise PermissionError("trajectory destination changed")
                    os.replace(temp, path.name, src_dir_fd=directory, dst_dir_fd=directory)
                    temp = None
            finally:
                if temp is not None:
                    os.unlink(temp, dir_fd=directory)
            return _identity(info, os.fstat(stream.fileno()))
    finally:
        os.close(directory)


class Trajectory:
    """Persist each observed action without needing a shutdown hook or a resumed session."""

    def __init__(self, path, task, model, records=()):
        from birds.standalone import VERSION

        if not isinstance(task, str) or not isinstance(model, str):
            raise ValueError("the task and model must be strings")
        names = ("OPENAI_API_KEY", "BIRD_API_KEY", "HF_TOKEN", "HLB_SANDBOX_KEY")
        self._keys = [os.environ[k] for k in names if os.environ.get(k)]
        self._path = Path(path)
        self._trace = {"schema_version": "ATIF-v1.8", "session_id": str(uuid.uuid4()),
                       "agent": {"name": "bird", "version": VERSION, "model_name": _clean(model, self._keys)},
                       "steps": [{"step_id": 1, "source": "user", "message": _clean(task, self._keys)}]}
        self._previous = None
        self._closed = False
        self._size = 0
        self._pending = []
        self._request = 0
        self._lock = threading.Lock()
        for record in records:
            self._add(record)
        self._checkpoint()

    def __len__(self):
        # Public API counts observed tools (and the final answer), not ATIF steps.
        return self._size

    def begin_request(self, number):
        """Count transport attempts separately from observed actions and inference billing."""
        with self._lock:
            if self._closed or type(number) is not int or number != self._request + 1:
                raise ValueError("invalid provider request number")
            self._request = number
            self._pending.clear()
            # Persist at the next normal checkpoint. Never rewrite a trace for a
            # retry with no observations, or store the prompt or provider IDs.
            self._trace["extra"] = {"provider_requests": number}

    def expect_tools(self, names):
        """Only validated, named native calls can join a step. No unobserved action is logged."""
        with self._lock:
            if self._closed or not self._request:
                raise ValueError("missing provider request")
            self._pending = list(names)

    def _add(self, record):
        if self._closed:
            raise ValueError("trajectory already ended")
        steps = self._trace["steps"]
        step = {"step_id": len(steps) + 1, "source": "agent", "message": ""}
        if "answer" in record:
            if not isinstance(record["answer"], str):
                raise ValueError("expected one terminal answer")
            step["message"] = _clean(record["answer"], self._keys)
            self._closed = True
        else:
            tool, args, result = record["tool"], record["arguments"], record["result"]
            if not isinstance(tool, str) or not tool or not isinstance(args, dict) or not isinstance(result, str):
                raise ValueError("invalid tool record")
            # Some reads finish out of order. Allocate local IDs at observation
            # time. A mismatched or automatic action always starts a separate step.
            call = f"call_{self._size + 2}"
            action = {"tool_call_id": call, "function_name": _clean(tool, self._keys),
                      "arguments": _clean(args, self._keys)}
            observation = {"source_call_id": call, "content": _clean(result, self._keys)}
            if tool in self._pending:
                self._pending.remove(tool)
                if steps[-1].get("extra", {}).get("provider_request") == self._request:
                    step = steps[-1]
                else:
                    step["extra"] = {"provider_request": self._request}
            else:
                self._pending.clear()
            step.setdefault("tool_calls", []).append(action)
            step.setdefault("observation", {"results": []})["results"].append(observation)
        if step is not steps[-1]:
            steps.append(step)
        self._size += 1

    def _checkpoint(self):
        try:
            data = json.dumps(self._trace, allow_nan=False, ensure_ascii=False).encode()
            self._previous = _write(self._path, data, self._previous)
        except Exception:
            self._closed = True
            raise

    def append(self, record):
        # Project reads may finish concurrently. Keep their step IDs and snapshots in lockstep.
        with self._lock:
            self._add(record)
            self._checkpoint()


def write_trajectory(path, task, model, records):
    """Validate a complete trace before exclusively creating the destination."""
    Trajectory(path, task, model, records)


class DecisionLog:
    """Opt-in host diagnostic, independent of ATIF and never sent to the model.

    Retain only fixed categories and local request ordinals. Provider requests
    are not bills. A refusal is not an execution. Exit zero is not a verdict.
    """

    LIMIT = 4096
    TOOLS = ("project_read", "project_write", "project_edit", "project_run", "project_commit",
             "project_output", "todo_write")
    ISSUES = ("overflow", "empty", "text_tool", "read_cli", "arguments", "edit", "commit", "schema",
              "mixed_actions")
    DETAILS = ("command_failure", "tool_failure", "read_batch_failure", "idle", "replays", "same_check",
               "flip", "restricted_read", "invalid_read", "invalid_batch", "partial_text")
    STOPS = ("answer", "budget", "empty_output", "no_progress", "stopped", "stuck", "timeout")

    def __init__(self):
        self.events = []
        self.dropped = 0
        self.request = 0
        self._pending_graph = None

    def _record(self, kind, **fields):
        if len(self.events) < self.LIMIT:
            self.events.append({"request": self.request, "event": kind, **fields})
        else:
            self.dropped += 1

    def begin(self, request, recover_reads, repair):
        self.request = request
        mode = "single_read" if recover_reads else "single_repair" if repair else "normal"
        self._record("request", mode=mode)

    def encode(self, *, interrupted=False):
        """One group per request. Never pass tool arguments, output or task text."""
        if self.dropped or not 1 <= self.request <= 512:
            return ()
        codes = [""] * self.request
        for row in self.events:
            kind = row["event"]
            if kind in ("refused", "rejected"):
                code = "f"
            elif kind == "action":
                code = {"project_read": "r", "project_output": "r", "project_write": "w",
                        "project_edit": "w", "project_run": "x"}.get(row["tool"], "o")
                if row["outcome"] in ("denied", "tool_error"):
                    code = "f"
                elif code == "x":
                    code = {"exit_zero": "x", "nonzero": "e"}.get(row["outcome"], "u")
            else:
                continue
            if not 1 <= row["request"] <= self.request:
                return ()
            codes[row["request"] - 1] += code
        if interrupted and not codes[-1]:
            codes.pop()  # classify the state immediately before the truncated response
        return tuple(code or "-" for code in codes)

    def plan_graph(self, reason, hint, predictions):
        fields = {"reason": reason, "offered": bool(hint)}
        if predictions:
            fields.update(zip(("table", "network", "hybrid"), predictions, strict=True))
        self._pending_graph = hint, fields

    def observe_prompt(self, messages):
        """Verify the pending suggestion in the outgoing request after compaction."""
        if self._pending_graph is None:
            return
        hint, fields = self._pending_graph
        self._pending_graph = None
        last = messages[-1] if messages else {}
        sent = bool(hint and last.get("role") == "user" and hint in (last.get("content") or ""))
        self._record("graph", delivered=sent, **fields)

    def rejected(self, kind):
        self._record("rejected", reason=kind if kind in self.ISSUES else "other")

    def refused(self, reason):
        from birds.canvas.work import RUN_REFUSALS

        self._record("refused", reason=reason if reason in RUN_REFUSALS else "other")

    @staticmethod
    def _outcome(step, receipt, previous):
        if step.decision not in ("allow", "confirmed"):
            return "denied"
        if step.error:
            return "tool_error"
        if step.tool != "project_run":
            return "returned"
        if receipt is previous or not isinstance(receipt, dict):
            return "no_receipt"
        if receipt.get("timed_out"):
            return "timeout"
        if type(receipt.get("exit")) is int and receipt["exit"] != 0:
            return "nonzero"
        if receipt.get("suite_issue") == "coverage":
            return "coverage"
        if (receipt.get("complete") is not True or receipt.get("unverified") or receipt.get("suite_issue")
                or receipt.get("omitted") or receipt.get("checked_tail") or receipt.get("capture_incomplete")
                or receipt.get("changed_during_run") or type(receipt.get("exit")) is not int):
            return "uncertain"
        return "exit_zero"

    def action(self, step, before, state, previous):
        after = state.get("head")
        shift = ("changed" if before != after else "same") if before and after else "unknown"
        self._record("action", tool=step.tool if step.tool in self.TOOLS else "other",
                     outcome=self._outcome(step, state.get("last_run"), previous), revision=shift)

    def recovery(self, revised=False):
        self._record("recovery", reason="revised_check" if revised else "after_edit")

    def report(self, stop, detail):
        # Preserve the terminal summary even when the event buffer filled.
        return {"events": self.events, "dropped": self.dropped, "requests": self.request,
                "stop": stop if stop in self.STOPS else "other", "detail": detail if detail in self.DETAILS else None}
