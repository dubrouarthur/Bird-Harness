from __future__ import annotations

import ast
import json
import re

_BULLET = re.compile("^\\s*(?:[-*•·]|\\d{1,2}[.)])\\s+")


def _balance(text: str) -> str:
    stack, in_str, esc = ([], False, False)
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "[{":
            stack.append("]" if ch == "[" else "}")
        elif ch in "]}" and stack and (stack[-1] == ch):
            stack.pop()
    out = text + ('"' if in_str else "")
    out = re.sub(",\\s*$", "", out)
    return out + "".join(reversed(stack))


def parse_json_like(text: str):
    s = text.strip()
    if s.startswith("```"):
        s = re.sub("^```[a-zA-Z]*\\s*|\\s*```$", "", s)
    candidates = [s, re.sub(",\\s*([\\]}])", "\\1", s)]
    candidates.append(_balance(candidates[-1]))
    for c in candidates:
        try:
            return json.loads(c)
        except ValueError:
            pass
    for c in candidates:
        try:
            return json.loads(c, strict=False)
        except ValueError:
            pass
    try:
        value = ast.literal_eval(_balance(s))
        return list(value) if isinstance(value, tuple) else value
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        raise ValueError("not JSON") from None


def _types(spec: dict) -> list[str]:
    t = spec.get("type")
    return t if isinstance(t, list) else [t] if t else []


def _number(text: str):
    s = text.strip().replace("\u202f", "").replace("\xa0", "").replace(" ", "")
    if re.fullmatch("[-+]?\\d+", s):
        return int(s)
    if re.fullmatch("[-+]?\\d*[.,]\\d+", s):
        return float(s.replace(",", "."))
    raise ValueError


def _split_list(text: str) -> list[str]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) > 1:
        return [_BULLET.sub("", ln).strip() for ln in lines]
    parts = [p.strip() for p in re.split("[;,]", text) if p.strip()]
    return parts if len(parts) > 1 else [_BULLET.sub("", text).strip()]


def coerce(value, spec: dict, path: str, notes: list[str]):
    types = _types(spec)
    if not types or ("string" in types and isinstance(value, str)):
        return value
    if types == ["string"] and isinstance(value, dict | list):
        notes.append(f"{path}: JSON value kept as its text")
        return json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if types == ["string"] and (value is None or isinstance(value, bool | int | float)):
        notes.append(f"{path}: {type(value).__name__} kept as its text")
        return json.dumps(value)
    if isinstance(value, str) and ("array" in types or "object" in types):
        s = value.strip()
        if s[:1] in "[{" or s.startswith("```"):
            try:
                decoded = parse_json_like(s)
                notes.append(f"{path}: JSON text decoded")
                return coerce(decoded, spec, path, notes)
            except ValueError:
                pass
        if "array" in types and _types(spec.get("items") or {}) == ["string"] and s:
            notes.append(f"{path}: text split into a list")
            return _split_list(s)
        return value
    if isinstance(value, str) and ("integer" in types or "number" in types):
        try:
            n = _number(value)
        except ValueError:
            return value
        if "integer" in types and isinstance(n, float) and n.is_integer():
            n = int(n)
        if "integer" in types and (not isinstance(n, int)) and ("number" not in types):
            return value
        notes.append(f"{path}: number read from text")
        return n
    if (
        isinstance(value, str)
        and "boolean" in types
        and (value.strip().lower() in ("true", "false", "oui", "non"))
    ):
        notes.append(f"{path}: boolean read from text")
        return value.strip().lower() in ("true", "oui")
    if "array" in types and (not isinstance(value, list)) and (value is not None):
        item_types = _types(spec.get("items") or {})
        if isinstance(value, dict) and "object" in item_types:
            notes.append(f"{path}: single object wrapped in a list")
            return coerce([value], spec, path, notes)
        if isinstance(value, dict) and value and all(isinstance(v, dict) for v in value.values()):
            notes.append(f"{path}: object of objects turned into a list")
            return coerce(list(value.values()), spec, path, notes)
        return value
    if isinstance(value, list) and "array" in types:
        items = spec.get("items") or {}
        return [coerce(v, items, f"{path}/{i}", notes) for i, v in enumerate(value)]
    if isinstance(value, dict) and "object" in types:
        props = spec.get("properties") or {}
        return {k: coerce(v, props[k], f"{path}/{k}", notes) if k in props else v for k, v in value.items()}
    return value


class ArgError(ValueError):
    def __init__(self, path: str, message: str):
        super().__init__(message)
        self.path = path


def coerce_args(tool: str, args: dict, schema: dict) -> tuple[dict, list[str]]:
    notes: list[str] = []
    props = schema.get("properties") or {}
    required = set(schema.get("required") or [])
    for k in [
        k
        for k, v in args.items()
        if v is None and k in props and (k not in required) and ("null" not in _types(props[k]))
    ]:
        args.pop(k)
        notes.append(f"{k}: null left out (optional)")
    out = {k: coerce(v, props[k], k, notes) if k in props else v for k, v in args.items()}
    return (out, notes)
