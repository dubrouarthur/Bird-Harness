from __future__ import annotations


def _clean(msgs: list[dict], thinking: bool) -> list[dict]:
    out = []
    for m in msgs:
        m = dict(m)
        if m["role"] == "assistant":
            m["reasoning_content"] = m.get("reasoning_content") or "" if thinking else ""
        out.append(m)
    return out


def prompt(tok, messages: list[dict], tools: list | None, thinking: bool) -> str:
    return tok.apply_chat_template(
        _clean(messages, thinking),
        tools=tools or None,
        enable_thinking=thinking,
        tokenize=False,
        add_generation_prompt=True,
    )
