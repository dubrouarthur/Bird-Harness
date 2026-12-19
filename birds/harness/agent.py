"""Project client, context handling and execution records."""

from __future__ import annotations

import inspect
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

import httpx

from birds.harness import guard, repair
from birds.harness import reflexion as reflex
from birds.harness.config import Config, Context
from birds.harness.llm import EndpointError


class AnswerStream(Protocol):
    think_s: float | None


_TOOL_OPEN = "<tool_call>"
_CALL_OPENS = (_TOOL_OPEN, "<function=")


def _call_at(text: str) -> int:
    found = [i for i in (text.find(o) for o in _CALL_OPENS) if i >= 0]
    return min(found) if found else -1


@dataclass
class Step:
    generation: int
    tool: str
    arguments: dict
    result: str = ""
    seconds: float = 0.0
    error: str | None = None
    flags: list[str] = field(default_factory=list)
    decision: str = "allow"
    chars: int = 0
    repairs: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)
    flagged_excerpt: str = ""


@dataclass
class Hooks:
    on_token: Callable[[str], None] | None = None
    on_reset: Callable[..., None] | None = None
    on_step_start: Callable[[int, str, dict], None] | None = None
    on_step_pending: Callable[[str, int], None] | None = None
    on_step_end: Callable[[int, Step], None] | None = None
    on_step_output: Callable[[int, str, dict], None] | None = None
    on_status: Callable[[str, dict], None] | None = None
    cancel: Any = None
    on_plan: Callable[[dict], None] | None = None
    on_thought: Callable[[dict], None] | None = None


THOUGHT_CHARS = 6000
MAX_THOUGHTS = 40


@dataclass
class Run:
    answer: str = ""
    stop_reason: str = ""
    partial: bool = False
    retried: int = 0
    shrunk: int = 0
    think_trimmed: int = 0
    lang: str = "en"
    steps: list[Step] = field(default_factory=list)
    thoughts: list[dict] = field(default_factory=list)
    usage: list[dict] = field(default_factory=list)
    report: dict = field(default_factory=dict)
    flagged: bool = False
    reasoning: str = ""
    messages: list[dict] = field(default_factory=list)
    pending: dict | None = None
    state: dict | None = None

    def to_dict(self) -> dict:
        return asdict(self)


SHRUNK_RESULT = 1500
SHRUNK_TURN = 400
_SHRUNK_MARK = "\n[truncated: context full]"
MAX_CONTEXT_RETRIES = 3
THINK_KEEP = 2
THINK_TAIL = 600
_THINK_MARK = "[…] "
RESERVE_AT = 0.35


def trim_reasoning(
    messages: list[dict], turn_at: int = 0, *, keep: int = THINK_KEEP, whole: bool = False
) -> bool:
    steps = [m for m in messages[turn_at + 1 :] if m.get("role") == "assistant"]
    older = steps[: max(0, len(steps) - keep)]
    longer = [
        m
        for m in older
        if isinstance(m.get("reasoning_content"), str)
        and len(m["reasoning_content"]) > THINK_TAIL + len(_THINK_MARK)
        and (not m["reasoning_content"].startswith(_THINK_MARK))
    ]
    if not longer:
        longer = [m for m in older if isinstance(m.get("reasoning_content"), str) and m["reasoning_content"]]
        for m in longer if whole else longer[:1]:
            m["reasoning_content"] = ""
        return bool(longer)
    for m in longer if whole else longer[:1]:
        m["reasoning_content"] = _THINK_MARK + m["reasoning_content"][-THINK_TAIL:].lstrip()
    return True


def context_gap(error: EndpointError, prompt: str, output: int) -> int:
    used, window = (error.input_tokens, error.context)
    if not all(type(n) is int and 0 < n <= 10**9 for n in (used, window)) or not prompt:
        return 0
    gap = used + min(output, int(RESERVE_AT * window)) + 32 - window
    if gap <= 0:
        return 0
    return int((gap + min(256, 32 + gap // 20)) * min(6.0, max(1.0, len(prompt) / used)))


def _result_groups(messages, turn_at):
    for i in range(turn_at + 1, len(messages)):
        step = messages[i]
        calls = step.get("tool_calls")
        if step.get("role") != "assistant" or not calls:
            continue
        results = messages[i + 1 : i + 1 + len(calls)]
        if len(results) == len(calls) and all(m.get("role") == "tool" for m in results):
            yield (i, calls, results)


def _excerpt(text, limit):
    if "\nbase_revision=v" in text[:512]:
        return guard.truncate_both(text, max(limit, 800), head_share=0.65)
    return guard.truncate_both(text, limit)


def _shrink_gap(messages: list[dict], turn_at: int, gap: int, thinking: bool, floor: int = SHRUNK_TURN) -> bool:
    from birds.harness.history import reply_excerpt

    steps = [(i, m) for i, m in enumerate(messages) if i > turn_at and m.get("role") == "assistant"]
    left = gap
    if thinking:
        last_user = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=turn_at)
        for i, step in steps[:-THINK_KEEP]:
            text = step.get("reasoning_content")
            if i > last_user and isinstance(text, str) and text:
                step["reasoning_content"] = ""
                left -= len(text)
                if left <= 0:
                    return True
    for _, _, results in list(_result_groups(messages, turn_at))[:-1]:
        for result in results:
            text = result.get("content")
            if isinstance(text, str) and len(text) > floor:
                result["content"] = _excerpt(text, max(floor, len(text) - left))
                left -= len(text) - len(result["content"])
                if left <= 0:
                    return True
    replies = []
    ask = -1
    for i, message in enumerate(messages[:turn_at]):
        if message.get("role") == "user":
            ask = i
        elif (
            message.get("role") == "assistant"
            and (not message.get("tool_calls"))
            and isinstance(message.get("content"), str)
            and message["content"].strip()
        ):
            replies.append((ask, i, message))
    for turn, i, reply in replies:
        if turn == replies[-1][0]:
            break
        text = reply["content"]
        shorter = reply_excerpt(text, left, SHRUNK_TURN)
        if len(shorter) < len(text):
            messages[i] = {**reply, "content": shorter}
            left -= len(text) - len(shorter)
            if left <= 0:
                return True
    return left < gap


def shrink_messages(
    messages: list[dict], turn_at: int = 0, *, gap_chars: int = 0, thinking: bool = True
) -> bool:
    from birds.harness.history import before_transcript, cap, reply_excerpt

    if gap_chars > 0:
        return _shrink_gap(messages, turn_at, gap_chars, thinking)
    if trim_reasoning(messages, turn_at, whole=True):
        return True
    groups = [results for _, _, results in _result_groups(messages, turn_at)]
    if not groups:
        groups = [[m] for m in messages[turn_at + 1 :] if m.get("role") == "tool"]
    for batches, limit in ((groups[:-1], SHRUNK_RESULT), (groups[-1:], 2 * SHRUNK_RESULT)):
        changed = False
        for batch in batches:
            for result in batch:
                text = result.get("content")
                if isinstance(text, str) and len(text) > limit:
                    result["content"] = _excerpt(text, limit)
                    changed = True
        if changed:
            return True
    changed = False
    for i, m in enumerate(messages[:turn_at]):
        text = m.get("content")
        if not isinstance(text, str) or len(text) <= SHRUNK_TURN + len(_SHRUNK_MARK):
            continue
        if m.get("role") == "assistant" and (not m.get("tool_calls")):
            shorter = reply_excerpt(text, len(text), SHRUNK_TURN)
        elif m.get("role") == "user":
            shorter = (
                text[:SHRUNK_TURN] + _SHRUNK_MARK if before_transcript(text) != text else cap(text, SHRUNK_TURN)
            )
        else:
            continue
        if len(shorter) < len(text):
            messages[i] = {**m, "content": shorter}
            changed = True
    return changed


class Agent:
    def __init__(
        self,
        llm,
        tok,
        config: Config,
        *,
        confirm: Callable[[str, dict], bool | str] | None = None,
        search=None,
        http: httpx.Client | None = None,
        hooks: Hooks | None = None,
        extras: list | None = None,
    ):
        self.llm, self.tok, self.cfg, self.confirm = (llm, tok, config, confirm)
        self.extras = {t.name: t for t in extras or []}
        self.hooks = hooks or Hooks()
        self.http = http or httpx.Client(trust_env=False, follow_redirects=False)
        if http is None:
            import weakref

            weakref.finalize(self, self.http.close)
        self.search = search
        self.audit = guard.Audit(config.workspace / config.audit_file if config.audit_file else None)
        self.tools = []
        self.tools += [t.schema for t in self.extras.values()]
        params = inspect.signature(llm.generate).parameters
        self._llm_kwargs = any(p.kind is p.VAR_KEYWORD for p in params.values()) or "on_token" in params

    def _repair_calls(self, calls: list[dict], offered: set[str], ctx: Context, salvage: str = ""):
        out, notes = ([], [])
        for c in calls:
            n = [salvage] if salvage else []
            name, fixed = repair.resolve_tool(c.get("name"), offered)
            if fixed:
                n.append(fixed)
            try:
                args, more = repair.repair_args(
                    name, c.get("arguments"), request=ctx.request, workspace=ctx.workspace
                )
            except Exception:
                args, more = (c.get("arguments"), [])
            out.append({"name": name, "arguments": args})
            notes.append(n + more)
        return (out, notes)

    def _reset(self, why: str, detail: dict | None = None) -> None:
        fn = self.hooks.on_reset
        if fn is None:
            return
        try:
            ps = [
                p
                for p in inspect.signature(fn).parameters.values()
                if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.VAR_POSITIONAL)
            ]
            takes = len(ps) if not any(p.kind == p.VAR_POSITIONAL for p in ps) else 2
        except (TypeError, ValueError):
            takes = 0
        fn(why, detail) if takes >= 2 and detail else fn(why) if takes else fn()

    def _thought(
        self, run: Run, reasoning: str, stream: AnswerStream | None, t_gen: float, tokens: int = 0
    ) -> None:
        text = reasoning
        if (cut := _call_at(text)) >= 0:
            text = text[:cut]
        text = guard.redact(reflex.trace_text(text).strip())
        if not text:
            return
        if len(text) > THOUGHT_CHARS:
            text = text[: THOUGHT_CHARS - 1].rstrip() + "…"
        seconds = (
            stream.think_s if stream is not None and stream.think_s is not None else time.monotonic() - t_gen
        )
        item = {
            "at": len(run.steps),
            "text": text,
            "seconds": round(max(0.0, seconds), 1),
            "tokens": max(0, int(tokens)),
        }
        run.thoughts = (run.thoughts + [item])[-MAX_THOUGHTS:]
        if self.hooks.on_thought:
            self.hooks.on_thought(dict(item))
