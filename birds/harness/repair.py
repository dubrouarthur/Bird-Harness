"""Parsing and shape repair for the offered project tools."""

from __future__ import annotations

import ast
import difflib
import json
import re
from pathlib import Path

from birds.harness.coerce import parse_json_like

_ALIAS = {}


def resolve_tool(name: object, offered: set[str]) -> tuple[str, str | None]:
    raw = str(name or "").strip()
    if raw in offered:
        return (raw, None)
    key = re.sub("[\\s\\-.]+", "_", raw.lower()).strip("_")
    key = re.sub("^(?:functions?|tools?)_", "", key)
    if key in offered:
        return (key, f"tool '{raw}' read as '{key}'")
    real = _ALIAS.get(key)
    if real and real in offered:
        return (real, f"tool '{raw}' read as '{real}'")
    near = _near_tool(raw, offered)
    if near:
        return (near, f"tool '{raw}' read as '{near}'")
    return (raw, None)


_NEVER_GUESSED = {"draft_email", "run_python", "memory_save", "memory_forget", "memory_update"}


def _near_tool(raw: str, offered: set[str]) -> str:

    def sq(text: str) -> str:
        return re.sub("[^a-z0-9]", "", text.lower())

    snake = re.sub("(?<=[a-z0-9])(?=[A-Z])", "_", raw).lower()
    snake = re.sub("^(?:functions?|tools?)[_.]", "", snake)
    if snake in offered:
        return snake
    k = sq(snake)
    by: dict[str, list[str]] = {}
    for t in offered:
        by.setdefault(sq(t), []).append(t)
    for cand in (k, k + "s", k[:-1] if k.endswith("s") else ""):
        if cand and len(by.get(cand, [])) == 1:
            return by[cand][0]
    if len(k) < 8:
        return ""
    close = difflib.get_close_matches(k, [x for x in by if len(by[x]) == 1], n=2, cutoff=0.88)
    if len(close) != 1 or by[close[0]][0] in _NEVER_GUESSED or by[close[0]][0].startswith("memory_"):
        return ""
    return by[close[0]][0]


_JSON_IN_TAG = re.compile(
    "<tool_call>\\s*(?:```[a-z_]*\\s*)?(\\{.*?\\})\\s*(?:```\\s*)?(?:</tool_call>|$)", re.S
)
_WRAPPED_CALLS = re.compile(
    '\\s*(?:<tool_call>\\s*)?(?:```(?:json|tool_call|tool)?\\s*)?\\{\\s*"tool_calls"\\s*:'
)
INCOMPLETE_BATCH = "incomplete JSON tool batch"
_SMART_QUOTES = {8220: '"', 8221: '"', 8216: "'", 8217: "'", 171: '"', 187: '"'}
_FENCE = re.compile("```(?:json|tool_call|tool)?[ \\t]*\\n?\\s*(\\{.*?\\})\\s*```", re.S)
_PY_CALL = re.compile("(?m)^\\s*`?(?P<name>[a-z_]{4,30})\\((?P<args>[^()\\n]*)\\)`?\\s*$")
_GENERIC = {
    "search",
    "read",
    "fetch",
    "browse",
    "scrape",
    "mail",
    "email",
    "plot",
    "chart",
    "python",
    "document",
    "presentation",
    "slides",
    "excel",
    "spreadsheet",
    "powerpoint",
    "recherche",
    "chercher",
}


def _lead_ok(before: str) -> bool:
    b = before.strip()
    return not b or ("\n" not in b and len(b) <= 120 and ("`" not in b) and ("{" not in b))


def _in_fence(text: str, pos: int) -> bool:
    return text[:pos].count("```") % 2 == 1


def _json_calls(blob: str, offered: set[str]) -> list[dict] | None:
    try:
        data = parse_json_like(blob)
    except (ValueError, RecursionError):
        try:
            data = parse_json_like(blob.translate(_SMART_QUOTES))
        except (ValueError, RecursionError):
            return []
    wrapped = isinstance(data, dict) and "tool_calls" in data
    if wrapped and _objects(blob) != [(0, len(blob))]:
        return None
    items = data["tool_calls"] if wrapped else [data]
    if not isinstance(items, list) or not items:
        return None
    calls = []
    for item in items:
        got = _json_call(item, wrapped=wrapped)
        if not got or resolve_tool(got[0], offered)[0] not in offered:
            return None if wrapped else []
        calls.append({"name": got[0], "arguments": got[1]})
    return calls


def _json_call(data, *, wrapped: bool) -> tuple[str, dict] | None:
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("function"), dict):
        data = data["function"]
    name = data.get("name") or data.get("tool") or data.get("tool_name")
    args = data.get(
        "arguments", data.get("parameters", data.get("args", data.get("input", None if wrapped else {})))
    )
    if isinstance(args, str):
        try:
            args = json.loads(args) if wrapped else parse_json_like(args)
        except (ValueError, RecursionError):
            return None
    if not isinstance(name, str) or not isinstance(args, dict):
        return None
    return (name, args)


def _objects(text: str) -> list[tuple[int, int]]:
    out, depth, start, in_str, esc = ([], 0, -1, False, False)
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth, start = (depth + 1, i if depth == 0 else start)
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0:
                out.append((start, i + 1))
    return out


def _py_args(text: str) -> dict | None:
    s = text.strip()
    if not s:
        return {}
    if s.startswith("{"):
        try:
            v = parse_json_like(s)
        except ValueError:
            return None
        return v if isinstance(v, dict) else None
    try:
        node = ast.parse(f"f({s})", mode="eval").body
    except SyntaxError:
        return None
    if not isinstance(node, ast.Call) or node.args:
        return None
    out = {}
    for kw in node.keywords:
        if kw.arg is None:
            return None
        try:
            out[kw.arg] = ast.literal_eval(kw.value)
        except ValueError:
            return None
    return out


def salvage_calls(
    text: str, offered: set[str], *, code_ask: bool = False, flagged: bool = False
) -> tuple[list[dict], str, str]:
    text = text or ""
    calls, cut, tags = ([], None, 0)
    for m in _JSON_IN_TAG.finditer(text):
        got = _json_calls(m.group(1), offered)
        if got is None:
            return ([], text, INCOMPLETE_BATCH)
        if got:
            calls.extend(got)
            tags += 1
            cut = m.start() if cut is None else cut
    if calls and tags != text.count("<tool_call>"):
        return ([], text, INCOMPLETE_BATCH)
    if calls:
        return (calls, text[:cut].strip(), "tool call written as JSON read")
    if code_ask or flagged:
        return ([], text, "")
    m = _FENCE.search(text)
    tagged = bool(m and re.match("```[a-z_]", m.group(0)))
    lead = text[: m.start()] if m else ""
    if m and (not lead.strip() or (not tagged and _lead_ok(lead))) and _lead_ok(text[m.end() :]):
        got = _json_calls(m.group(1), offered)
        if got is None:
            return ([], text, INCOMPLETE_BATCH)
        if got:
            return (got, text[: m.start()].strip(), "tool call written in a code block read")
    objs = [(a, b) for a, b in _objects(text) if not _in_fence(text, a)]
    if objs and _lead_ok(text[: objs[0][0]]):
        prev = None
        for a, b in objs:
            if prev is not None and text[prev:a].strip(" \t\n,;"):
                break
            blob = text[a:b]
            if not any(

                    k in blob.translate(_SMART_QUOTES)
                    for k in ('"name"', '"tool"', '"tool_name"', '"tool_calls"')

            ):
                break
            got = _json_calls(blob, offered)
            if got is None:
                return ([], text, INCOMPLETE_BATCH)
            if not got or not any(k in blob for k in ("arguments", "parameters", '"args"', '"input"')):
                break
            calls.extend(got)
            cut, prev = (a if cut is None else cut, b)
        if calls and text[prev:].lstrip(" \t\r\n,;").startswith(("{", "<tool_call>", "<function=")):
            return ([], text, INCOMPLETE_BATCH)
    if calls:
        return (calls, text[:cut].strip(), "tool call written as JSON in the text read")
    if _WRAPPED_CALLS.match(text):
        return ([], text, INCOMPLETE_BATCH)
    m = next((m for m in _PY_CALL.finditer(text) if not _in_fence(text, m.start())), None)
    if m and _lead_ok(text[: m.start()]):
        raw = m.group("name")
        name = resolve_tool(raw, offered)[0]
        args = _py_args(m.group("args"))
        if (
            name in offered
            and raw not in _GENERIC
            and (args is not None)
            and (args or m.group("args").strip() == "")
        ):
            return (
                [{"name": raw, "arguments": args}],
                text[: m.start()].strip(),
                "tool call written as code read",
            )
    return ([], text, "")


ARG_ALIASES = {}
_WRAPPERS = ("arguments", "parameters", "args", "input", "params", "kwargs")


def repair_args(
    tool: str, args, *, request: str = "", workspace: Path | None = None
) -> tuple[object, list[str]]:
    notes: list[str] = []
    if isinstance(args, str):
        try:
            decoded = parse_json_like(args)
        except ValueError:
            decoded = None
        if isinstance(decoded, dict):
            args, _ = (decoded, notes.append("arguments: JSON text decoded"))
    if not isinstance(args, dict):
        return (args, notes)
    args = dict(args)
    if (
        len(args) == 1
        and next(iter(args)) in _WRAPPERS
        and (next(iter(args)) not in (ARG_ALIASES.get(tool) or {}))
    ):
        inner = next(iter(args.values()))
        if isinstance(inner, str):
            try:
                inner = parse_json_like(inner)
            except ValueError:
                inner = None
        if isinstance(inner, dict):
            args = dict(inner)
            notes.append("arguments: wrapper object removed")
    for want, alts in (ARG_ALIASES.get(tool) or {}).items():
        if want in args and args[want] not in (None, "", [], {}):
            continue
        alt = next((a for a in alts if a in args and a != want and (args[a] not in (None, ""))), None)
        if alt is not None:
            args[want] = args.pop(alt)
            notes.append(f"'{alt}' read as '{want}'")
    for k in [k for k, v in args.items() if v is None]:
        args.pop(k)
        notes.append(f"{k}: null dropped")
    return (args, notes)
