from __future__ import annotations

import re

_HEADS = ("[Mémo de ce tour — ", "[Memo of this turn — ")


def reply_excerpt(text: str, cut: int, floor: int) -> str:
    from birds.harness.guard import truncate_both

    end = max(text.rfind(head) for head in _HEADS)
    if end < 0:
        end = max(text.rfind(head) for head in ("[canvas ", "[Analyse de ", "[Analysis of "))
    if end < 0:
        end = len(text)
    return truncate_both(text[:end], max(floor, end - cut)) + text[end:]


def cap(text: str, cap_chars: int, *, keep_tail: int = 0) -> str:
    if len(text) <= cap_chars:
        return text
    head = cap_chars * 2 // 3
    if keep_tail < cap_chars:
        head = min(head, cap_chars - keep_tail)
    tail = cap_chars - head
    return text[:head] + "\n[…]\n" + text[-tail:]


_TRANSCRIPT = re.compile(
    "(?m)^\\[(?:Image jointe|Attached image) : [^\\n]*\\]\\n|^\\[(?:Donnée externe|External data)\\s*:"
)


def before_transcript(text: str) -> str:
    marker = _TRANSCRIPT.search(text)
    return text[: marker.start()] if marker else text
