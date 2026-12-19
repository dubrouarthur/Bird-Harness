from __future__ import annotations

import json
import re

_OPEN = re.compile("(?:<tool_call>\\s*)?<function(?:=|\\s+name=)\\s*[\\\"']?([\\w.\\- ]+?)[\\\"']?\\s*>")
_END = re.compile("</function(?=[\\s=>])[^>]*>(?:\\s*</tool_call>)?|</tool_call>")
_PARAM = re.compile(
    "<parameter(?:=|\\s+name=)\\s*[\\\"']?([\\w\\-]+)[\\\"']?\\s*>\\n?(.*?)\\n?(?:</parameter(?=[\\s=>])[^>]*>|(?=<parameter[=\\s])|\\Z)",
    re.S,
)
_PARAM_END = re.compile("</parameter(?=[\\s=>])[^>]*>\\s*\\Z")
_THINK = re.compile("<think>(.*?)</think>", re.S)
_CALL_START = re.compile("\\s*(?:<function\\b|[{\\[]|\\Z)")
TOOL_OPEN = "<tool_call>"
_FILE_CHANGES = frozenset(("write_file", "project_write", "edit_file", "project_edit", "edit"))


def _value(raw: str):
    try:
        v = json.loads(raw)
    except (ValueError, TypeError):
        return raw
    if isinstance(v, (int, float)) and (not isinstance(v, bool)) and (json.dumps(v) != raw.strip()):
        return raw
    return v


def _inline_example(text: str, pos: int) -> bool:
    line = text[text.rfind("\n", 0, pos) + 1 : pos]
    return line.replace("```", "").count("`") % 2 == 1


def _json_args(body: str):
    from birds.harness.coerce import parse_json_like

    try:
        v = parse_json_like(body.strip())
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


def _calls(text: str, truncated: bool) -> tuple[list[dict], int | None, bool]:
    calls, first, pos, through = ([], None, 0, 0)
    while m := _OPEN.search(text, pos):
        pos = m.end()
        if _inline_example(text, m.start()):
            continue
        end, nxt = (_END.search(text, m.end()), _OPEN.search(text, m.end()))
        if end and (nxt is None or end.start() <= nxt.start()):
            body, pos = (text[m.end() : end.start()], end.end())
        else:
            body = text[m.end() : nxt.start() if nxt else len(text)]
            if not _PARAM_END.search(body) or (truncated and (not nxt)):
                return ([], None, True)
            pos = nxt.start() if nxt else len(text)
        name = m.group(1).strip()
        strict = name.casefold() in _FILE_CHANGES
        params = [] if strict and body.lstrip().startswith("{") else list(_PARAM.finditer(body))
        if params:
            args = {}
            consumed = 0
            for param in params:
                key, raw = param.groups()
                if strict and (key in args or body[consumed : param.start()].strip()):
                    return ([], None, True)
                args[key] = _value(raw)
                consumed = param.end()
            if strict and (body[consumed:].strip() or not _PARAM_END.search(body)):
                return ([], None, True)
        elif body.strip().startswith("{"):
            args = _json_args(body)
            if args is None:
                return ([], None, True)
        elif body.strip():
            return ([], None, True)
        else:
            args = {}
        if dangling_call(text[through : m.start()]) is not None:
            return ([], None, True)
        calls.append({"name": name, "arguments": args})
        through = pos
        first = m.start() if first is None else first
    if calls:
        rest = text[through:]
        if dangling_call(rest) is not None or (truncated and rest.strip()):
            return ([], None, True)
    return (calls, first, False)


def dangling_call(content: str) -> int | None:
    pos = 0
    while (i := content.find(TOOL_OPEN, pos)) >= 0:
        pos = i + len(TOOL_OPEN)
        if not _inline_example(content, i) and _CALL_START.match(content, pos):
            return i
    m = next((m for m in _OPEN.finditer(content) if not _inline_example(content, m.start())), None)
    return m.start() if m else None


def parse_output(text: str) -> dict:
    return parse_step(text)[0]


def parse_step(text: str, *, truncated: bool = False) -> tuple[dict, bool]:
    text = text.replace("<|im_end|>", "")
    reasoning = ""
    if "</think>" in text:
        reasoning, text = text.split("</think>", 1)
        reasoning = reasoning.replace("<think>", "").strip()
        more = [m.strip() for m in _THINK.findall(text)]
        if more:
            reasoning, text = ("\n\n".join([reasoning, *more]).strip(), _THINK.sub("", text))
        if not text.strip() and _OPEN.search(reasoning):
            cut = _OPEN.search(reasoning).start()
            reasoning, text = (reasoning[:cut].strip(), reasoning[cut:])
    elif text.lstrip().startswith("<think>"):
        text = text.lstrip()[len("<think>") :]
    calls, first, broken = _calls(text, truncated)
    content = text[:first].strip() if calls else text.strip()
    return ({"reasoning": reasoning, "content": content, "tool_calls": calls}, broken)
