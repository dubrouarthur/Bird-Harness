"""Evaluate trusted structured receipts, never model text or command output."""
from __future__ import annotations

from dataclasses import dataclass

from .delivery import review_issue

_TERMINALS = {"run_command", "run_python", "project_run", "file_job"}
_DELIVERIES = {"make_deck": "deck", "make_word": "document", "make_excel": "workbook",
               "edit_office_file": "office", "run_office_script": "office"}


@dataclass(frozen=True)
class Evidence:
    code: int | None = None
    failed: bool = False
    timeout: bool = False
    incomplete: bool = False
    guidance: str = ""


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _positive(value):
    return type(value) is int and value > 0


def assess(name, receipt, *, extended):
    """Project proofs are flat. Host tools additionally return typed cards.

    Negative evidence wins. Missing checks never authorize a finish. Silence
    means only that the tool returned, not that its output was validated.
    """
    raw = _mapping(receipt)
    failed = bool(raw.get("failed") or raw.get("ok") is False)
    timed = bool(raw.get("timeout") or raw.get("timed_out"))
    code = raw.get("exit_code", raw.get("exit"))
    code = code if type(code) is int else None
    if not extended:
        return Evidence(code, failed, timed)
    partial = raw.get("unverified") is True
    guidance = ""
    if name in _TERMINALS:
        work = _mapping(raw.get("work"))
        widget = _mapping(raw.get("widget"))
        for part in (work if name == "project_run" and work.get("kind") == "run" else {},
                     widget if widget.get("type") == "terminal" else {}):
            rc = part.get("exit_code", part.get("exit"))
            if type(rc) is int and code in (None, 0):
                code = rc
            failed |= part.get("ok") is False
            timed |= part.get("timed_out") is True or rc == -1
    elif name == "check_page":
        page = _mapping(raw.get("pagecheck"))
        timed |= page.get("timed_out") is True
        failed |= page.get("status") == "issues"
        partial = page.get("status") in ("unverified", "incomplete", "partial")
    elif name in _DELIVERIES:
        doc = _mapping(raw.get(_DELIVERIES[name]))
        quality = review_issue(doc)
        defects = quality == "defects"
        failed |= defects
        refused = _positive(doc.get("refused"))
        partial = refused or quality == "unchecked" or doc.get("pdf_missing") is True
        if defects or partial:
            guidance = ("Some requested edits were refused. Respect the refusal and identify what was left unchanged."
                        if refused else "Review the reported defects on this version before claiming success."
                        if defects else "Verification is incomplete. Report the missing check or export.")
    elif name in ("chat", "resume", "office", "translate", "canvas", "crew"):
        # The controller supplies only these booleans. Never forward a report.
        partial = raw.get("incomplete") is True
    return Evidence(code, failed, timed, partial and not failed, guidance)
