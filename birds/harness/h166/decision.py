"""Decision boundary shared by project hosts. No shell, filesystem or provider access."""
from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class NativeCalls:
    """An in-process receipt from a validating adapter, never deserialized from a model."""

    calls: tuple[dict, ...]


def argument_text(name, key, value, reserved, *, quote_strings=False):
    """Preserve strings that would be coerced by the legacy tool envelope.

    Narrow to literal fields. Wrappers and schema-controlled options still go
    through the host's normal validation and coercion rules.
    """
    raw = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    if (quote_strings and isinstance(value, str)) or reserved.search(raw):
        return json.dumps(value, ensure_ascii=False).replace("<", r"\u003c")
    if (isinstance(value, str) and name in {
        "project_write", "project_edit", "project_read", "project_run", "write_file", "edit_file", "read_file",
    } and key in {"content", "path", "command", "directory", "old", "new", "text"}):
        try:
            json.loads(raw)
        except ValueError:
            return raw
        except RecursionError:
            pass  # A deeply nested file is still literal text.
        return json.dumps(value, ensure_ascii=False)
    return raw


@dataclass(frozen=True)
class Decision:
    text: str
    parsed: dict
    parse_error: bool
    broken: bool
    example: bool
    at_limit: bool
    native: NativeCalls | None


def decode(out, think, max_calls):
    from birds.parse import dangling_call, parse_step

    broken_batch = out.get("incomplete_tool_batch")
    example = out.get("literal_tool_example") is True
    if example and (
        think
        and (not out.get("native_transport"))
        or out.get("cut_call")
        or out.get("finish_reason") == "length"
        or any(t in (out.get("text") or "") for t in ("<think>", "</think>", "<|im_end|>"))
    ):
        broken_batch = True
    text = "" if broken_batch else out.get("text") or ""
    if not example and "</think>" not in text and (think or text.lstrip().startswith("<think>")):
        cut = dangling_call(text) if "<function" in text or "<tool_call>" in text else None
        text = (
            "<think>" + text + "</think>"
            if cut is None
            else "<think>" + text[:cut] + "</think>" + text[cut:]
        )
    limit_hit = out.get("finish_reason") == "length"
    example = example and (not broken_batch)
    native = out.get("validated_calls")
    if isinstance(native, NativeCalls):
        # Only the trusted adapter can construct this type. Do not
        # splice text into a native batch or accept a partial batch.
        if (not out.get("native_transport") or example or broken_batch
                or limit_hit or out.get("cut_call") or out.get("text")
                or not 1 <= len(native.calls) <= max_calls):
            broken_batch = True
        parsed = {"reasoning": "", "content": "",
                  "tool_calls": [] if broken_batch else list(native.calls)}
        parse_error = bool(broken_batch)
    elif example:
        parsed, parse_error = ({"reasoning": "", "content": text, "tool_calls": []}, False)
    else:
        parsed, parse_error = parse_step(text, truncated=limit_hit)
    return Decision(text, parsed, parse_error, bool(broken_batch), example, limit_hit, native)


def project_request(agent, prompt, think, *, cap, deadline, recovering, quiet):
    """The host supplies a transport. The harness owns the per-call budget and recovery mode."""
    previous = agent.cfg.max_tokens
    try:
        agent.cfg.max_tokens = max(1, int(cap))
        return agent._generate(prompt, think, deadline, quiet=quiet, recovering=recovering and not quiet)
    finally:
        agent.cfg.max_tokens = previous


@dataclass(frozen=True)
class Proof:
    """No executable instructions, paths, command arguments or tool output."""

    stale: int
    failed: int
    incomplete: int
    passed: int

    @property
    def unresolved(self):
        return self.stale + self.failed + self.incomplete

    def status(self, lang):
        if lang == "fr":
            return (f"Tests sur la version actuelle — {self.passed} réussis, {self.failed} en échec, "
                    f"{self.incomplete} incomplets. Contrôles sur une ancienne version — {self.stale}.")
        return (f"Current revision — {self.passed} passed, {self.failed} failed, "
                f"{self.incomplete} incomplete. Checks on older revisions — {self.stale}.")

    def advise(self, lang):
        if lang == "fr":
            next_step = ("Analyse le premier échec avant de modifier le code." if self.failed else
                         "Vérifie les changements avec le test pertinent sur la dernière version.")
            return (self.status(lang) + " " + next_step +
                    " Respecte les permissions et la demande. Si le test est impossible, signale la limite.")
        next_step = ("Inspect the first failure before editing again." if self.failed else
                     "Check the change with the relevant test on this revision.")
        return (self.status(lang) + " " + next_step +
                " Respect permissions and the request. If blocked, report the limitation.")

    def final(self, lang, text):
        """Correct positive claims in the handoff even if a host lacks a final UI filter."""
        import re
        if not self.unresolved:
            return text
        # Keep explanations of specific failures. Do not retain a blanket success
        # or a terse completion when the latest receipt contradicts it.
        status = self.status(lang)
        claim = re.search(
            r"\b(?:all (?:the )?(?:tests?|checks?|suites?)(?: (?:are|have|now|were))* "
            r"(?:passed|pass|passing|green|successful)|(?:tests?|checks?) (?:all )?passed|"
            r"(?:tous (?:les|mes) )?(?:tests?|contrôles?)(?: (?:sont|ont|au|tous|bien))* "
            r"(?:réussis?|passés?|passent|vert)|tout (?:est au vert|passe))\b", text, re.I)
        if claim or not text.strip() or re.fullmatch(r"(?:done|finished|complete|fini|terminé|fait)[. !]*",
                                                    text.strip(), re.I):
            return status
        return status + "\n\n" + text


def project_proof(project):
    head = project.get("head")
    rows = (project.get("check_evidence") or {}).values()
    if not head or not rows:
        return None
    stale = sum(row.get("head") != head for row in rows)
    passed = sum(row.get("head") == head and row.get("status") == "ok" for row in rows)
    failed = sum(row.get("head") == head and row.get("status") == "failed" for row in rows)
    incomplete = len(rows) - stale - passed - failed + int(bool(project.get("check_overflow")))
    return Proof(stale, failed, incomplete, passed)


def review_changed_revision(project, mem, lang):
    """One bounded model decision if an earlier gate was spent on different code.

    Called only after regular gates decline and the host confirms capacity.
    Never replay a command or approve a tool. Keep the bit across a pause.
    """
    head = project.get("head")
    made = project.get("made")
    previous = mem.get("last_gate_head")
    if (mem.get("proof_review") or not previous or not head or head == previous
            or not made or made[-1] != head):
        return None
    proof = project_proof(project)
    if not proof or not (proof.failed or (proof.stale and not proof.passed)):
        return None
    mem["proof_review"] = 1
    return "note", proof.advise(lang)
