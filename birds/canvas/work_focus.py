"""Model-only projection of ageing command output, opt-in and turn-local.

Keep the chronological ledger intact. Never infer success from output, request
a replay, or claim a result is recoverable from a file on the worker.
"""

from __future__ import annotations

import hashlib
import re

MAX_RESULTS = 8
MIN_CHARS = 4096
MAX_CHARS = 65536
KEEP_GENERATIONS = 2
# Preserve the whole output if even a middle line could be diagnostic. The
# receipt, not any pattern in untrusted text, establishes foreground success.
_PROTECT = re.compile(
    r"(?im)\b(?:[\w.]{0,80}error[s]?|failure[s]?|fail(?:ed)?|exception|traceback|warning[s]?|"
    r"timeout|timed out|panic|unexpected|denied|incomplete|bytes omitted|characters cut|truncated|erreur[s]?|échec|project_output)\b"
    r"|^[ \t]*(?:not ok\b|(?:def|class|function|const|export|import)\s|#include\b|diff --git\b|@@ )"
    r"|\[(?:stderr|diagnostic excerpt)\]")
_MARK = "[Earlier output shortened"
_CHECK = re.compile(r"(?:^|[\s;&|/])(?:pytest|unittest|jest|vitest|mocha|test|--test|check\.py)(?:\s|$)")


def _stamp(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def remember(mem, index, gen, args, receipt, text):
    """Mark a candidate, storing only its location, generation and digest."""
    rows = mem.get("focus_runs", [])
    if (len(rows) >= MAX_RESULTS or not MIN_CHARS <= len(text) <= MAX_CHARS
            or args.get("background") or receipt.get("background") or not receipt.get("head")
            or receipt.get("complete") is not True or receipt.get("ok") is not True
            or type(receipt.get("exit")) is not int or receipt["exit"] != 0
            or any(receipt.get(k) for k in ("timed_out", "unverified", "error", "failed_checks", "empty_suite"))
            or (receipt.get("directory") or "") != (args.get("directory") or "")):
        return
    command = str(args.get("command") or "").strip()
    if not command or receipt.get("command") != command or _CHECK.search(command):
        return
    if _MARK in text or _PROTECT.search(text):
        return
    mem["focus_runs"] = [*rows, [index, gen, _stamp(text), False]]


def _excerpt(text):
    # Preserve complete lines. A large unbroken value is not a suitable excerpt.
    start = text.find("\n", 768, 1152)
    end = text.rfind("\n", len(text) - 1536, len(text) - 1024)
    if start < 0 or end < 0 or end - start < 1536:
        return text
    lines = text.count("\n", start + 1, end + 1)
    return (text[:start + 1] + f"{_MARK}: {lines} middle lines omitted. "
            "Only an excerpt is shown. No command was repeated.]\n" + text[end + 1:])


def project(rows, mem, gen, *, cached):
    """Keep the original prompt prefix stable after a fold. A detected cache
    vetoes new folds. A moved or changed row (handoff, microcompact) is stale."""
    view = rows
    for entry in mem.get("focus_runs", ()):
        index, seen, digest, folded = entry
        if not folded and (cached or gen - seen < KEEP_GENERATIONS):
            continue
        if not 0 <= index < len(rows) or rows[index].get("role") != "tool":
            continue
        text = rows[index].get("content")
        if not isinstance(text, str) or _stamp(text) != digest:
            continue
        excerpt = _excerpt(text)
        if excerpt is text:
            continue
        if view is rows:
            view = list(rows)
        view[index] = {**rows[index], "content": excerpt}
        entry[3] = True
    return view


def remember_window(index, args, head, receipt, text, prefix):
    """Describe a single metered source window without retaining project data."""
    from birds.canvas import work_evidence as rules

    if (not head or not isinstance(text, str) or not text.startswith(prefix + "exit 0\n")
            or not text.endswith("\n") or not 320 <= len(text) <= 14000
            or receipt.get("failed_checks") or receipt.get("head") != head
            or args.get("background") or set(args) - {"command", "directory", "timeout"}
            or re.search(r"(?i)\b(?:error|failed|warning|exception|denied|incomplete|failure|traceback|"
                         r"erreur|échec|refused|timeout|project_output)\b|\[(?:stderr|diagnostic excerpt)", text[len(prefix):])):
        return None
    cmd = args.get("command")
    if not isinstance(cmd, str) or len(cmd) > 1024:
        return None
    cmd = cmd.strip(" \t")
    directory = args.get("directory") or ""
    if not isinstance(directory, str):
        return None
    match = rules._TAIL_HEAD.fullmatch(cmd) or rules._HEAD_TAIL.fullmatch(cmd) or rules._PIPE_WINDOW.fullmatch(cmd)
    if match:
        if match.re is rules._PIPE_WINDOW and match["reader"] != "cat":
            return None
        location = rules.literal_source("cat " + match["path"], directory)
        start = int(match["first"])
    else:
        location = rules.literal_source(cmd, directory)
        start = location[1] if location else 0
    if not location or not 1 <= start <= 10000000:
        return None
    body = text[len(prefix):]
    if not rules.source_window({"last_run": receipt, "head": head}, {}, head, args, body):
        return None
    if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", body):
        return None
    return (index, _stamp(str(head)), _stamp(location[0]), start, _stamp(text), len(prefix) + 7)


def project_windows(rows, windows):
    """Remove literal repetitions in the wire view only. Keep the latest full result.

    Work from the oldest pair forward so a new read does not flip earlier
    decisions. Never skip an intervening user message or another tool. Both
    observations must survive compaction verbatim on the same revision.
    """
    view = rows
    skip = -1
    for earlier, later in zip(windows, windows[1:], strict=False):
        i, j = earlier[0], later[0]
        if (i == skip or j != i+2 or not 1 <= i < j < len(rows)
                or earlier[1:3] != later[1:3] or not earlier[3] < later[3]
                or rows[i].get("role") != "tool" or rows[j].get("role") != "tool"):
            continue
        left, right = rows[i].get("content"), rows[j].get("content")
        if (not isinstance(left, str) or not isinstance(right, str)
                or _stamp(left) != earlier[4] or _stamp(right) != later[4]):
            continue
        def single(k):
            item = rows[k-1]
            calls = item.get("tool_calls")
            return (item.get("role") == "assistant" and not item.get("content")
                    and not item.get("images") and not rows[k].get("images")
                    and not item.get("reasoning_content") and isinstance(calls, list) and len(calls) == 1
                    and isinstance(calls[0], dict) and isinstance(calls[0].get("function"), dict)
                    and calls[0]["function"].get("name") == "project_run"
                    and (not rows[k].get("tool_call_id") or rows[k]["tool_call_id"] == calls[0].get("id")))
        if not single(i) or not single(j):
            continue
        body = left[earlier[5]:]
        gap = later[3]-earlier[3]
        count = body.count("\n")
        if count-gap < 4:
            continue
        repeat = body.split("\n", gap)[-1]
        if len(repeat) < 280 or not right[later[5]:].startswith(repeat):
            continue
        if view is rows:
            view = list(rows)
        notice = f"[{count-gap} identical lines also shown at the start of the next result.]"
        view[i] = {**rows[i], "content": left[:-len(repeat)] + notice}
        skip = j
    return view
