from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from birds.harness import guard
from birds.harness.coerce import ArgError, coerce_args

DENIED = {
    "fr": "Action non effectuée : l'utilisateur ne l'a pas autorisée. Dis-lui ce que tu voulais faire et pourquoi, sans réessayer.",
    "en": "Action not performed: the user did not allow it. Tell the user what you wanted to do and why, without trying again.",
}
DENIED_CAP = {
    "fr": "Action non effectuée : la limite d'actions de cette demande est atteinte.",
    "en": "Action not performed: the action limit of this request is reached.",
}


@dataclass
class ExtraTool:
    name: str
    schema: dict
    run: Callable[[dict], str]
    read_only: bool = False
    label: str = ""
    origin: str = ""
    info: dict = field(default_factory=dict)
    risk: str = ""
    after: Callable[[], dict] | None = None
    sandboxed: bool = False
    asks: Callable[[dict], bool] | None = None
    own: Callable[[dict], bool] | None = None

    @property
    def kind(self) -> str:
        return self.risk or ("read" if self.read_only else "write")

    @property
    def parameters(self) -> dict:
        return (self.schema.get("function") or {}).get("parameters") or {"type": "object", "properties": {}}


VIEW_ROWS, VIEW_COLS, VIEW_CELL, VIEW_TEXT = (6, 4, 160, 700)
_BULLET = re.compile("^\\s*(?:[-*•]|\\d{1,3}[.)])\\s+(.*\\S)\\s*$")


def _cell(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "✓" if v else "✗"
    text = (
        v if isinstance(v, str) else str(v) if isinstance(v, int | float) else json.dumps(v, ensure_ascii=False)
    )
    text = " ".join(text.split())
    return text if len(text) <= VIEW_CELL else text[: VIEW_CELL - 1].rstrip() + "…"


def _scalar(v) -> bool:
    return v is None or isinstance(v, str | int | float | bool)


def _rows_view(items: list, title: str = "") -> dict | None:
    if not items:
        return None
    more = max(0, len(items) - VIEW_ROWS)
    shown = items[:VIEW_ROWS]
    head = {"title": _cell(title)[:60]} if title else {}
    if all(isinstance(x, dict) and x for x in shown):
        cols = [k for k in shown[0] if isinstance(k, str) and all(_scalar(x.get(k)) for x in shown)][
            :VIEW_COLS
        ]
        if cols:
            return {
                "kind": "table",
                **head,
                "columns": [_cell(c)[:40] for c in cols],
                "rows": [[_cell(x.get(c)) for c in cols] for x in shown],
                "more": more,
            }
    return {"kind": "list", **head, "items": [_cell(x) for x in shown], "more": more}


def result_view(text: str) -> dict:
    text = str(text or "").strip()
    if text[:1] in ("{", "[") and len(text) <= 200000:
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, list):
            got = _rows_view(data)
            if got:
                return got
        if isinstance(data, dict) and data:
            lists = [
                (k, v)
                for k, v in data.items()
                if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)
            ]
            if len(lists) == 1 and all((_scalar(v) for k, v in data.items() if k != lists[0][0])):
                got = _rows_view(lists[0][1], str(lists[0][0]))
                if got:
                    return got
            rows = [[_cell(k)[:60], _cell(v)] for k, v in list(data.items())[: VIEW_ROWS * 2]]
            return {"kind": "kv", "rows": rows, "more": max(0, len(data) - len(rows))}
    lines = [ln for ln in text.splitlines() if ln.strip()]
    bullets = [m.group(1) for m in map(_BULLET.match, lines) if m]
    if lines and len(bullets) == len(lines):
        return {
            "kind": "list",
            "items": [_cell(b) for b in bullets[:VIEW_ROWS]],
            "more": max(0, len(bullets) - VIEW_ROWS),
        }
    cut = text if len(text) <= VIEW_TEXT else text[:VIEW_TEXT].rstrip() + "…"
    return {"kind": "text", "text": cut, "more": int(len(text) > VIEW_TEXT)}


def wrap(tool: ExtraTool, text: str, lang: str) -> str:
    return guard.wrap_untrusted(text, lang)


def needs_confirm(tool: ExtraTool, tainted: bool, args: dict | None = None, ask_runs: bool = False) -> bool:
    if tainted:
        return True
    if tool.sandboxed:
        return ask_runs or bool(tool.asks is not None and tool.asks(args or {}))
    return not tool.read_only


def validate(tool: ExtraTool, raw) -> tuple[dict, str | None]:
    if not isinstance(raw, dict):
        return ({}, f"arguments must be an object for {tool.name}")
    schema = tool.parameters
    try:
        args, _ = coerce_args(tool.name, dict(raw), schema)
    except ArgError as e:
        return (dict(raw), f"invalid arguments for {tool.name} ({e.path}): {e}")
    try:
        errors = sorted(
            Draft202012Validator(schema).iter_errors(args), key=lambda e: len(list(e.absolute_path))
        )
    except SchemaError:
        return (args, None)
    if errors:
        e = errors[0]
        where = "/".join(str(p) for p in e.absolute_path) or "arguments"
        return (
            args,
            f"invalid arguments for {tool.name} ({where}): {e.message[:160]}. Call {tool.name} again.",
        )
    return (args, None)


def call(agent, tool: ExtraTool, raw_args, gen: int, run, ctx, forced: str | None, pre_notes=None):
    from birds.harness.agent import Step

    t0 = time.monotonic()
    lang = "en" if run.lang == "en" else "fr"
    step = Step(generation=gen, tool=tool.name, arguments=raw_args if isinstance(raw_args, dict) else {})
    step.repairs.extend(pre_notes or [])
    step.info = {"studio": dict(tool.info, label=tool.label, read_only=tool.read_only)}
    args, err = validate(tool, raw_args)
    hooks = agent.hooks
    if hooks.on_step_start and forced is None:
        hooks.on_step_start(len(run.steps), tool.name, step.arguments if err else args)
    if err:
        step.decision, step.error, result = (
            "rejected",
            err,
            f"Error: {err} Correct the call or answer without it.",
        )
    else:
        step.arguments = args
        work = getattr(agent.cfg, "work", None)
        if work is not None:
            ask = work.confirm(tool, args)
            capped = work.capped(tool)
        else:
            done = sum(
                1 for s in run.steps if s.tool in agent.extras and s.decision in ("allow", "confirmed")
            )
            ask = needs_confirm(tool, run.flagged, args, bool(getattr(agent.cfg, "runner_ask", False)))
            capped = done >= agent.cfg.max_side_effects * 2
        if capped:
            step.decision = "denied_cap"
        elif forced is not None and ask:
            step.decision = forced
        elif ask:
            answer = agent.confirm(tool.name, args) if agent.confirm is not None else False
            if answer is guard.PAUSE:
                step.decision = "pause"
                return (step, "")
            step.decision = "confirmed" if answer is True else "denied_unconfirmed"
        else:
            step.decision = "allow"
        if step.decision == "denied_cap":
            step.error, result = (step.decision, capped if isinstance(capped, str) else DENIED_CAP[lang])
        elif step.decision == "denied_unconfirmed":
            step.error, result = (step.decision, DENIED[lang])
        else:
            try:
                if work is not None:
                    work.charge(tool)
                raw = guard.redact(str(tool.run(args)))
                result = guard.defang(raw)
                ctx.used.append(tool.name)
                if not (tool.own is not None and tool.own(args)):
                    ctx.fetched.append(["web", result[:40000]])
                if guard.scan_injection(result):
                    step.flags.append("possible_injection")
                    step.flagged_excerpt = guard.injection_excerpt(result)
                    if work is not None and tool.origin == "project":
                        work.tainted = True
                    else:
                        run.flagged = True
                step.info["studio"]["view"] = result_view(result)
                if tool.after is not None:
                    extra = tool.after() or {}
                    if isinstance(extra.get("view"), dict):
                        step.info["studio"]["view"] = extra.pop("view")
                    step.info.update(extra)
                result = wrap(tool, result, run.lang)
            except guard.Blocked as e:
                step.decision, step.error = ("blocked", str(e))
                result = f"Error: blocked by the security policy ({e})."
            except guard.ToolError as e:
                text = guard.defang(guard.redact(str(e)))
                step.error = text
                step.info["studio"]["failed"] = {
                    "code": str(getattr(e, "code", "") or "tool_error")[:40],
                    "detail": guard.defang(guard.redact(str(getattr(e, "detail", "") or "")))[:300],
                }
                if guard.scan_injection(text):
                    step.flags.append("possible_injection")
                    step.flagged_excerpt = guard.injection_excerpt(text)
                    run.flagged = True
                result = wrap(tool, f"Error: {text}", run.lang)
            except Exception as e:
                step.error = f"{type(e).__name__}: {guard.redact(str(e))[:200]}"
                result = f"Error: the tool failed ({type(e).__name__})."
    step.seconds = round(time.monotonic() - t0, 3)
    agent.audit.log(
        "tool_call",
        tool=tool.name,
        origin=tool.origin,
        arguments=guard.short_args(step.arguments),
        seconds=step.seconds,
        chars=len(result),
        flags=step.flags,
        decision=step.decision,
        error=step.error,
    )
    return (step, result)
