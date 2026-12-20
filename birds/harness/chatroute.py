from __future__ import annotations

import itertools
import json
import re

_RESERVED_TAG = re.compile("<(?:/?(?:tool_call|function|parameter|think)\\b|\\|im_end\\|>)")
_ACTION_TAG = re.compile("<(?:tool_call\\b|function(?:=|\\s+name=))")


def _tool_illustration(text):
    if any(tag in text for tag in ("<think>", "</think>", "<|im_end|>")):
        return False
    fence = ""
    for line in text.splitlines():
        if fence:
            if line.strip() == fence:
                fence = ""
            continue
        opening = re.fullmatch("[ ]{0,3}(`{3,}|~{3,})[a-zA-Z0-9_+-]*[ \\t]*", line)
        if opening:
            fence = opening[1]
            continue
        if _ACTION_TAG.search(re.sub("`[^`\\n]+`", "", line)):
            return False
    return not fence


def native_text_kind(text: str) -> str:
    stripped = text.replace("<|im_end|>", "")
    if not _ACTION_TAG.search(stripped):
        if "<think>" in stripped and _ACTION_TAG.search(re.sub("<think>.*?</think>", "", stripped, flags=re.S)):
            return "ambiguous"
        return ""
    return "example" if _tool_illustration(text) else "ambiguous"


class InvalidArguments(ValueError):
    pass


def unique_arguments(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InvalidArguments("duplicate argument")
    return obj


class InvalidEdit(InvalidArguments):
    pass


def edit_arguments(args: dict) -> dict:
    from birds.canvas.exactedit import MAX_EDITS

    keys = set(args) - {"message"}
    base = {k: v for k, v in args.items() if k in {"path", "message"}}
    if keys in ({"path", "old", "new"}, {"path", "old", "new", "line"}):
        edits = [{k: v for k, v in args.items() if k not in base}]
    elif "edits" in args:
        if keys != {"path", "edits"}:
            raise InvalidEdit("mixed edit format")
        edits = args["edits"]
        if isinstance(edits, str):
            try:
                edits = json.loads(edits, object_pairs_hook=unique_arguments)
            except (ValueError, RecursionError):
                raise InvalidEdit("invalid edit object") from None
        if isinstance(edits, dict):
            edits = [edits]
    else:
        return args
    if not isinstance(edits, list) or not 1 <= len(edits) <= MAX_EDITS:
        raise InvalidEdit("invalid edit count")
    for item in edits:
        if (
            not isinstance(item, dict)
            or set(item) - {"old", "new", "line", "replace_all"}
            or (not isinstance(item.get("old"), str))
            or (not item["old"].strip())
            or (not isinstance(item.get("new"), str))
            or (item["old"] == item["new"])
            or ("line" in item and (type(item["line"]) is not int or item["line"] < 1))
            or ("replace_all" in item and type(item["replace_all"]) is not bool)
        ):
            raise InvalidEdit("invalid edit item")
    return {**base, "edits": edits}


class InvalidRead(InvalidArguments):
    pass


def read_arguments(args, first):
    if first not in ("start", "from_line"):
        raise ValueError("invalid line protocol")
    out = args.copy()
    if "end" in out and (not set(out) & {"start", "from_line", "start_line", "line_start"}):
        raise InvalidRead("end needs an explicit start line")
    for dest, keys in (
        (first, ("start", "from_line", "start_line", "line_start")),
        ("to_line", ("to_line", "end_line", "line_end", "end")),
    ):
        found = [k for k in keys if k in out]
        if len(found) > 1:
            raise InvalidRead("ambiguous line range")
        if not found:
            continue
        value = out.pop(found[0])
        if isinstance(value, str) and re.fullmatch("[1-9][0-9]{0,8}", value):
            value = int(value)
        if type(value) is not int or value < 1:
            raise InvalidRead("positive line number required")
        out[dest] = value
    if set(out) & {"offset", "content", "limit", "length", "line_count", "num_lines", "full"}:
        raise InvalidRead("unsupported read parameters")
    if "end" in args and set(out) != {"path", first, "to_line"}:
        raise InvalidRead("ambiguous read parameters")
    if "to_line" in out and out["to_line"] < out.get(first, 1):
        raise InvalidRead("invalid line order")
    return out


def call_text(name: str, arguments, *, first_line="from_line") -> str:
    if not isinstance(name, str) or not name.strip() or (not re.fullmatch("[\\w. -]+", name)):
        raise ValueError("invalid tool name")
    if isinstance(arguments, str):
        arguments = json.loads(arguments, object_pairs_hook=unique_arguments) if arguments.strip() else {}
    if not isinstance(arguments, dict) or any(not re.fullmatch("[\\w-]+", k) for k in arguments):
        raise InvalidArguments("expected a tool arguments object")
    if name == "project_read":
        wrapped = set(arguments) & {"arguments", "parameters", "args", "input", "params", "kwargs"}
        if wrapped:
            if first_line != "from_line" or len(arguments) != 1:
                raise InvalidRead("ambiguous read envelope")
            inner = next(iter(arguments.values()))
            try:
                arguments = (
                    json.loads(inner, object_pairs_hook=unique_arguments) if isinstance(inner, str) else inner
                )
            except (ValueError, RecursionError):
                raise InvalidRead("invalid read envelope") from None
            if not isinstance(arguments, dict) or not isinstance(arguments.get("path"), str):
                raise InvalidRead("invalid read envelope")
        arguments = read_arguments(arguments, first_line)
        if wrapped and set(arguments) - {"path", first_line, "to_line"}:
            raise InvalidRead("unexpected wrapped read fields")
    if name == "project_edit":
        arguments = edit_arguments(arguments)
    if len(arguments) == 1 and next(iter(arguments)) in (
        "arguments",
        "parameters",
        "args",
        "input",
        "params",
        "kwargs",
    ):
        inner = next(iter(arguments.values()))
        if isinstance(inner, str):
            raw = inner.strip()
            if raw.startswith('"'):
                try:
                    raw = json.loads(raw).strip()
                except json.JSONDecodeError:
                    raw = ""
            if raw.startswith("```"):
                raw = re.sub("^```[a-zA-Z]*\\s*|\\s*```$", "", raw)
            if raw.startswith("{"):
                json.loads(raw, object_pairs_hook=unique_arguments)
    out = [f"<tool_call>\n<function={name}>\n"]
    for k, v in arguments.items():
        raw = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        if _RESERVED_TAG.search(raw):
            raw = json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")
        out.append(f"<parameter={k}>\n{raw}\n</parameter>\n")
    out.append("</function>\n</tool_call>")
    return "".join(out)


MAX_IMAGES = 8
TOOL_IMAGES = 4
TOOL_IMAGE_BYTES = 1500000
LEFT_OUT = "\n(Picture left out of this result: image budget of the request.)"


def tool_image_budget(messages: list[dict], turn_images: int = 0) -> dict[int, list[str]]:
    from birds.harness.toolresult import is_data_image

    room = max(0, min(TOOL_IMAGES, MAX_IMAGES - turn_images))
    size, keep = (0, {})
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if m.get("role") != "tool" or not m.get("images"):
            continue
        kept = []
        for u in m["images"]:
            if room and is_data_image(u) and (size + len(u) <= TOOL_IMAGE_BYTES):
                kept.append(u)
                room, size = (room - 1, size + len(u))
        keep[i] = kept
    return keep


def openai_messages(messages: list[dict], images: list[str] | None = None) -> list[dict]:
    out, pending, ids, notes = ([], [], itertools.count(1), itertools.count(1))
    last_user = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)
    shown = tool_image_budget(messages, len(images or []))
    for i, m in enumerate(messages):
        role = m.get("role")
        if role == "assistant":
            msg = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("reasoning_content"):
                msg["reasoning_content"] = m["reasoning_content"]
            calls = []
            for c in m.get("tool_calls") or []:
                fn = c.get("function") if isinstance(c.get("function"), dict) else c
                args = fn.get("arguments")
                cid = c.get("id") or f"call_{next(ids)}"
                calls.append(
                    {
                        "id": cid,
                        "type": "function",
                        "function": {
                            "name": fn.get("name", ""),
                            "arguments": args
                            if isinstance(args, str)
                            else json.dumps(args or {}, ensure_ascii=False),
                        },
                    }
                )
                pending.append(cid)
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
        elif role == "tool":
            cid = m.get("tool_call_id")
            if cid:
                if cid in pending:
                    pending.remove(cid)
            else:
                cid = pending.pop(0) if pending else f"note_{next(notes)}"
            text = _text(m.get("content"))
            if i in shown:
                kept = shown[i]
                text += LEFT_OUT if len(kept) < len(m["images"]) else ""
                content = (
                    [
                        {"type": "text", "text": text},
                        *({"type": "image_url", "image_url": {"url": u}} for u in kept),
                    ]
                    if kept
                    else text
                )
            else:
                content = text
            out.append({"role": "tool", "tool_call_id": cid, "content": content})
        else:
            if role == "user":
                pending = []
            content = m.get("content")
            if i == last_user and images:
                parts = [{"type": "image_url", "image_url": {"url": u}} for u in images]
                content = [*parts, {"type": "text", "text": _text(content)}]
            out.append({"role": role, "content": content if isinstance(content, list) else _text(content)})
    return out


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    return "" if content is None else json.dumps(content, ensure_ascii=False)
