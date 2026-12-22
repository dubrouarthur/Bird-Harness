"""State transitions for native document writers and file-based tools."""
from __future__ import annotations


def file_issue(size, limit=None):
    if type(size) is not int or size < 0:
        return "missing"
    if not size:
        return "empty"
    if limit is not None and size > limit:
        return "too_large"
    return None


def review_issue(meta):
    if type(meta.get("defects")) is int and meta["defects"] > 0:
        return "defects"
    if meta.get("checked") is False or meta.get("rendered") is False:
        return "unchecked"
    return None


def disposition(proof, *, allowed=False, reminded=False):
    """The host supplies a read-only check. Never resubmit an ambiguous write."""
    if proof == "present":
        return "deliver"
    if proof == "missing" and allowed and not reminded:
        return "repair"
    return "report"


def missing_formats(omitted, *, answered, attempted, unsafe, question, room):
    """A missing format can request one new decision, never replay a writer."""
    return bool(omitted and answered and not attempted and not unsafe and not question and room)
