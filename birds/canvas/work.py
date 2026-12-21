"""Bounded project loop with revision-aware checks.

Adapted in Python from QwenLM/qwen-code (Apache-2.0), including context
compression, truncation detection and tool concurrency scheduling.
Graded repetition reminders and context handoff draw on Kimi Code
(MoonshotAI, MIT). Only the project tool API is exposed here.
"""

from __future__ import annotations

import copy
import dataclasses
import difflib
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field

from birds.canvas import work_evidence

LANGS = ("fr", "en")

# First failing condition on the final idle exit, never tool text or paths.
IDLE_REVIEW_COUNTERS = frozenset({
    "idle_review_context", "idle_review_revision", "idle_review_budget",
    "idle_review_shell", "idle_review_pending", "idle_review_last_run",
    "idle_review_prior", "idle_review_git", "idle_review_interrupted",
    "idle_review_after_commit",
})


# Fixed numeric buckets only. Keep the aggregate for older hosts. Historical
# aggregates cannot be assigned a cause retrospectively.
RUN_REFUSALS = (
    "refused_resume", "refused_browser_retry", "refused_browser_incomplete",
    "refused_probe", "refused_repeat", "refused_failing_test", "refused_idle",
)


def _refuse_run(mem, reason, decisions=None):
    if decisions is not None:
        decisions.refused(reason)
    mem["runs_refused"] += 1
    mem[reason] = mem.get(reason, 0) + 1


def _int(v) -> int | None:
    return v if isinstance(v, int) and (not isinstance(v, bool)) and (v > 0) else None


SUPERSEDED = "[superseded: {path} was read again or changed later in this turn]"
EARLY_COMPACT_TOKENS = 12000
BROWSER_UNAVAILABLE = "Repeated browser attempts on this revision lacked measurements. Changing scenarios will not help. Report what remains unverified. Do not edit the project just to retry."
BROWSER_REPLAY_FAILED = "An original check still failed on replay. A passing alternative cannot prove a fix. Correct the code if the requirement warrants it, or report the remaining failure. Do not change the page to satisfy a mistaken check."


def browser_suite_id(checks: list[dict]) -> str:
    rows = sorted(
        json.dumps({k: v for k, v in check.items() if k != "name"}, sort_keys=True) for check in checks
    )
    return _digest(json.dumps(rows))


def browser_retry_stop(page: dict, head, args: dict) -> str:
    if not head or page.get("head") != head:
        return ""
    if page.get("recovered_suite") and args.get("checks"):
        from birds.canvas import acceptance

        if browser_suite_id(acceptance.clean(args["checks"])) == page["recovered_suite"]:
            return "This substitute suite was already played. Use the actual results of the original checks."
    if not page.get("ok"):
        outages = page.get("technical_failures")
        if outages == 3 or (outages == 2 and (not page.get("prior_js") or args.get("checks"))):
            return BROWSER_UNAVAILABLE
        if page.get("replay_exhausted"):
            return BROWSER_REPLAY_FAILED
    return ""


PRIOR_JS = {
    "fr": "Dernier contrôle incomplet. Un contrôle antérieur de cette même version a relevé une erreur JavaScript ({error}). Vérifie sa cause dans le code. Si la demande autorise les modifications, corrige-la et teste la nouvelle version. Ne rejoue pas une action au résultat incertain sur la version inchangée.",
    "en": "Latest check incomplete. An earlier check of this same revision found a JavaScript error ({error}). Inspect its cause in the code. If edits are in scope, fix it and test the new revision. Do not replay an action with an unknown outcome on the unchanged revision.",
}
GATE_PAGE = {
    "fr": "La dernière vérification de la page (check_page) sur la version actuelle a trouvé : {problems}. Corrige ces problèmes puis relance check_page avant de conclure ; une vérification d'acceptation qui demande ce que la personne ne voudrait pas se corrige elle-même (redonne-la, juste), sans abîmer la page.",
    "en": "The last page check (check_page) on the current version found: {problems}. Fix these problems, then run check_page again before you finish; an acceptance check that asks for what the person would not want is the thing to correct (state it again, right), without damaging the page.",
}
HARNESS_OPEN, HARNESS_CLOSE = ("<bird-harness>", "</bird-harness>")
_FORGED = re.compile("<\\s*(/?)\\s*bird[-_\\s]*harness\\b", re.I)


def harness_note(text: str) -> str:
    return f"{HARNESS_OPEN}\n{text}\n{HARNESS_CLOSE}"


def unforge(text: str) -> str:
    return _FORGED.sub(lambda m: "‹" + m.group(1) + "bird-harness", str(text or ""))


TODO_EVERY = 4
TODO_REMIND = {
    "fr": "Rappel : ta liste de tâches n'a pas bougé depuis {n} étapes ; il reste {items}. Une étape réussie n'est pas la fin du travail : continue la tâche en cours, et mets la liste à jour quand une tâche est finie (todo_write, une seule tâche « in_progress »).",
    "en": "Reminder: your to-do list has not changed for {n} steps; left: {items}. One successful step is not the end of the work: carry on with the current task, and update the list when a task is done (todo_write, one task « in_progress » at a time).",
}
CONTEXT_FULL = {"fr": "le contexte du modèle est plein", "en": "the model's context is full"}
CUT_SKELETON = 120
GATE_FAILED = {
    "fr": "La dernière commande, `{cmd}`, a échoué ({state}) sur la version actuelle du projet. Corrige la cause et relance-la avant de conclure, ou explique clairement pourquoi elle ne peut pas passer.",
    "en": "The last command, `{cmd}`, failed ({state}) on the current version of the project. Fix the cause and run it again before you finish, or explain clearly why it cannot pass.",
}
GATE_TODO = {
    "fr": "Ta liste de tâches a encore : {items}. Termine-les, ou mets la liste à jour (todo_write) et dis ce qui reste.",
    "en": "Your to-do list still has: {items}. Finish them, or update the list (todo_write) and say what is left.",
}
GATE_UNVERIFIED = {
    "fr": "Résultat indisponible ou commande enregistrée incomplète. Ne la répète pas automatiquement. Indique clairement ce qui reste à vérifier.",
    "en": "Result unavailable or saved command incomplete. Do not automatically replay it. State clearly what remains unverified.",
}
READ_NUDGE = {
    "fr": "Lecture seule. Réponds avec les éléments recueillis ou précise quelle information manque. Ne relis que pour vérifier un point nouveau.",
    "en": "Read-only. Answer from the evidence or identify the missing information. Only inspect a file to resolve a new question.",
}
NUDGE = {
    "fr": "Les dernières étapes n'ont rien modifié ni rien lu de nouveau. Change d'approche : modifie un fichier, lance une autre commande, ou conclus en disant ce qui bloque.",
    "en": "The last steps changed nothing and read nothing new. Change approach: edit a file, run another command, or finish and say what blocks you.",
}
BG_ENDED = {
    "fr": "Tâches en arrière-plan terminées depuis ta dernière étape :",
    "en": "Background tasks that ended since your last step:",
}
WRAP_UP = {
    "budget": {
        "fr": "Le budget de ce tour est atteint ({why}). Sans appeler d'outil, dis en quelques phrases ce qui est fait, ce qui reste, et l'état de la dernière vérification.",
        "en": "This turn's budget is spent ({why}). Without calling any tool, say in a few sentences what is done, what is left, and the state of the last check.",
    },
    "stuck": {
        "fr": "La même erreur revient ({n} fois) : arrête-toi là. Sans appeler d'outil, explique l'erreur, ce que tu as essayé, et pose une question précise à l'utilisateur.",
        "en": "The same error keeps coming back ({n} times): stop here. Without calling any tool, explain the error, what you tried, and ask the user one precise question.",
    },
    "no_progress": {
        "fr": "Le travail n'avance plus. Sans appeler d'outil, dis ce qui est fait, ce qui bloque, et ce que l'utilisateur peut préciser.",
        "en": "The work no longer moves forward. Without calling any tool, say what is done, what blocks you, and what the user could clarify.",
    },
    "inconclusive": {
        "fr": "Sans outil, résume ce qui a été fait et précise quel comportement reste à vérifier. Le scénario répété ne démontre pas ce comportement.",
        "en": "Without tools, summarize the work and say which behavior remains unverified. The repeated scenario does not establish that behavior.",
    },
}
_INSTALL = re.compile(
    "\\b(?:npm\\s+(?:i|install|ci|add)|yarn\\s+add|pnpm\\s+(?:i|install|add)|pip3?\\s+install|python3?\\s+-m\\s+pip\\s+install|uv\\s+(?:pip\\s+install|add)|poetry\\s+add|cargo\\s+add|go\\s+get|apt(?:-get)?\\s+install|curl|wget)\\b",
    re.I,
)
_COMPOUND = re.compile("[;&|`\\n<>]|\\$\\(")
_TWO_WORDS = {
    "npm",
    "npx",
    "yarn",
    "pnpm",
    "node",
    "python",
    "python3",
    "go",
    "cargo",
    "make",
    "deno",
    "bun",
    "uv",
    "sh",
    "bash",
    "zsh",
    "dash",
    "ruby",
    "perl",
    "php",
    "pwsh",
    "lua",
    "Rscript",
    "java",
}
_INTERPRETERS = {
    "python",
    "python3",
    "node",
    "deno",
    "bun",
    "sh",
    "bash",
    "zsh",
    "dash",
    "ruby",
    "perl",
    "php",
    "pwsh",
    "lua",
    "Rscript",
}
_INLINE = {"-c", "-e", "-p", "-E", "-r", "--eval", "--print", "--command", "-command", "eval", "-"}
_QUOTES = re.compile("[\\\"'\\\\]")


def command_prefix(command: object) -> str:
    cmd = " ".join(str(command or "").split())
    if not cmd:
        return ""
    if _COMPOUND.search(str(command or "")):
        return cmd
    words = cmd.split(" ")
    if words[0] in _INTERPRETERS:
        for w in words[1:]:
            if w in _INLINE or (
                w.startswith("-") and (not w.startswith("--")) and (w[1:2] != "m") and ("c" in w[1:])
            ):
                return cmd
            if not w.startswith("-") or w == "-m":
                break
    if words[0] in ("python", "python3") and len(words) > 2 and (words[1] == "-m"):
        return " ".join(words[:3])
    return " ".join(words[:2]) if words[0] in _TWO_WORDS and len(words) > 1 else words[0]


def is_install(command: object) -> bool:
    raw = str(command or "")
    return bool(_INSTALL.search(raw) or _INSTALL.search(_QUOTES.sub("", raw)))


@dataclass(frozen=True)
class NativeCalls:
    """An in-process receipt from a validating adapter, never deserialized from a model."""

    calls: tuple[dict, ...]
    # Visible provider content, for assistant history only. Never parsed or
    # forwarded to the final answer, tool arguments, audit or decision log.
    annotation: str = ""


@dataclass
class WorkPolicy:
    max_steps: int = 40
    tool_calls: int = 150
    writes: int = 60
    execs: int = 25
    segment_s: float = 240.0
    session_s: float = 1200.0
    out_tokens: int = 120000
    same_error: int = 3
    same_result: int = 2
    no_progress: int = 4
    end_gates: int = 2
    ask_runs: bool = False
    runs_idle: tuple = (5, 8)
    extend_steps: int = 12
    calls: int = 0
    wrote: int = 0
    ran: int = 0
    spent_s: float = 0.0
    tainted: bool = False
    extended: bool = False
    allowed: list[str] = field(default_factory=list)
    lang: str = "fr"

    @classmethod
    def for_cfg(cls, cfg, lang: str = "fr", **kw) -> WorkPolicy:
        seg = float(getattr(cfg, "timeout_s", 240.0) or 240.0)
        kw.setdefault("ask_runs", bool(getattr(cfg, "runner_ask", False)))
        return cls(segment_s=max(30.0, min(240.0, seg)), lang=lang if lang in LANGS else "fr", **kw)

    def dump(self) -> dict:
        return asdict(self)

    @classmethod
    def load(cls, raw: dict) -> WorkPolicy:
        known = {k: raw[k] for k in cls.__dataclass_fields__ if k in raw}
        if "runs_idle" in known:
            known["runs_idle"] = tuple(known["runs_idle"])
        return cls(**known)

    def confirm(self, tool, args: dict) -> bool:
        kind = getattr(tool, "kind", "write")
        if kind == "read":
            return False
        if kind == "write":
            return tool.name == "project_delete" and len(args.get("paths") or []) > 5
        if kind == "exec":
            cmd = str(args.get("command") or "")
            return (
                self.tainted or is_install(cmd) or (self.ask_runs and command_prefix(cmd) not in self.allowed)
            )
        return True

    def allow(self, tool, args: dict) -> None:
        if getattr(tool, "kind", "") == "exec":
            p = command_prefix(args.get("command"))
            if p and p not in self.allowed and (not is_install(args.get("command"))):
                self.allowed.append(p)

    def capped(self, tool) -> str | None:
        kind = getattr(tool, "kind", "write")
        if self.calls >= self.tool_calls:
            return f"Not run: the tool-call budget of this turn ({self.tool_calls}) is spent. Finish now."
        if kind == "write" and getattr(tool, "name", "") != "todo_write" and (self.wrote >= self.writes):
            return f"Not run: the change budget of this turn ({self.writes} versions) is spent. Finish now."
        if kind == "exec" and self.ran >= self.execs:
            return f"Not run: the run budget of this turn ({self.execs} commands) is spent. Finish now."
        return None

    def charge(self, tool) -> None:
        kind = getattr(tool, "kind", "write")
        self.calls += 1
        if kind == "write" and getattr(tool, "name", "") != "todo_write":
            self.wrote += 1
        elif kind == "exec":
            self.ran += 1


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


_NOISE = re.compile(
    "0x[0-9a-f]+|\\b\\d{1,2}:\\d{2}(?::\\d{2})?\\b|\\d+(?:\\.\\d+)?\\s*(?:ms|s|sec|secs|seconds|m|min)\\b|(?<=line )\\d+|:\\d+(?::\\d+)?\\b|\\(\\d+(?:\\.\\d+)?s\\)|\\bpid \\d+|(?<=duration_ms)[\\s:=]*\\d+(?:\\.\\d+)?|(?<=duration)[\\s:=]+\\d+(?:\\.\\d+)?"
)


def error_signature(text: str, command: str = "") -> str:
    lines = [ln.strip() for ln in str(text or "").split("\n") if ln.strip()]
    tail = "\n".join(lines[-12:])
    return _digest(" ".join(str(command or "").split()) + "\n" + _NOISE.sub("#", tail.lower()))


_FAILED_CHECK = re.compile(
    "^(?:not ok\\s+\\d+\\s*-\\s*|FAILED\\s+|FAIL(?:ED)?[: ]\\s*|✖\\s+)(.+)", re.IGNORECASE
)


_GO_FAILURE = re.compile(r"--- FAIL: (Test[\w./#-]{1,384}) \([0-9]+(?:\.[0-9]+)?s\)")
_GO_COLOR = re.compile(r"\x1b\[[0-9;:]{0,64}m")


def go_failure_id(*streams: str) -> str:
    """Compare exact Go test identities, including case, across sanitized captures."""
    names = set()
    for stream in streams:
        if "--- FAIL:" not in stream:
            continue
        for line in stream[:524288].splitlines():
            if len(line) <= 512 and (match := _GO_FAILURE.fullmatch(_GO_COLOR.sub("", line).strip())):
                names.add(match[1])
    return _digest("\n".join(sorted(names))) if names else ""


def failed_checks(out: str, err: str) -> str:
    names = set()
    if go_id := go_failure_id(out, err):
        names.add("go:" + go_id)
    for stream in (out, err):
        for line in stream[:65536].splitlines():
            match = _FAILED_CHECK.match(line.strip()[:500])
            if match:
                name = match[1].split(" # time=")[0]
                names.add(_NOISE.sub("#", name.lower()))
    return _digest("\n".join(sorted(names))) if names else ""


def _failure_digest(receipt):
    evidence = [
        receipt.get("exit"),
        bool(receipt.get("timed_out")),
        receipt.get("failed_checks"),
        error_signature(receipt.get("error") or ""),
    ]
    return _digest(json.dumps(evidence))


def command_failure_count(errors: dict, receipt: dict, args: dict) -> int:
    command, directory = (str(args.get("command") or "").strip(), args.get("directory") or "")
    if (
        args.get("background")
        or not command
        or receipt.get("complete") is not True
        or (receipt.get("command") != command)
        or ((receipt.get("directory") or "") != directory)
    ):
        return 0
    scope = _digest(json.dumps([directory, command])) + ":"
    if receipt.get("ok"):
        if not receipt.get("unverified") and (not receipt.get("suite_issue")):
            for key in list(errors):
                if key.startswith(scope):
                    del errors[key]
        return 0
    key = scope + _failure_digest(receipt)
    errors[key] = errors.get(key, 0) + 1
    return errors[key]


EXIT_ONE = {
    "grep": "no match",
    "egrep": "no match",
    "fgrep": "no match",
    "rg": "no match",
    "git grep": "no match",
    "diff": "the files differ",
    "git diff": "the files differ",
    "cmp": "the files differ",
    "test": "the condition is false",
    "[": "the condition is false",
}
_QUOTED = re.compile("'[^']*'|\\\"(?:[^\\\"\\\\]|\\\\.)*\\\"")


def exit_one_answer(command: object) -> str | None:
    raw = str(command or "").strip()
    if not raw or _COMPOUND.search(_QUOTED.sub("''", raw)):
        return None
    words = raw.split()
    two = " ".join(words[:2])
    return EXIT_ONE.get(two) or EXIT_ONE.get(words[0])


def _call_key(name: str, args: dict) -> str:
    return name + ":" + _digest(json.dumps(args, sort_keys=True, ensure_ascii=False, default=str))


def _git_observation(command):
    """Classify literal review requests for the repeat key, never for execution.

    The worktree digest excludes Git metadata. A staged path can change
    without editing the file, but staging alone must not refresh HEAD reads.
    """
    if (not isinstance(command, str) or not command.startswith("git")
            or len(command) > 1024 or not re.fullmatch(r"[a-zA-Z0-9_./= \t-]+", command)):
        return None
    words = command.split()
    if words == ["git", "rev-parse", "HEAD"]:
        return "git_tip_epoch"
    if len(words) < 2 or words[0] != "git" or words[1] not in ("status", "diff"):
        return None
    opts = words[2:]
    if "--" in opts:
        at = opts.index("--")
        paths, opts = opts[at + 1:], opts[:at]
        if not 1 <= len(paths) <= 16 or any(
            len(p) > 256 or any(not re.fullmatch("[a-zA-Z0-9_][a-zA-Z0-9_.-]*", part)
                                 for part in p.split("/")) for p in paths
        ):
            return None
    if words[1] == "status":
        formats = {"-s", "-sb", "-bs", "--short", "--porcelain", "--porcelain=v1", "--porcelain=v2"}
        modifiers = {"-b", "--branch"}
    else:
        formats = {"--stat", "--numstat", "--shortstat", "--name-only", "--name-status", "--check"}
        modifiers = {"--staged", "--cached", "HEAD"}
    flags = set(opts)
    if (len(flags) != len(opts) or flags - formats - modifiers
            or len(flags & formats) > 1 or len(flags & modifiers) > 1):
        return None
    return "git_tip_epoch" if "HEAD" in flags else "git_review_epoch"


def _clean_git_read(receipt, args, head):
    return bool(
        head and receipt and receipt.get("head") == head and not args.get("background")
        and args.get("directory") in (None, "", ".") and receipt.get("directory") in (None, "", ".")
        and receipt.get("command") == args.get("command")
        and _git_observation(args.get("command")) == "git_review_epoch"
        and receipt.get("ok") is True and receipt.get("complete") is True
        and type(receipt.get("exit")) is int and receipt["exit"] == 0
        and not any(receipt.get(k) for k in ("timed_out", "background", "error", "capture_incomplete",
                                             "suite_issue", "changed_during_run", "truncated", "clipped",
                                             "omitted", "unverified", "failed_checks"))
    )


def _stale_review_note(project, mem, inspect, lang):
    """Two identical Git inspections. Give advice only on verified, unstaged local work."""
    head = project.get("head")
    files = mem.get("files")
    checks = (project.get("check_evidence") or {}).values()
    if (not head or not files or (project.get("made") or [None])[-1] != head or not callable(inspect)
            or any(project.get(k) for k in ("save_error", "save_uncertain", "external_revision_seen",
                                             "check_overflow", "script_diagnostic"))
            or any(mem.get(k) for k in ("steer_seen", "steer_pending", "partial", "resuming_empty",
                                        "delivered_at_limit", "asset_recovery", "read_retry_only",
                                        "finish_review", "delivery_review", "gates", "reserved_suite"))
            or not checks or any(not r.get("head") or r["head"] == head or r.get("status") != "ok"
                                 or r.get("confirmed_summary") is not True
                                 or any(r.get(k) for k in ("regression", "assertion_failed", "no_replay",
                                                           "partial_output", "needs_summary", "baseline",
                                                           "required_passes", "pytest_coverage")) for r in checks)
            or inspect(head, tuple(files)) is not True or project.get("head") != head):
        return ""
    intro = ("Deux inspections Git identiques. Les modifications restent à valider. "
             if lang == "fr" else "Two identical Git inspections. The changes remain uncommitted. ")
    return intro + work_evidence.next_check(project, head, lang)


def _repeat_risk_note(project, mem, failure, inspect, lang):
    """Prioritize a twice-failed selection over a different, later green check."""
    head = project.get("head")
    last = project.get("last_run") or {}
    checks = project.get("check_evidence") or {}
    label = work_evidence.check_label(failure, lang)
    cmd = last.get("command")
    if (not head or not label or not callable(inspect) or not mem.get("files")
            or (project.get("made") or [None])[-1] != head or head == failure.get("head")
            or not failure.get("head") or failure.get("status") != "failed"
            or failure.get("assertion_failed") is not True or failure.get("partial_output")
            or not any(r is failure for r in checks.values())
            or any(r.get("head") == head and r.get("status") != "ok" for r in checks.values())
            or any(project.get(k) for k in ("check_overflow", "script_diagnostic", "external_revision_seen",
                                             "save_error", "save_uncertain"))
            or any(mem.get(k) for k in ("steer_seen", "steer_pending", "partial", "resuming_empty", "cuts",
                                        "delivery_review", "finish_review", "delivered_at_limit",
                                        "asset_recovery", "read_retry_only", "reserved_suite", "gates"))
            or not isinstance(cmd, str) or not 1 <= len(cmd) <= 1024 or last.get("directory")
            or last.get("head") != head or last.get("ok") is not True or last.get("complete") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0
            or any(last.get(k) for k in ("timed_out", "unverified", "background", "error", "capture_incomplete",
                                         "changed_during_run", "truncated", "clipped", "omitted", "checked_tail",
                                         "empty_suite", "suite_issue", "failed_checks"))):
        return ""
    row = checks.get(hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]) or {}
    if (row.get("head") != head or row.get("status") != "ok" or row.get("confirmed_summary") is not True
            or inspect(head, tuple(mem["files"])) is not True or project.get("head") != head):
        return ""
    if lang == "fr":
        return (f"{label} a échoué deux fois avant cette sauvegarde. Un autre contrôle a réussi. "
                "Un nouvel échec identique peut arrêter ce tour. Compare le cas en échec aux modifications "
                "non commitées. Isole la cause et conserve le test initial. Vérifie la correction avant "
                "le commit demandé. Signale tout blocage.")
    return (f"{label} failed twice before this save. A different check passed. "
            "Another identical failure can stop this turn. Compare the failing case with the "
            "uncommitted diff. Isolate the cause and preserve the original test. Verify the fix "
            "before the requested commit. Report any blocker.")


def _revised_failure_note(project, mem, before, current, inspect, lang):
    """Keep the failed check open. Only a fresh, local Git snapshot qualifies."""
    head = project.get("head")
    checks = project.get("check_evidence") or {}
    files = tuple(mem.get("files") or ())
    if (not head or not files or not callable(inspect) or not before or not current
            or (project.get("made") or [None])[-1] != head
            or not before.get("head") or before["head"] == head or current.get("head") != head
            or not work_evidence.check_label(before, lang)
            or not work_evidence.check_label(current, lang)
            or before["check_number"] != current.get("check_number")
            or any(r.get("status") != "failed" or r.get("assertion_failed") is not True
                   or r.get("partial_output") or r.get("no_replay") for r in (before, current))
            or not any(r is current for r in checks.values())
            or any(r is not current and r.get("head") == head and r.get("status") != "ok"
                   for r in checks.values())
            or any(project.get(k) for k in ("check_overflow", "script_diagnostic", "external_revision_seen",
                                             "save_error", "save_uncertain"))
            or any(mem.get(k) for k in ("revised_check_recovery", "steer_seen", "steer_pending", "partial",
                                        "resuming_empty", "cuts", "delivery_review", "finish_review",
                                        "delivered_at_limit", "asset_recovery", "read_retry_only",
                                        "reserved_suite", "gates"))
            or inspect(head, files) is not True or project.get("head") != head):
        return ""
    if lang == "fr":
        return ("Le même test échoue après la réécriture. Compare le diff à l’assertion. "
                "Corrige la cause en conservant le test, puis vérifie la correction. "
                "Si tu ne peux pas progresser, indique le blocage.")
    return ("The same check failed on the revised file. Compare the diff to the assertion. "
            "Fix the cause, keep the test intact and verify the change. "
            "If you cannot make progress, report the blocker.")


def _effect_key(name: str, args: dict) -> str:
    if name == "project_run":
        args = {"command": str(args.get("command") or "").strip(), "directory": args.get("directory") or ""}
    elif name.startswith("project_"):
        args = {k: v for k, v in args.items() if k != "message"}
    return _call_key(name, args)


def _after_change(effects: dict, args: dict) -> dict:
    path = args.get("path")
    if not path:
        return {}
    target = _digest(path)
    return {key: previous for key, previous in effects.items() if previous and previous != target}


_TMP_PRINTF = re.compile(
    "printf[ \\t]+(['\"])%s(?:\\\\n|\\n)?\\1(?:[ \\t]+(?:'[^']*'|\"[^\"$\\x60\\\\]*\"|[\\w.%+-]+))+[ \\t]*>[ \\t]*(?P<file>/tmp/[\\w.-]+)(?:[ \\t]*&&[ \\t]*cat[ \\t]+(?P=file))?"
)


def _successful_probe(last: dict) -> bool:
    return bool(
        last.get("complete")
        and last.get("ok")
        and (last.get("exit") == 0)
        and (not last.get("timed_out"))
        and (not last.get("unverified"))
        and _TMP_PRINTF.fullmatch(str(last.get("command") or ""))
    )


_REWRITE = "This exact change was not applied again. The project is unchanged. Use project_edit with a different, unique excerpt from the current file. If the page needs rebuilding, use project_write with the complete corrected file, preserve existing features and linked files, then check the result."


def _read_first(args: dict) -> int:
    return _int(args.get("from_line")) or _int(args.get("start")) or 1


def _target(name: str, args: dict) -> str:
    if name in ("todo_write", "check_page") and args:
        body = args.get("todos") if name == "todo_write" else args
        digest = hashlib.sha256(
            json.dumps(body, sort_keys=True, ensure_ascii=False, default=str).encode()
        ).hexdigest()
        return f"{name}:{digest[:16]}"
    for k in ("path", "command", "text", "from", "since"):
        if args.get(k):
            span = ""
            if k == "path" and name == "project_read" and (args.get("to_line") is not None):
                span = f":{_read_first(args)}-{args['to_line']}"
            elif k == "path" and name == "project_read" and ("start" in args) and ("from_line" not in args):
                start = _read_first(args)
                span = f":{start}-" if start != 1 else ""
            elif k == "path" and (args.get("from_line") is not None or args.get("to_line") is not None):
                span = f":{args.get('from_line') or ''}-{args.get('to_line') or ''}"
            return f"{name}:{args[k]}{span}"
    return name


FULL_AT = 0.85
OUT_SHARE = 0.25
OUT_FLOOR = 2048
OUT_MIN = 512
MARGIN = 256
UNMEASURED = 1.1
CPT = 3.0
MICRO_KEEP = (5, 2)
MICRO_MIN = 240
ARG_MIN = 200
STEP_KEEP = 2
HANDOFF_TOKENS = 1200
HANDOFF_FAILS = 2
HANDOFF_TAIL = 0.3
HANDOFF_REUSE = 2
REQUEST_KEEP = 0.3
RESULT_SHARE = 0.2
RESULT_FLOOR = 16800
PARALLEL_MAX = 6
CLEARED = "[old result cleared to save room: call the tool again if you still need it]"
STUB_OPEN = "[cleared by Bird: "
WRITE_STUB = STUB_OPEN + "{path}, {n} lines were written here. Read the file again if you need its text]"
EDIT_STUB = STUB_OPEN + "{n} characters of this edit. Read the file again if you need its text]"
STUB_REFUSED = "Error: a shortened history entry is not a file's content. No write occurred. The tool works. For a new page, write a small, working HTML document now, with real markup in content. Put long scripts and styles in separate files. For an existing file use project_read first. A README or a shell probe will not create the requested application."
REQUEST_CUT = "\n[the project's overview given here was cleared to save room: list the files with project_files, read them with project_read]"
HANDOFF_ASK = {
    "fr": "Le contexte est presque plein : le harnais va effacer les échanges ci-dessus et te rendre seulement la demande, les messages de l'utilisateur et le résumé que tu écris maintenant. Sans appeler d'outil, écris ce résumé de passation pour toi-même, en 400 mots au plus, avec ces rubriques :\n1. Décisions prises et pourquoi (structure, noms, choix techniques, ce que l'utilisateur a précisé).\n2. Fichiers : chaque fichier créé ou modifié, ce qu'il contient maintenant, ce qui lui manque.\n3. Vérifications : les commandes lancées et leur résultat exact ; ce qui échoue encore et pourquoi. Ce qui a été écrit mais jamais vérifié se note « non vérifié ».\n4. Reste à faire, dans l'ordre, avec la prochaine action précise (quel outil, quel fichier).\nDes faits seulement, tirés des résultats ci-dessus ; rien d'inventé.",
    "en": "The context is almost full: the harness will clear the exchanges above and give you back only the request, the user's messages and the summary you write now. Without calling any tool, write this handoff summary for yourself, in 400 words at most, under these headings:\n1. Decisions made and why (structure, names, technical choices, what the user specified).\n2. Files: each file created or changed, what it holds now, what it still lacks.\n3. Checks: the commands run and their exact result; what still fails and why. What was written but never checked is marked « not verified ».\n4. What is left, in order, with the precise next action (which tool, which file).\nFacts only, taken from the results above; nothing invented.",
}
HANDOFF_NOTE = {
    "fr": "Contexte compacté : les échanges précédents de ce tour ont été effacés pour faire de la place. La demande de l'utilisateur reste ci-dessus, mot pour mot. Les contenus de fichiers et les sorties vus avant ne sont plus affichés : relis un fichier (project_read) avant de t'appuyer sur son texte.\n{summary}État tenu par le harnais (exact, à cet instant) :\n{state}\nReprends le travail là où il en est : ne refais pas ce qui est fait.",
    "en": "Context compacted: the earlier exchanges of this turn were cleared to make room. The user's request stays above, word for word. The file contents and outputs seen before are no longer shown: read a file again (project_read) before you rely on its text.\n{summary}State kept by the harness (exact, right now):\n{state}\nCarry on from where the work stands: do not redo what is done.",
}
HANDOFF_SOURCE = {
    "fr": "Le résumé de l’assistant peut être erroné. Respecte la demande d'origine.\n",
    "en": "The assistant summary above may be mistaken. Follow the original request.\n",
}
HANDOFF_NONE = {
    "fr": "(Pas de résumé : appuie-toi sur l'état ci-dessous et relis les fichiers.)\n",
    "en": "(No summary: rely on the state below and read the files again.)\n",
}


def _handoff_messages(summary, lang, state):
    memo = [{"role": "assistant", "content": summary}] if summary else []
    notice = HANDOFF_SOURCE[lang] if summary else HANDOFF_NONE[lang]
    note = HANDOFF_NOTE[lang].format(summary=notice, state=state)
    return [*memo, {"role": "user", "content": harness_note(note)}]


CUT_WRITE = 'Not executed: your reply reached the output limit ({tokens} tokens) inside this {tool} call{where}, so the call is incomplete and nothing was written. Do NOT send the same long content again. Write the file in parts: first project_write with a first real part (real content, under {lines} lines, never a marker), then add each part with project_edit, or with project_write and "append": true.'
CUT_CALL = "Not executed: your reply reached the output limit ({tokens} tokens) inside this {tool} call, so the call is incomplete. Send it again, shorter (one call, short arguments)."
CUT_NOTE = {
    "fr": "Ta réponse a atteint la limite de sortie ({tokens} jetons) au milieu d'un appel d'outil : rien n'a été exécuté. Refais l'appel en plus court (un fichier long s'écrit en parties : une première partie réelle, puis project_edit ou project_write avec append).",
    "en": "Your reply reached the output limit ({tokens} tokens) in the middle of a tool call: nothing was executed. Make the call again, shorter (a long file is written in parts: a first real part, then project_edit or project_write with append).",
}
CONTINUE = {
    "fr": "Ta réponse a été coupée par la limite de sortie. Reprends exactement où elle s'arrête : pas d'excuse, pas de rappel, pas de répétition de ce qui est déjà écrit.",
    "en": "Your answer was cut by the output limit. Resume exactly where it stops: no apology, no recap, no repetition of what is already written.",
}
CONTINUE_MAX = 2
OVERLAP_SCAN = 600
OVERLAP_MIN = 12
_CALL_OPEN = re.compile("<tool_call>|<function(?:=|\\s+name=)")
_CALL_END = re.compile("</function[^>]*>|</tool_call>")
_CALL_NAME = re.compile("<function(?:=|\\s+name=)\\s*[\\\"']?([\\w.\\-]+)")
_CALL_PATH = re.compile(
    '<parameter(?:=|\\s+name=)\\s*[\\"\']?path[\\"\']?\\s*>\\s*([^\\n<]{1,300})|\\"path\\"\\s*:\\s*\\"([^\\"]{1,300})\\"'
)


def cut_call(text: str) -> dict | None:
    last = max((m.end() for m in _CALL_END.finditer(text)), default=0)
    for m in _CALL_OPEN.finditer(text, last):
        line = text[text.rfind("\n", 0, m.start()) + 1 : m.start()]
        if line.replace("```", "").count("`") % 2 == 1:
            continue
        rest = text[m.start() :]
        name, path = (_CALL_NAME.search(rest), _CALL_PATH.search(rest))
        return {
            "at": m.start(),
            "name": name.group(1) if name else "",
            "path": (path.group(1) or path.group(2) or "").strip() if path else "",
        }
    return None


def join_cut(head: str, more: str) -> str:
    head, more = (head.rstrip(), more.lstrip())
    if not head or not more:
        return head or more
    end = head[-OVERLAP_SCAN:]
    for n in range(min(len(end), len(more)), OVERLAP_MIN - 1, -1):
        if more.startswith(end[-n:]):
            return head + more[n:]
    glue = "" if head.endswith(("\n", " ")) or more[:1] in ".,;:!?)»" else " "
    return head + glue + more


def clip(text: str, keep: int, rid: str = "") -> str:
    if len(text) <= keep:
        return text
    head = keep // 3
    tail = keep - head
    cut = len(text) - head - tail
    how = (
        f": read them with project_output {json.dumps({'id': rid, 'offset': head})}"
        if rid
        else ": narrow the call (a range, a glob, a limit) to see them"
    )
    return f"{text[:head]}\n[… {cut} characters cut here{how} …]\n{text[-tail:]}"


def _chars(messages: list[dict]) -> int:
    n = 0
    for m in messages:
        n += len(str(m.get("content") or "")) + len(str(m.get("reasoning_content") or ""))
        if m.get("tool_calls"):
            n += len(json.dumps(m["tool_calls"], ensure_ascii=False, default=str))
    return n


def _handoff_tail(rows: list[dict], limit: int) -> list[dict]:
    from birds.harness import guard

    count = len(rows[0].get("tool_calls") or [])
    results = rows[1 : 1 + count]
    if (
        not count
        or len(results) != count
        or any(m.get("role") != "tool" for m in results)
        or any(m.get("role") != "user" for m in rows[count + 1 :])
    ):
        return []
    if _chars(rows) <= limit:
        return rows
    call = {**rows[0], "reasoning_content": ""}
    notes = rows[1 + count :]
    if _chars([call, *results, *notes]) <= limit:
        return [call, *results, *notes]
    share = (limit - _chars([call, *notes])) // count
    if share < 512 or any(not isinstance(m.get("content"), str) for m in results):
        return []
    excerpts = [{**m, "content": guard.truncate_both(m["content"], share)} for m in results]
    return [call, *excerpts, *notes]


def _first_line(text: str) -> str:
    lines = [ln for ln in text.split("\n")[:3] if ln.strip()]
    pick = (
        lines[1]
        if len(lines) > 1 and len(lines[1]) <= 160
        else lines[0]
        if lines and len(lines[0]) <= 160
        else ""
    )
    return pick + "\n" if pick else ""


def _abbreviated(name, args):
    if not isinstance(args, dict):
        return False
    if name == "project_write":
        return str(args.get("content") or "").lstrip().startswith(STUB_OPEN)
    if name != "project_edit":
        return False
    edits = args.get("edits")
    return any(

            str(edit.get(k) or "").lstrip().startswith(STUB_OPEN)
            for edit in (edits if isinstance(edits, list) else [args])
            if isinstance(edit, dict)
            for k in ("old", "new", "search", "replace")

    )


def _history_view(messages):
    from birds.harness import guard

    view = []
    i = 0
    while i < len(messages):
        row = messages[i]
        i += 1
        calls = row.get("tool_calls") if row.get("role") == "assistant" else None
        if not calls or not isinstance(row.get("content", ""), str):
            view.append(row)
            continue
        fold = []
        for pos, call in enumerate(calls):
            fn = call.get("function") or {}
            args = fn.get("arguments")
            if _abbreviated(fn.get("name"), args):
                fold.append(pos)
        if not fold:
            view.append(row)
            continue
        receipts = messages[i : i + len(calls)]
        if len(receipts) != len(calls) or any(
            (
                r.get("role") != "tool"
                or r.get("images")
                or (not isinstance(r.get("content"), str))
                or (r.get("tool_call_id") and r["tool_call_id"] != c.get("id"))
                for r, c in zip(receipts, calls, strict=True)
            )
        ):
            view.append(row)
            continue
        earlier = []
        for pos in fold:
            fn = calls[pos]["function"]
            path = fn["arguments"].get("path")
            if (
                not isinstance(path, str)
                or not re.fullmatch("[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,159}", path)
                or ".." in path.split("/")
                or (guard.redact(path) != path)
            ):
                path = "(file)"
            issue = re.search(
                "(?i)\\b(?:error|failed|refused|not run|no edits|erreur|échec)\\b",
                receipts[pos]["content"][:512],
            )
            kind = "edit" if fn["name"] == "project_edit" else "write"
            earlier.append(f"{kind} {path}" + (" (possible failure)" if issue else ""))
        note = (
            "[Earlier requests omitted: "
            + ", ".join(earlier)
            + ". Verify current files before relying on them.]"
        )
        item = {**row, "content": (row.get("content", "") + "\n" + note).strip()}
        left = [call for pos, call in enumerate(calls) if pos not in fold]
        if left:
            item["tool_calls"] = left
        else:
            item.pop("tool_calls")
        view.append(item)
        view.extend((r for pos, r in enumerate(receipts) if pos not in fold))
        i += len(calls)
    return view


_FOLD_WORD = "(?:[\\w.][\\w./-]*|'[\\w.][\\w./-]*'|\"[\\w.][\\w./-]*\")"
_FOLD_SEARCH = "(?:grep|rg)(?:[ \\t]+-(?:[nHFiEws]+|[ABC][0-9]{1,5})){0,4}[ \\t]+(?:[\\w.]+|'[\\w.][\\w. -]*'|\"[\\w.][\\w. -]*\")"
_FOLD_START = re.compile(
    "(?:cd[ \\t]+(?:[\\w./][\\w./-]*|'[\\w./][\\w./-]*'|\"[\\w./][\\w./-]*\")[ \\t]*&&[ \\t]*)?(?:(?:awk[ \\t]+'NR[ \\t]*>=[ \\t]*[1-9][0-9]{0,8}[ \\t]*&&[ \\t]*NR[ \\t]*<=[ \\t]*[1-9][0-9]{0,8}(?:[ \\t]*\\{[ \\t]*print(?:[ \\t]+(?:NR[ \\t]*,[ \\t]*)?\\$0)?[ \\t]*\\})?'|sed[ \\t]+-n[ \\t]+(?P<quote>['\"]?)[1-9][0-9]{0,8}(?:,[1-9][0-9]{0,8})?p(?P=quote))|"
    + _FOLD_SEARCH
    + ")[ \\t]+"
    + _FOLD_WORD,
    re.ASCII,
)
_FOLD_FILTER = re.compile(_FOLD_SEARCH + "|(?:head|tail)[ \\t]+-(?:n[ \\t]*)?[1-9][0-9]{0,8}", re.ASCII)


def _cleared_shell_view(command, directory):
    if (
        len(command) > 1024
        or len(directory) > 512
        or ".." in command
        or (".." in directory)
        or (not re.fullmatch("[\\w./-]*", directory, re.ASCII))
        or (command.count("|") > 2)
    ):
        return False
    start, *filters = (part.strip(" \t") for part in command.split("|"))
    return bool(_FOLD_START.fullmatch(start) and all(_FOLD_FILTER.fullmatch(f) for f in filters))


def _fold_inspections(rows, reminders=None):

    def cleared_pair(i):
        req, res = (rows[i], rows[i + 1])
        calls = req.get("tool_calls")
        if (
            req.get("role") != "assistant"
            or req.get("content")
            or req.get("images")
            or (not isinstance(calls, list))
            or (len(calls) != 1)
            or (res.get("role") != "tool")
            or (not isinstance(calls[0], dict))
            or res.get("images")
            or (res.get("tool_call_id") and res["tool_call_id"] != calls[0].get("id"))
        ):
            return False
        fn = calls[0].get("function") or {}
        if not isinstance(fn, dict):
            return False
        a = fn.get("arguments")
        if not isinstance(a, dict) or a.get("background"):
            return False
        if fn.get("name") == "project_read":
            path = a.get("path")
            first = a.get("start", 1)
            last = a.get("to_line")
            if (
                set(a) - {"path", "start", "to_line"}
                or not isinstance(path, str)
                or (not re.fullmatch("[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,199}", path))
                or set(path.split("/")).intersection({"", ".", "..", ".git"})
                or (type(first) is not int)
                or (type(last) is not int)
                or (not 1 <= first <= last <= 1000000)
                or (last - first >= work_evidence.MAX_NATIVE_ROWS)
                or req.get("reasoning_content")
                or (not isinstance(res.get("content"), str))
            ):
                return False
            total, sep, marker = res["content"].partition("\n")
            if not sep or marker != CLEARED or (not re.fullmatch("Total lines: [1-9]\\d{0,6}", total)):
                return False
            if last > int(total[13:]):
                return False
            return path
        if fn.get("name") != "project_run" or res.get("content") != "exit 0\n" + CLEARED:
            return False
        command, directory = (a.get("command"), a.get("directory", ""))
        if (
            not isinstance(command, str)
            or not isinstance(directory, str)
            or set(a) - {"command", "directory", "timeout", "background"}
            or req.get("reasoning_content")
            or res.get("error")
            or res.get("flags")
        ):
            return False
        return _cleared_shell_view(command, directory) or bool(work_evidence.literal_source(command, directory))

    out = []
    i = 0
    end = len(rows) - 5
    eligible, seen = (set(), set())
    repeated, newer = (set(), set())
    j = end - 1
    while j >= 0:
        entry = cleared_pair(j)
        if entry is True and reminders and (j >= 3) and (rows[j - 1].get("role") == "user"):
            row = rows[j - 1]
            mark = reminders.get(id(row))
            if (
                mark
                and mark[0] is row
                and (row == {"role": "user", "content": mark[1]})
                and (cleared_pair(j - 3) is True)
            ):
                if mark[1] in newer:
                    repeated.add(j - 1)
                newer.add(mark[1])
                eligible.add(j)
                seen.clear()
                j -= 3
                continue
        if entry is not True:
            newer.clear()
        if not entry:
            seen.clear()
            j -= 1
            continue
        if entry is True or entry in seen:
            eligible.add(j)
        elif isinstance(entry, str):
            seen.add(entry)
        j -= 2
    while i < end:
        start = i
        count = 0
        while i in eligible or i in repeated:
            if i in repeated:
                i += 1
            else:
                i += 2
                count += 1
        if count >= 3:
            out.append(
                {
                    "role": "assistant",
                    "content": f"[{count} earlier source inspections omitted. No test or change inferred.]",
                }
            )
        elif i > start:
            out.extend(rows[start:i])
        else:
            out.append(rows[i])
            i += 1
    out.extend(rows[i:])
    return out


_READ_INDEX = (
    "[Earlier project_read requests, with reported total lines. File contents cleared. Reopen as needed.]\n"
)


def _index_cleared_reads(rows):
    import json

    from birds.harness import guard

    def eligible(msg, receipt):
        if (
            msg.get("role") != "assistant"
            or msg.get("content")
            or msg.get("reasoning_content")
            or msg.get("images")
            or (receipt.get("role") != "tool")
            or receipt.get("images")
            or receipt.get("error")
            or receipt.get("unverified")
            or (not isinstance(receipt.get("content"), str))
        ):
            return None
        calls = msg.get("tool_calls")
        if not isinstance(calls, list) or len(calls) != 1 or (not isinstance(calls[0], dict)):
            return None
        call = calls[0]
        if receipt.get("tool_call_id") and receipt["tool_call_id"] != call.get("id"):
            return None
        f = call.get("function")
        if not isinstance(f, dict) or f.get("name") != "project_read":
            return None
        a = f.get("arguments")
        body = receipt["content"]
        if not isinstance(a, dict) or set(a) != {"path"} or len(body) > 140:
            return None
        count, sep, note = body.partition("\n")
        if not sep or note != CLEARED or (not re.fullmatch("Total lines: [1-9][0-9]{0,5}", count)):
            return None
        path = a["path"]
        if (
            not isinstance(path, str)
            or not re.fullmatch("[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,127}", path)
            or any(not part or part.startswith(".") for part in path.split("/"))
            or (guard.redact(path) != path)
            or guard.scan_injection(path)
        ):
            return None
        return [path, int(count[13:])]

    out = []
    i = 0
    stop = len(rows) - 6
    while i + 15 < stop:
        group = []
        while len(group) < 8 and (entry := eligible(rows[i], rows[i + 1])):
            group.append(entry)
            i += 2
        if len(group) == 8:
            out.append({"role": "assistant", "content": _READ_INDEX + json.dumps(group, separators=(",", ":"))})
        else:
            out.extend(rows[i - len(group) * 2 : i + 1])
            i += 1
    out.extend(rows[i:])
    return out


def _model_view(messages):
    view = []
    for msg in messages:
        calls = msg.get("tool_calls") if msg.get("role") == "assistant" else None
        clean = None
        for i, call in enumerate(calls or []):
            fn = call.get("function") or {}
            args = fn.get("arguments")
            if not _abbreviated(fn.get("name"), args):
                continue
            if clean is None:
                clean = list(calls)
            metadata = {k: args[k] for k in ("path", "message", "append") if k in args}
            clean[i] = {**call, "function": {**fn, "arguments": metadata}}
        view.append({**msg, "tool_calls": clean} if clean is not None else msg)
    return view


def _older_diagnostic(messages: list[dict], i: int, content: str) -> str:
    marker = "\n[diagnostic excerpt]\n"
    if i < 1 or content.count(marker) != 1:
        return ""
    previous = messages[i - 1]
    calls = previous.get("tool_calls") or []
    if (
        previous.get("role") != "assistant"
        or len(calls) != 1
        or (calls[0].get("function") or {}).get("name") != "project_run"
    ):
        return ""
    from birds.harness import guard

    envelope, _, body = content.partition("\n")
    status = body.partition("\n")[0]
    if envelope not in guard.UNTRUSTED_NOTE.values() or not re.fullmatch(
        "exit -?[1-9][0-9]{0,4}(?: \\(timeout\\))?", status
    ):
        return ""
    before, _, after = body.partition(marker)
    excerpt, end, _ = after.partition("\n[... end excerpt ...]\n")
    if (
        not re.fullmatch("\\[\\.\\.\\. [0-9]+ bytes omitted \\.\\.\\.\\]", before.rpartition("\n")[2])
        or not end
        or (not 0 < len(excerpt) <= 800)
        or (excerpt.count("\n") > 2)
        or guard.scan_injection(content)
    ):
        return ""
    excerpt = unforge(guard.defang(guard.redact(excerpt)))
    short = f"{envelope}\n{status}\n[Earlier failed command, selected output only]\n{excerpt}"
    return short if len(short) < min(960, len(content)) else ""


def intact_history_budget(window, max_output):
    """Retain the prefix while it fits in 80% of estimated input capacity.

    This controls early pruning only. Recovery, over(), handoff and room_for()
    can always shrink the request. Do not treat the minimum as extra capacity.
    """
    capacity = max(0, window - max_output - MARGIN)
    return max(EARLY_COMPACT_TOKENS, capacity * 4 // 5)


def open_failures(project, observations):
    """Live tool results for unresolved, current checks. No transcript matching."""
    head = project.get("head")
    if not head:
        return ()
    open_rows = {id(r) for r in (project.get("check_evidence") or {}).values()
                 if r.get("head") == head and r.get("status") == "failed"}
    return tuple(msg for row, msg in reversed(observations) if id(row) in open_rows)[:2]


def microcompact(
    messages: list[dict],
    turn_at: int,
    keep: int = MICRO_KEEP[0],
    steps: int = STEP_KEEP,
    *,
    early: bool = False,
    retain_reads: bool = False,
    read_context=None,
    failed_results=(),
) -> bool:
    changed = False
    results = [i for i, m in enumerate(messages) if i > turn_at and m.get("role") == "tool"]
    acts = [i for i, m in enumerate(messages) if i > turn_at and m.get("role") == "assistant"]
    if acts:
        keep = max(keep, len(messages[acts[-1]].get("tool_calls") or []))
    protected = set()
    if early:
        # Short messages and the fresh tail already survive without protection.
        # Neither an idle notice nor a fresh error should cost an older failure its slot.
        eligible = results[:max(0, len(results) - keep)]
        # Spend the same two diagnostic slots on confirmed open checks first.
        # Tool text, including a pasted label, can never select a retained row.
        for item in failed_results:
            if len(protected) >= 2:
                break
            for i in reversed(eligible):
                if messages[i] is item:
                    c = str(item.get("content") or "")
                    if MICRO_MIN < len(c) <= 1800 and not c.endswith(CLEARED):
                        protected.add(i)
                    break
        for i in reversed(eligible):
            if len(protected) >= 2:
                break
            c = str(messages[i].get("content") or "")
            if len(c) <= MICRO_MIN or c.endswith(CLEARED):
                continue
            diagnostic = c[:500] + "\n" + c[-500:]
            if not re.search(
                "(?i)\\b(?:error:|failed\\b|failure:|exception:|traceback\\b|erreur\\b|échec\\b|incomplete\\b)",
                diagnostic,
            ):
                if not (brief := _older_diagnostic(messages, i, c)):
                    continue
                messages[i]["content"] = brief
                changed = True
            protected.add(i)
    if early and (retain_reads or read_context):
        excerpts = {}
        anchors = set()
        if retain_reads:
            anchors = work_evidence.source_anchors(messages, turn_at, keep, excerpts=excerpts)
            for i, excerpt in excerpts.items():
                if i not in protected:
                    messages[i]["content"] = excerpt
                    changed = True
        if read_context and not excerpts:
            from birds.canvas import work_focus

            windows, current = read_context
            anchors.update(work_focus.disjoint_pages(messages, windows, current, turn_at, keep, anchors))
        protected.update(anchors)
    for i in results[: max(0, len(results) - keep)]:
        c = str(messages[i].get("content") or "")
        if i not in protected and len(c) > MICRO_MIN and (not c.endswith(CLEARED)):
            messages[i]["content"] = _first_line(c) + CLEARED
            changed = True
    for i in acts[: max(0, len(acts) - steps)]:
        m = messages[i]
        if m.get("reasoning_content"):
            m["reasoning_content"] = ""
            changed = True
        for call in m.get("tool_calls") or []:
            fn = call.get("function") or {}
            args = fn.get("arguments")
            if not isinstance(args, dict):
                continue
            path = str(args.get("path") or "?")
            content = args.get("content")
            if (
                fn.get("name") == "project_write"
                and isinstance(content, str)
                and (len(content) > ARG_MIN)
                and (not content.lstrip().startswith(STUB_OPEN))
            ):
                n = content.count("\n") + (0 if content.endswith("\n") else 1)
                args["content"] = WRITE_STUB.format(path=path, n=n)
                changed = True
            if fn.get("name") == "project_edit" and isinstance(args.get("edits"), list):
                for e in args["edits"]:
                    for k in ("old", "new"):
                        if isinstance(e, dict) and isinstance(e.get(k), str) and (len(e[k]) > ARG_MIN):
                            e[k] = EDIT_STUB.format(n=len(e[k]))
                            changed = True
    return changed


KNOWN_AS = {
    "grep": "project_search",
    "search": "project_search",
    "rg": "project_search",
    "find": "project_search",
    "glob": "project_files",
    "ls": "project_files",
    "list": "project_files",
    "tree": "project_files",
    "read": "project_read",
    "cat": "project_read",
    "view": "project_read",
    "open": "project_read",
    "write": "project_write",
    "create": "project_write",
    "edit": "project_edit",
    "replace": "project_edit",
    "patch": "project_edit",
    "bash": "project_run",
    "shell": "project_run",
    "run": "project_run",
    "exec": "project_run",
    "terminal": "project_run",
    "command": "project_run",
    "todo": "todo_write",
    "plan": "todo_write",
    "diff": "project_diff",
    "undo": "project_undo",
    "delete": "project_delete",
    "rm": "project_delete",
    "move": "project_move",
    "rename": "project_move",
    "mv": "project_move",
    "look": "check_page",
    "screenshot": "check_page",
    "browser": "check_page",
    "preview": "check_page",
}


def nearest_tools(name: str, offered) -> list[str]:
    names = sorted(offered)
    low = str(name or "").lower()
    words = [w for w in re.split("[^a-z]+", low) if w]
    first = [KNOWN_AS[w] for w in words if KNOWN_AS.get(w) in names]
    first += [n for n in names if low and (n.startswith(low) or low.startswith(n)) and (n not in first)]
    rest = [n for n in difflib.get_close_matches(low, names, n=6, cutoff=0.0) if n not in first]
    out: list[str] = []
    for n in [*first, *rest, *names]:
        if n not in out:
            out.append(n)
    return out[:3]


def example_of(tool, examples: dict | None) -> str:
    params = getattr(tool, "parameters", None) or {}
    props, required = (params.get("properties") or {}, list(params.get("required") or []))
    ex = (examples or {}).get(tool.name)
    if not isinstance(ex, dict):
        fill = {"string": "…", "integer": 1, "number": 1, "boolean": True, "array": [], "object": {}}
        ex = {k: fill.get((props.get(k) or {}).get("type"), "…") for k in required}
    need = ", ".join(f"{k} ({(props.get(k) or {}).get('type', 'any')})" for k in required)
    return f"\nA valid call: {tool.name} {json.dumps(ex, ensure_ascii=False)}" + (
        f"\nRequired arguments: {need}." if need else ""
    )


REPEAT_AT = (3, 5, 8)
REPEAT_NOTES = (
    "\n[Repeated call: this exact call ran {n} times on this same version of the project and gave this same result. Before calling it again, say in one sentence what new information you expect; otherwise use the result, or change something first (edit a file, another command).]",
    "\n[Repeated call, {n} times, same result. Choose one now: a different check that could prove you wrong, a change to the project, or your final answer saying what blocks you.]",
    "Error: not run. This exact call already ran {n} times on this same version of the project with the same result. Write your final answer now, in text only: what is done, what blocks you.",
)
REPEAT_RUN = "Error: not run again. This exact command already ran {n} times on this same version of the project and gave the same result{state}. Change something first (edit a file), run a different command, or use that result."
REDO_AT = (3, 5)
REDO_NOTE = "\n[This exact change was applied {n} times in this turn: another change of yours undoes it each time. You are alternating between two versions of {where}. Read the file as it is now (project_read), decide from the last check's result which version is right, and keep it.]"
REDO_REFUSED = "Error: not applied. This exact change was already applied {n} times in this turn and undone each time: you are alternating between two versions of {where}. Do not send this change or its opposite again. Read the file as it is now (project_read); if the check still fails, the cause is elsewhere: try a different fix, or write your final answer saying what blocks you."
FLIP_AT = (3, 4, 5)
FLIP_NOTE = "\n[The project is now exactly as it was {n} times before in this turn: your changes undo each other (A, B, A, B…). Stop alternating. Read the file as it is now, decide from the last check's result which version is right, keep it, and move on to something else.]"
FLIP_STOP = "\n[STOP: for the {n}th time the project is back in a state it already had in this turn. Do not send this change or its opposite again: the cause is elsewhere. Try a different fix, or write your final answer saying what blocks you. One more return to this state ends the turn.]"
RUNS_NOTE = "\n[{n} commands or page checks ran since your last change to a file. More of them will not change the result. Now either fix what they showed (project_edit), or write your final answer: what works, what was checked, what is left.]"
RUNS_REFUSED = "Error: not run. {n} commands or page checks already ran since your last change to a file. Change a file first (project_edit, project_write), or write your final answer now: what works, what was checked, what is left."
STEPS_LAST = 3
EXTEND_RECENT = 6
MIN_GENERATION_S = 20.0
MAX_GENERATION_STALLS = 2
MODEL_TIMEOUT = {
    "fr": "Le modèle n’a pas répondu à temps malgré une nouvelle tentative. Le travail reste inachevé.",
    "en": "The model timed out again after a retry. The work is incomplete.",
}
MODEL_DISCONNECTED = {
    "fr": "La connexion au modèle a échoué de nouveau. Le projet reste inachevé.",
    "en": "The connection to the model failed again. The project is incomplete.",
}
MODEL_UNCERTAIN = {
    "fr": "La connexion au modèle s’est interrompue. Pour éviter une double facturation, Bird n’a pas renvoyé la demande. Le travail reste inachevé.",
    "en": "The connection to the model was interrupted. Bird did not resend the request to avoid a duplicate charge. The work is incomplete.",
}
EMPTY_AFTER_WRITES = {
    "fr": "Le projet a avancé (fichiers écrits : {files}), mais la dernière étape du modèle est revenue vide. « Continuer » reprend là où le travail s’est arrêté.",
    "en": "The project moved forward (files written: {files}), but the model's last step came back empty. “Continue” picks up where the work stopped.",
}
SEGMENT_TOO_SHORT = {
    "fr": "Même après la reprise, il restait trop peu de temps pour interroger le modèle. Le travail reste inachevé.",
    "en": "Even after resuming, there was too little time left to call the model. The work is incomplete.",
}
STEPS_LEFT = {
    "fr": "Il te reste {n} étapes pour ce tour. Finis ce qui est commencé, vérifie, puis conclus. N'en parle pas à l'utilisateur, et ne déclare terminé que ce qui l'est.",
    "en": "You have {n} steps left in this turn. Finish what is started, check it, then conclude. Do not mention this to the user, and report as done only what is done.",
}
STEPS_EXTENDED = {
    "fr": "Tu as utilisé toutes les étapes prévues et le travail n'est pas terminé : {n} étapes de plus te sont accordées, pas davantage. Va à l'essentiel, vérifie, et conclus en disant ce qui reste.",
    "en": "You used all the planned steps and the work is not finished: you are granted {n} more steps, no more. Go to what matters, check it, and conclude by saying what is left.",
}
MALFORMED_MAX = 1
MALFORMED = {
    "fr": "Ton appel d'outil était mal formé et n'a pas pu être lu : rien n'a été exécuté. Renvoie-le, complet, avec le nom exact de l'outil et ses arguments.",
    "en": "Your tool call was malformed and could not be parsed: nothing ran. Send it again, whole, with the tool's exact name and its arguments.",
}


# Only schema-owned categories reach a retry. Never quote a rejected value,
# synthesize an edit or change the allowed actions.
_NATIVE_PROBLEM = {
    "read_cli": {
        "offset": "Omit offset and limit. Choose the inclusive first and last line numbers.",
        "range": "Use each bound once. Check start and to_line are positive and in ascending order.",
        "fields": "Remove unsupported parameters. For a first page send path alone.",
        "path": "Provide the nonempty relative path of one known file.",
    },
    "edit": {
        "shape": "At the top level send only path and edits. Put old and new inside an edits item.",
        "array": "Send edits as an array of 1 to 20 changes to the same file.",
        "keys": "Remove extra fields from each item. Only old, new and optionally line are supported.",
        "old": "A replacement needs a nonblank old string. Use exact text already observed in the file.",
        "new": "Supply new as a string, including an explicit empty string for a deletion.",
        "same": "An item repeats old unchanged. Omit that item and check whether any edit remains necessary.",
        "line": "An optional line must be a positive integer in the original file.",
    },
}


def _native_retry(issue, lang):
    if not isinstance(issue, dict):
        return MALFORMED[lang]
    kind, pos = (issue.get("kind"), issue.get("position"))
    problem = issue.get("problem")
    if lang == "en" and isinstance(problem, str):
        if kind == "mixed_actions" and problem == "inspection_group":
            return ("No action ran. This group exceeds the independent inspection subset. "
                    "Send one fresh operation alone and wait for its result.")
        if kind == "mixed_actions" and problem == "shell_group":
            return ("No action ran. Multiple project_run calls cannot share a turn. "
                    "Send just the next necessary command and wait for its result. "
                    "Group independent project_read calls separately.")
        if isinstance(kind, str) and type(pos) is int and 1 <= pos <= 99:
            detail = _NATIVE_PROBLEM.get(kind, {}).get(problem)
            if detail:
                name = "project_edit" if kind == "edit" else "project_read"
                return f"Call {pos} rejected. This batch did not run. For {name} use one fresh call. {detail}"
    if kind in ("read_cli", "read_hosted") and type(pos) is int and (1 <= pos <= 99):
        first = "start" if kind == "read_cli" else "from_line"
        return (
            f"Appel {pos} rejeté. Rien de ce lot n’a été exécuté. Pour project_read, envoie seulement path ou path avec {first} et to_line. Utilise des numéros de ligne entiers à partir de 1, bornes incluses, {first} ≤ to_line. Pas de décalage en octets."
            if lang == "fr"
            else f"Call {pos} rejected. This batch did not run. For project_read use only path or path with {first} and to_line. Both are positive integer line numbers starting at 1, inclusive, {first} <= to_line. Do not send byte offsets."
        )
    if kind == "commit":
        problem = issue.get("commit_problem")
        reasons = {
            "fields": ("Champs incorrects. Envoie seulement paths et message.",
                       "Wrong fields. Supply exactly paths and message."),
            "count": ("paths doit être un tableau de 1 à 16 chemins. Ne supprime aucun fichier pour contourner cette limite.",
                      "paths must be an array of 1 to 16 paths. Do not drop files to fit the limit."),
            "duplicate": ("Un chemin figure plusieurs fois. Vérifie la liste et cite chaque fichier une seule fois.",
                          "Duplicate path. Review the list and name each file exactly once."),
            "path": ("Chemin invalide. Vérifie les chemins relatifs exacts de 160 caractères maximum, sans point initial, espace ni joker. Ne devine aucun nom.",
                     "Invalid path. Check exact relative file names up to 160 characters, without leading dots, spaces or wildcards. Never guess a name."),
            "title": ("Titre invalide. Reformule message en une seule ligne de 1 à 100 caractères avec uniquement des lettres ASCII, chiffres et espaces, sans espace initial.",
                      "Invalid title. Rewrite message on one line with 1 to 100 ASCII letters, digits and spaces only, no leading space."),
        }
        if isinstance(problem, str) and problem in reasons:
            return (
                "Lot refusé avant exécution. " + reasons[problem][0] +
                " Vérifie les changements. Si tout est prêt, renvoie uniquement project_commit avec les fichiers explicitement sélectionnés."
                if lang == "fr"
                else "Batch rejected before execution. " + reasons[problem][1] +
                " Review the changes. If ready, send only project_commit with explicitly selected files."
            )
        return (
            "Aucune action exécutée. Pour project_commit, utilise paths avec 1 à 16 fichiers distincts "
            "déjà enregistrés par les outils d’édition, sans composant caché, et message avec un titre "
            "ASCII simple de 100 caractères maximum. Vérifie la sélection. Aucun ajout implicite."
            if lang == "fr"
            else "No action ran. For project_commit use paths with 1 to 16 distinct regular files saved "
            "by editing tools, no hidden components, and message with a short plain ASCII title of up "
            "to 100 characters. Check the selection. No implicit staging."
        )
    if kind == "overflow":
        return (
            "Le lot contient trop d’appels. Aucun n’a été exécuté. Envoie seulement la prochaine action nécessaire."
            if lang == "fr"
            else "Too many calls in one batch. None ran. Send only the next necessary action."
        )
    if kind == "edit" and type(pos) is int and (1 <= pos <= 99):
        return (
            f"Appel {pos} rejeté. Aucune action du lot exécutée. Pour project_edit, envoie seulement path et edits, une liste d’objets avec old (texte exact non vide) et new (texte différent). Au besoin, ajoute line dans cet objet, un entier positif. Commence par un changement."
            if lang == "fr"
            else f"Call {pos} rejected. Nothing in this batch ran. For project_edit send only path and edits, an array of objects with old (exact nonblank text) and new (different text). Optional line belongs inside the edit and must be a positive integer. Start with one change."
        )
    if kind == "mixed_actions":
        return (
            "Aucune action exécutée. Groupe les lectures project_read indépendantes avec au plus un git status --short. Envoie chaque autre action seule."
            if lang == "fr"
            else "No action ran. Group independent project_read calls with at most one git status --short. Send each other action in a separate turn."
        )
    if kind == "text_tool":
        return (
            "Le texte reçu ressemble à un appel d’outil incomplet. Aucune action exécutée. Pour agir, utilise un seul appel structuré. Pour expliquer, place l’exemple dans un bloc de code."
            if lang == "fr"
            else "The provider returned tool markup as text. No action ran. If the task requires an action, use one structured tool call. For documentation, put the example in a fenced code block."
        )
    if kind == "empty":
        return (
            "Le fournisseur a annoncé des appels sans en livrer. Rien n’a été exécuté pour ce lot. Envoie un seul appel court pour la prochaine action en attente."
            if lang == "fr"
            else "The provider announced tool calls but returned none. Nothing ran in this batch. Send one short call for the next pending action."
        )
    if type(pos) is not int or not 1 <= pos <= 99 or kind not in ("arguments", "schema"):
        return MALFORMED[lang]
    if kind == "arguments":
        detail = (
            "Utilise un objet JSON valide sans clé en double."
            if lang == "fr"
            else "Use a valid JSON argument object with unique keys."
        )
    else:
        missing = issue.get("missing")
        if missing in ("command", "path", "content", "edits"):
            detail = (
                f"Champ obligatoire manquant « {missing} »."
                if lang == "fr"
                else f"Required field '{missing}' is missing."
            )
        else:
            detail = (
                "Vérifie les champs et types du schéma."
                if lang == "fr"
                else "Check the fields and types in the tool schema."
            )
    return (
        f"Appel {pos} invalide. {detail} Rien n’a été exécuté pour ce lot. Corrige seulement les actions en attente."
        if lang == "fr"
        else f"Call {pos} rejected. {detail} Nothing ran in this batch. Correct only the pending actions."
    )


RESTORE_FILES = 2
RESTORE_SHARE = 0.05
RESTORED = {
    "fr": "Les derniers fichiers que tu as changés, relus à l'instant dans le projet (tu peux les modifier sans les relire) :",
    "en": "The files you changed last, read again from the project just now (you may edit them without reading them again):",
}
SAME_TOOL_ERROR = 3
STOP_RETRY = "\nSTOP: {tool} failed {n} times with this same error. Do not send this call again. {hint}"
SAME_AGAIN = "\n[This is the same error as your last {tool} call{where}, and the project has not changed since: sending this call again, or reading the file again, cannot give another result. Correct the call from what the error above shows, or do something else.]"
EDIT_RETRY = (
    "The edit diagnostic omits source text. If needed, use one narrow project_read at the suggested "
    "lines. Match the exact current text, including indentation. Use a unique anchor or the intended "
    "line number. Do not retry an identical edit or overwrite the entire file."
)


def _tool_error_signature(name, error, args, head):
    sig = name + ":" + _digest(_NOISE.sub("#", str(error)[:300].lower()))
    if name == "project_edit" and str(error).startswith("No edits applied."):
        sig += ":" + _digest(str(head) + "\0" + str(args.get("path", "")))
    return sig


SAME_ERROR_END = 5
SAME_FAIL_AT = (3, 6)
SAME_FAIL_NOTE = "\n[The page check found exactly the same problems after each of your last {n} changes: those changes do not reach the cause. Do not adjust the same value again. Change approach: read the code that produces this state (where it is set, what triggers it), or, if the check asks for something the person would not want, correct the check.{last}]"
RETRY_HINTS = {
    "project_edit": 'Another approach: copy `old` from the lines this error shows, exactly as they are (or give "line" when it lists several matches); quote fewer lines; or replace the whole file with project_write. Reading the file again will show the same text: it has not changed.',
    "project_write": 'Another approach: write a first real part (never a marker), then add each part with project_edit or with project_write and "append": true; or read the file first if it exists.',
    "project_run": "Another approach: run a different command, or fix what the error names; if this command cannot work here, say so in your answer.",
    "project_read": "Another approach: list the files (project_files) to get the exact path.",
    "": "Another approach: use a different tool, or give your final answer and say what blocks you.",
}


def missing_web_note(paths, lang):
    names = ", ".join(paths)
    if lang == "fr":
        return f"Fichiers locaux absents ou vides dans la page : {names}. Écris-les avec project_write ou corrige les liens avant de vérifier et de conclure."
    return f"Local files missing or empty on this page: {names}. Write them with project_write or fix the links before checking and finishing."


@dataclass
class Loop:
    agent: object
    tools: dict
    policy: WorkPolicy
    lang: str = "fr"
    thinking: bool = True
    project: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)
    live: dict = field(default_factory=dict)
    head: object = None
    clock: object = time.monotonic
    deadline: float | None = None
    steer: str = ""
    reask_context: dict = field(default_factory=dict, init=False, repr=False)

    def state(self, messages, run, gen, queue, pre_notes, mem, why: str = "confirm") -> dict:
        return {
            "k": "work",
            "v": 1,
            "why": why,
            "lang": self.lang,
            "thinking": self.thinking,
            "messages": messages,
            "steps": [asdict(s) for s in run.steps],
            "usage": run.usage,
            "gen": gen,
            "queue": queue,
            "pre_notes": pre_notes,
            "policy": self.policy.dump(),
            "project": self.project,
            "extra": self.extra,
            "mem": mem,
            "flagged": run.flagged,
        }

    def run(
        self, messages: list[dict] | None = None, *, resume: dict | None = None, decision: bool | None = None
    ):
        from birds.canvas import work_focus
        from birds.harness import compaction, extras, guard, meter, models, reflexion, repair
        from birds.harness.agent import MAX_CONTEXT_RETRIES, Run, Step, context_gap, shrink_messages
        from birds.harness.config import Context
        from birds.harness.llm import EndpointError
        from birds.parse import dangling_call, parse_output, parse_step
        from birds.render import prompt as render

        focus = self.extra.get("focus_long_runs") is True

        def validating():
            return (
                self.live.get("external_validation") is True
                and (not self.extra.get("page"))
                and (not (policy.ask_runs or policy.tainted or run.flagged))
            )

        read_progress = work_evidence.ReadProgress()
        motion = work_evidence.ReadMotion()
        drift = work_evidence.RevisionDrift()
        drift_stats = {} if self.live.get("external_validation") is True else None
        history_length = 0
        cache_seen = False
        windows = []
        # Native ranges for soft retention only. Do not feed standalone
        # inspection receipts into the repository's rendering shortcuts.
        retained_windows = []
        # In-process links only. A new observation replaces the ledger row,
        # so an older failure cannot pin a repaired or inconclusive scope.
        failed_observations = []
        # Process-local only. A resumed session cannot reopen a prior turn.
        last_gate_serial = 0
        whole_reads = []
        uncached = resume is None
        reminders = {}
        delivery_notice = ""
        pre_edit_roles = set()
        pre_edit_head = self.project.get("head") if self.live.get("pre_edit_allowed") is True else None
        pre_edit_rendered = False
        terminal_notice_at = -1
        # Run-local observations only. Never renew a test or a shell permission.
        git_read = git_read_pair = advised_read = None
        # A run-local pair of actual checks, never reconstructed from a transcript.
        prior_unit = unit_refusals = None
        shell_pause = None  # Current loop only. A refusal never becomes a permission or a persisted restriction.
        checked_modules = set()
        probe_scopes = {}
        demonstrations = work_evidence.DemonstrationWatch()
        terminal_reads = work_evidence.TerminalReadPairs()
        opening_errors = set()

        def terminal_mode():
            return (
                self.live.get("terminal_inspection") is True and validating()
                and not (self.live.get("git_check") or self.live.get("repo_milestones")
                         or resume or mem.get("steer_seen") or mem.get("steer_pending")
                         or mem.get("resuming_empty") or mem["partial"] or mem.get("asset_recovery"))
            )

        def shell_unavailable():
            # A literal final check can still be admissible after a native edit.
            return (policy.runs_idle == (5, 8) and mem["runs_idle"] == 8
                    and not (mem.get("files") and not mem.get("reserved_suite") and policy.end_gates > 0
                             and work_evidence.final_suite_available(self.project, self.project.get("head"))))

        def render_prompt(tok, rows, tools, think):
            nonlocal history_length, pre_edit_rendered
            pre_edit_rendered = False
            if tools and mem.get("read_retry_only"):
                tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": "project_read",
                            "description": "Read one project file.",
                            "parameters": {
                                "type": "object",
                                "required": ["path"],
                                "additionalProperties": False,
                                "properties": {"path": {"type": "string", "minLength": 1}},
                            },
                        },
                    }
                ]
            if focus and (not (policy.tainted or policy.ask_runs or run.flagged)):
                rows = work_focus.project(rows, mem, gen, cached=bool(mem.get("focus_cached")))
            before_windows = rows
            if len(windows) >= 2 and (
                not (
                    policy.tainted
                    or policy.ask_runs
                    or run.flagged
                    or mem.get("steer_pending")
                    or mem.get("steer_seen")
                )
            ):
                rows = work_focus.project_windows(rows, windows)
            # A bounded read ending at EOF can equal an open-ended read. Collapse
            # only adjacent, intact copies in the wire view. Keep both receipts.
            if (uncached and len(whole_reads) >= 2 and not (run.flagged or policy.tainted
                    or policy.ask_runs or mem.get("steer_seen") or mem.get("steer_pending"))):
                for (left, bounded), (right, limited) in zip(whole_reads, whole_reads[1:]):
                    i, j = left[0], right[0]
                    if (j != i + 2 or j >= len(rows) or left[1:] != right[1:] or bounded == limited
                            or rows[i].get("role") != "tool" or rows[j].get("role") != "tool"):
                        continue
                    body = rows[i].get("content")
                    if (not isinstance(body, str) or body != rows[j].get("content")
                            or hashlib.sha256(body.encode("utf-8", "replace")).hexdigest() != left[4]):
                        continue
                    if rows is before_windows:
                        rows = list(rows)
                    rows[i] = {**rows[i], "content": "[Identical file contents in the following read.]"}
            view = _history_view(rows)
            indexed = False
            terminal = terminal_mode()
            # A fresh read can reset the general idle counter but cannot reopen a
            # blocked shell. Do not keep advertising an unavailable command. File
            # edits, Git handoffs, reserved test calls and recovery keep their menu.
            if (terminal and shell_pause is not None and shell_pause == mem["wrote_at"]
                    and shell_unavailable() and not mem.get("read_retry_only")
                    and tools and any(t.get("function", {}).get("name") == "project_read" for t in tools)):
                tools = [t for t in tools if t.get("function", {}).get("name") != "project_run"]
            if terminal and turn_at == 1 and len(view) >= 24 and view[:2] == rows[:2]:
                compact = [*view[:2], *_index_cleared_reads(view[2:])]
                indexed = len(compact) < len(view)
                view = compact
            if (
                validating()
                and self.live.get("repo_milestones") is True
                and callable(self.live.get("git_check"))
                and (not mem.get("steer_seen"))
                and (not mem.get("steer_pending"))
                and (not mem.get("resuming_empty"))
                and (not mem.get("partial"))
                and (len(view) >= 24)
            ):
                before_fold = view
                view = _fold_inspections(view, reminders)
                indexed = len(view) < len(before_fold)
                if turn_at == 1 and len(view) >= 24 and (view[:2] == rows[:2]):
                    compact = [*view[:2], *_index_cleared_reads(view[2:])]
                    indexed = indexed or len(compact) < len(view)
                    view = compact
                if (
                    tools
                    and (not mem.get("read_retry_only"))
                    and (not mem.get("asset_recovery"))
                    and (checkpoint := work_evidence.exploration_note(self.project, mem, gen))
                ):
                    view = [*view, {"role": "user", "content": harness_note(checkpoint)}]
            if tools and delivery_notice and (not mem.get("read_retry_only")):
                timed = delivery_clock.reminder(self.clock(), self.project, delivery_notice)
                if timed:
                    view = [*view, {"role": "user", "content": harness_note(timed)}]
            # Single-render feedback only. Never write into history or let a
            # controller note displace a user message or another recovery step.
            if (tools and view and view[-1].get("role") == "tool"
                    and not (self.extra.get("page") or run.flagged or policy.tainted or policy.ask_runs
                             or mem.get("read_retry_only") or mem.get("asset_recovery") or mem.get("partial")
                             or mem.get("steer_pending") or mem.get("steer_seen") or mem.get("resuming_empty"))):
                advice = read_progress.advice(
                    gen, self.project, lang,
                    commit_requested=callable(getattr(self, "live", {}).get("git_check")),
                )
                if (terminal and not advice and gen == terminal_notice_at
                        and not (mem["files"] or self.project.get("made"))
                        and policy.runs_idle == (5, 8) and mem["runs_idle"] == policy.runs_idle[1]
                        and any(t.get("function", {}).get("name") == "project_read" for t in tools)):
                    advice = (
                        "Shell checks are paused. Use project_read for needed files. Only edit to meet an actual "
                        "requirement. Otherwise report what remains unverified."
                    )
                if (not advice and len(pre_edit_roles) == 2 and not mem.get("pre_edit_hint")
                        and validating() and self.live.get("pre_edit_allowed") is True
                        and self.live.get("repo_milestones") is True and callable(self.live.get("git_check"))
                        and not resume and not policy.wrote and not delivery_notice
                        and pre_edit_head and pre_edit_head == self.project.get("head")
                        and not any(self.project.get(k) for k in (
                            "made", "check_evidence", "check_overflow", "script_diagnostic"))
                        and not (mem.get("delivered_at_limit") or mem.get("malformed") or mem.get("gates"))
                        and (runner := self.tools.get("project_run")) and runner.origin == "project"
                        and runner.kind == "exec" and runner.sandboxed and not policy.capped(runner)
                        and any(t.get("function", {}).get("name") == "project_run" for t in tools)):
                    advice = work_evidence.PRE_EDIT_HINT
                    pre_edit_rendered = True
                if advice and set(self.tools) == {"project_read"}:
                    advice = READ_NUDGE[lang]
                if advice:
                    view = [*view, {"role": "user", "content": harness_note(advice)}]
            prompt = render(tok, _model_view(view), tools, think)
            history_length = len(prompt)
            if window and (
                rows is not before_windows
                or (len(view) < len(rows) and (indexed or len(prompt) * 2 >= window * cpt()))
            ):
                rows = before_windows
                history_length = max(history_length, len(render(tok, _model_view(rows), tools, think)))
            return prompt

        agent, policy, hooks = (self.agent, self.policy, self.agent.hooks)
        decisions = self.live.get("decision_log")
        cfg = agent.cfg
        cfg.work = policy
        lang = self.lang if self.lang in LANGS else "fr"
        t0 = self.clock()
        delivery_clock = work_evidence.DeliveryClock(t0, self.live.get("delivery_deadline"))
        segment_end = t0 + policy.segment_s
        hard_end = segment_end + 30.0
        if self.deadline is not None:
            hard_end = min(hard_end, float(self.deadline) - 5.0)
            segment_end = min(segment_end, hard_end - 30.0)
        run = Run(lang=lang)
        forced = None
        if resume is not None:
            st = resume
            messages = st["messages"]
            run.steps = [Step(**s) for s in st.get("steps") or []]
            run.usage = list(st.get("usage") or [])
            run.flagged = bool(st.get("flagged"))
            gen, queue, pre_notes = (
                int(st.get("gen") or 0),
                list(st.get("queue") or []),
                list(st.get("pre_notes") or []),
            )
            mem = dict(st.get("mem") or {})
            if queue and decision is not None and (st.get("why", "confirm") == "confirm"):
                forced = "confirmed" if decision else "denied_unconfirmed"
        else:
            gen, queue, pre_notes = (0, [], [])
            mem = {}
        mem.setdefault("hist", [])
        mem.setdefault("errors", {})
        mem.setdefault("targets", [])
        mem.setdefault("idle", 0)
        mem.setdefault("nudged", False)
        mem.setdefault("gates", 0)
        mem.setdefault("reads", [])
        mem.setdefault("speed", [])
        mem.setdefault("model_timeouts", 0)
        mem.setdefault("consecutive_timeouts", 0)
        mem.setdefault("model_disconnects", 0)
        mem.setdefault("short_segments", 0)
        mem.setdefault("steer_pending", [])
        mem.setdefault("steer_seen", [])
        mem.setdefault("steers", [])
        mem.setdefault("cpt", 0.0)
        mem.setdefault("compact", {"n": 0, "fail": 0, "micro": 0, "at": -1})
        mem.setdefault("files", {})
        mem.setdefault("tool_errors", {})
        mem.setdefault("fail_seen", [])
        mem.setdefault("error_heads", {})
        mem.setdefault("partial", "")
        mem.setdefault("conts", 0)
        mem.setdefault("cuts", 0)
        mem.setdefault("parallel", 0)
        mem.setdefault("runs_idle", 0)
        mem.setdefault("runs_refused", 0)
        mem.setdefault("flips", 0)
        mem.setdefault("malformed", 0)
        mem.setdefault("malformed_n", 0)
        mem.setdefault("wrote_at", -99)
        box = STEER.open(self.steer) if self.steer else None
        mem.setdefault(
            "turn_at", max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=0)
        )
        turn_at = int(mem["turn_at"])
        ask_n = self.extra.get("ask_chars")
        ctx = Context(config=cfg, http=agent.http, search=agent.search, lang=lang)
        offered = [t.schema for t in self.tools.values()]
        offered_names = set(self.tools)
        content = ""
        fresh = True
        window = agent._window() if callable(getattr(agent, "_window", None)) else 0
        learned = mem.get("context_limit")
        if type(learned) is int and learned > 0:
            window = min(window or learned, learned)
        max_out = int(cfg.max_tokens)

        def tokens_out() -> int:
            return sum(int(u.get("completion_tokens") or 0) for u in run.usage)

        def budget_left() -> str:
            if gen >= policy.max_steps:
                return f"{policy.max_steps} steps"
            if tokens_out() >= policy.out_tokens:
                return f"{policy.out_tokens} output tokens"
            if policy.spent_s + (self.clock() - t0) >= policy.session_s:
                return f"{int(policy.session_s // 60)} minutes"
            if policy.calls >= policy.tool_calls:
                return f"{policy.tool_calls} tool calls"
            return ""

        # These receipts live only in this run. A restored conversation or
        # model-provided string cannot renew an earlier delivery check.
        first_review_head = revised_delivery_head = None
        reviewed_blobs = {}
        snapshot_delivery = self.live.get("refresh_delivery")

        idle_review_block = None
        repeat_failure = repeat_revision = None
        repeat_digest = None
        repeat_blobs = {}
        repeat_notice_at = -1

        def submission_review(*, idle=False):
            nonlocal first_review_head, reviewed_blobs

            def decline(reason):
                nonlocal idle_review_block
                if idle and callable(snapshot_delivery) and reason in IDLE_REVIEW_COUNTERS:
                    idle_review_block = reason
                return ""

            probe = self.live.get("unsubmitted")
            tool = self.tools.get("project_run")
            head = self.project.get("head")
            made = self.project.get("made")
            if (not callable(probe) or not validating() or self.live.get("repo_milestones") is not True
                    or not callable(self.live.get("git_check"))):
                return decline("idle_review_context")
            if not head or not made or made[-1] != head:
                return decline("idle_review_revision")
            if (resume or budget_left() or policy.ran >= policy.execs or mem["gates"] >= policy.end_gates
                    or not tool or tool.origin != "project" or policy.capped(tool)):
                return decline("idle_review_budget")
            if mem["runs_idle"] >= policy.runs_idle[1]:
                return decline("idle_review_shell")
            if (self.project.get("save_error") or self.project.get("save_uncertain")
                    or any(mem.get(k) for k in ("delivery_review", "delivered_at_limit",
                                                "resuming_empty", "partial", "asset_recovery", "read_retry_only",
                                                "steer_pending", "steer_seen"))):
                return decline("idle_review_pending")
            if (box and box.waiting()) or (hooks.cancel and hooks.cancel.is_set()):
                return decline("idle_review_interrupted")
            last = self.project.get("last_run") or {}
            if any(last.get(k) for k in ("unverified", "background", "timed_out")):
                return decline("idle_review_last_run")
            renewed = bool(mem.get("finish_review"))
            if renewed and (
                not callable(snapshot_delivery) or not first_review_head
                or head == first_review_head or head != revised_delivery_head
                or self.project.get("check_overflow") or self.project.get("script_diagnostic")
                or mem.get("refreshed_review") or mem.get("after_commit_review") or mem.get("git_after_repair")
                or mem.get("cuts") or last.get("changed_during_run") or last.get("capture_incomplete")
            ):
                return decline("idle_review_prior")
            pending = probe(head)
            if pending is not True and pending != "after_commit":
                return decline("idle_review_git")
            if (box and box.waiting()) or (hooks.cancel and hooks.cancel.is_set()):
                return decline("idle_review_interrupted")
            if renewed:
                # The ordinary git check already handles some tested repairs.
                # This note only asks for review. It grants no command or replay.
                if pending is not True:
                    return decline("idle_review_after_commit")
                if budget_left():
                    return decline("idle_review_budget")
                mem["refreshed_review"] = 1
                return ("Delivery changed since review. A later save remains outside any new local commit. "
                        "Compare git status --short and the intended diff with the request. Check affected "
                        "behavior, including any unresolved tests. Only if ready, commit the reviewed paths "
                        "as requested and verify HEAD and status. Never include unrelated changes, amend or "
                        "push. If blocked, report exactly what remains uncommitted.")
            if pending is True and callable(snapshot_delivery):
                first_review_head = head
                reviewed_blobs = snapshot_delivery()
            mem["finish_review"] = 1
            verification = (
                "Check any remaining requirements. "
                if work_evidence.current_test(self.project, head) else
                "Full verification is not established. Resolve failures and rerun affected checks directly. "
            )
            if pending == "after_commit":
                mem["after_commit_review"] = 1
                return (
                    "Changes remain outside the existing commit. Inspect git status --short and both "
                    "staged and unstaged diffs. " + verification +
                    "Respect the requested scope and commit count. Never amend, rewrite, push or include "
                    "unrelated files. Only if the request permits a further commit and the work is ready, "
                    "stage explicit intended paths and run git commit -m 'Title' -- PATHS as a separate "
                    "action. Verify HEAD and status. Report any remaining changes."
                )
            if "project_commit" in self.tools:
                return (
                    "Delivery review. Git still shows local changes on the new branch and no new commit. "
                    "Inspect the intended diff and status. " + verification +
                    "For a complete change saved by editing tools, call project_commit once with the exact "
                    "paths and a short title. For shell changes, stage and commit explicit paths separately. "
                    "Never push, rewrite history or include unrelated files. Report any remaining gap."
                )
            return (
                "Delivery review. Git still shows local changes on the new branch and no new commit. "
                "Inspect git status --short and the staged and unstaged diffs. "
                + verification +
                "When complete, use git add -- PATHS then git commit -m 'message' -- PATHS in separate "
                "calls at the root for intended files only. Verify HEAD and status. Never push, rewrite "
                "history or include unrelated files. If blocked, report the exact gap."
            )

        def reserve_page(*, final_batch=False, context_full=False) -> bool:
            tool = self.tools.get("check_page")
            if (
                not self.extra.get("page")
                or not tool
                or tool.origin != "project"
                or (tool.kind != "read")
                or (policy.end_gates <= 0)
                or policy.capped(tool)
                or policy.confirm(tool, {})
                or (not self.project.get("made"))
                or self.project.get("web_missing")
                or (not callable(self.head))
                or mem["steer_pending"]
                or (box and box.waiting())
                or (hooks.cancel and hooks.cancel.is_set())
            ):
                return False
            if (
                self.extra.get("new")
                and (not self.extra.get("attached"))
                and (not any(p.lower().endswith((".html", ".htm")) for p in mem["files"]))
            ):
                return False
            remaining = min(hard_end, t0 + policy.session_s - policy.spent_s) - self.clock()
            duration = self._call_time(tool, {})
            output_left = policy.out_tokens - tokens_out()
            if remaining < duration or output_left <= 0:
                return False
            page = self.project.get("last_page") or {}
            urgent = (
                context_full
                or final_batch
                or policy.calls + 1 >= policy.tool_calls
                or (policy.wrote >= policy.writes)
                or (output_left <= max_out)
                or (remaining < duration + MIN_GENERATION_S)
            )
            commits = len(self.project["made"])
            revising = commits >= 4 and commits > len(mem["files"])
            ready = (
                revising
                or policy.max_steps - gen <= STEPS_LAST
                or policy.calls + 3 >= policy.tool_calls
                or (policy.wrote + 1 >= policy.writes)
                or (output_left <= 2 * max_out)
                or (remaining < 2 * duration + MIN_GENERATION_S)
            )
            replay = bool(page.get("checked") or mem.get("reserved_page"))
            if mem.get("reserve_replayed") or (not urgent and (replay or not ready)):
                return False
            head = self.head()
            if (
                not head
                or head != self.project.get("head")
                or head == page.get("head")
                or (head == mem.get("reserved_page"))
            ):
                return False
            mem["reserved_page"] = head
            mem["reserve_replayed"] = replay
            call = {"name": "check_page", "arguments": {}}
            queue.append({**call, "gate": True, "reserve": True})
            pre_notes.append([])
            messages.append(
                {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": call}]}
            )
            return True

        def cpt() -> float:
            for v in (mem.get("cpt"), getattr(agent.llm, "chars_per_token", None)):
                if isinstance(v, int | float) and (not isinstance(v, bool)) and (v > 0):
                    return min(4.5, max(1.5, float(v)))
            return CPT

        def tokens_of(prompt) -> int:
            return int(len(prompt) / cpt() * (1.0 if mem.get("cpt") else UNMEASURED)) + 1

        def over(prompt) -> bool:
            est = max(
                tokens_of(prompt), int(history_length / cpt() * (1.0 if mem.get("cpt") else UNMEASURED)) + 1
            )
            return (
                est > FULL_AT * window
                or est + min(max_out, max(OUT_FLOOR, int(window * OUT_SHARE))) + MARGIN > window
            )

        def generate(prompt, think: bool, deadline: float, cap: int, quiet: bool = False):
            cfg.max_tokens = max(1, min(int(cap), policy.out_tokens - tokens_out()))
            deadline = min(deadline, t0 + policy.session_s - policy.spent_s)
            try:
                recovering = bool(mem.get("resuming_empty")) or mem.get("asset_recovery") == "fill"
                out, stream = agent._generate(
                    prompt, think, deadline, quiet=quiet, recovering=recovering and (not quiet)
                )
            finally:
                cfg.max_tokens = max_out
            run.usage.append(
                {
                    k: out.get(k)
                    for k in (
                        "prompt_tokens",
                        "completion_tokens",
                        "seconds",
                        "busy_seconds",
                        "first_token_seconds",
                        "finish_reason",
                        "cached_tokens",
                    )
                    if k in out
                }
            )
            nonlocal cache_seen, uncached
            cache_seen = cache_seen or bool(out.get("cached_tokens"))
            uncached = uncached and type(out.get("cached_tokens")) is int and out["cached_tokens"] == 0
            if focus:
                details = out.get("prompt_tokens_details")
                if out.get("cached_tokens") or (isinstance(details, dict) and details.get("cached_tokens")):
                    mem["focus_cached"] = True
            sent = out.get("prompt_tokens")
            if isinstance(sent, int) and (not isinstance(sent, bool)) and (sent >= 500):
                mem["cpt"] = round(min(4.5, max(1.5, len(prompt) / sent)), 3)
            return (out, stream)

        def room_for(prompt) -> int:
            return max_out if not window else max(0, min(max_out, window - tokens_of(prompt) - MARGIN))

        def wrap_up(kind: str, **fmt) -> str:
            if (
                self.clock() + MIN_GENERATION_S > min(hard_end, t0 + policy.session_s - policy.spent_s)
                or tokens_out() >= policy.out_tokens
                or (hooks.cancel and hooks.cancel.is_set())
            ):
                return ""
            note = {"role": "user", "content": harness_note(WRAP_UP[kind][lang].format(**fmt))}
            prompt = render_prompt(agent.tok, [*messages, note], [], False)
            room = room_for(prompt)
            if not room:
                return ""
            try:
                out, stream = generate(prompt, False, hard_end, room)
            except EndpointError:
                return ""
            text = guard.redact(parse_output(out.get("text") or "")["content"]).strip()
            if stream is not None:
                stream.finish()
            return text

        def handoff(mark) -> bool:
            comp = mem["compact"]
            if comp.get("at") == gen and comp.get("n"):
                return False
            mark()
            summary = ""
            if mem.get("summary") and 0 <= gen - int(comp.get("summary_at", -9)) <= HANDOFF_REUSE:
                summary = str(mem["summary"])
            elif comp["fail"] < HANDOFF_FAILS:
                view = copy.deepcopy(messages)
                ask = {"role": "user", "content": harness_note(HANDOFF_ASK[lang])}
                prompt = render_prompt(agent.tok, [*view, ask], [], False)
                for _ in range(8):
                    if tokens_of(prompt) + HANDOFF_TOKENS + MARGIN <= window or not shrink_messages(
                        view, turn_at
                    ):
                        break
                    prompt = render_prompt(agent.tok, [*view, ask], [], False)
                summary_room = min(HANDOFF_TOKENS, room_for(prompt), policy.out_tokens - tokens_out() - OUT_MIN)
                if tokens_of(prompt) + OUT_MIN + MARGIN <= window and summary_room > 0:
                    try:
                        out, _ = generate(prompt, False, hard_end, summary_room, quiet=True)
                        cut = out.get("finish_reason") in (
                            "length",
                            "max_tokens",
                            "max_output_tokens",
                            "think_budget",
                            "repetition",
                        )
                        if not (cut or out.get("cut_call") or out.get("incomplete_tool_batch")):
                            text = parse_output(out.get("text") or "")["content"]
                            summary = unforge(guard.redact(text)).strip()
                    except EndpointError:
                        summary = ""
                if len(summary) < 80:
                    summary, comp["fail"] = ("", comp["fail"] + 1)
                    mem.pop("summary", None)
                else:
                    summary = guard.truncate_both(summary, 6000)
                    comp["fail"], comp["summary_at"], mem["summary"] = (0, gen, summary)
            head = messages[: turn_at + 1]
            last_a = max(
                (
                    i
                    for i, m in enumerate(messages)
                    if i > turn_at and m.get("role") == "assistant" and m.get("tool_calls")
                ),
                default=None,
            )
            tail: list[dict] = []
            if last_a is not None:
                tail = _handoff_tail(messages[last_a:], int(window * HANDOFF_TAIL * cpt()))
            if not tail:
                last_a = len(messages)
                while last_a - 1 > turn_at and messages[last_a - 1].get("role") == "user":
                    last_a -= 1
                tail = messages[last_a:]
            said = [
                {"role": "user", "content": s}
                for s in mem["steers"]
                if not any(m.get("role") == "user" and m.get("content") == s for m in tail)
            ]
            memo = _handoff_messages(summary, lang, self._state_lines(mem, lang))
            new = [*head, *said, *memo, *self._restored(mem, window, cpt()), *tail]
            shift = len(new) - len(tail) - last_a
            mem["reads"] = [[r[0] + shift, *r[1:]] for r in mem["reads"] if r[0] >= last_a]
            messages[:] = new
            reminders.clear()
            whole_reads.clear()
            retained_windows.clear()
            failed_observations.clear()
            comp["n"], comp["at"] = (comp["n"] + 1, gen)
            return True

        def trim_overview(prompt) -> bool:
            req = messages[turn_at] if messages else {}
            body = str(req.get("content") or "")
            if type(ask_n) is not int or ask_n <= 0 or len(body) <= ask_n + len(REQUEST_CUT):
                return False
            if len(body) <= window * REQUEST_KEEP * cpt() and room_for(prompt) >= OUT_MIN:
                return False
            messages[turn_at] = {**req, "content": body[:ask_n] + REQUEST_CUT}
            return True

        def fit(think: bool, mark):
            if mem.get("measured_at") == gen:
                prompt = render_prompt(agent.tok, messages, offered, think)
                for _ in range(8):
                    room = room_for(prompt)
                    if room >= OUT_MIN:
                        return (prompt, room)
                    if not shrink_messages(messages, turn_at):
                        break
                    mark()
                    prompt = render_prompt(agent.tok, messages, offered, think)
            recover = mem.pop("compact_empty_step", False)
            threshold = EARLY_COMPACT_TOKENS // 2 if recover else EARLY_COMPACT_TOKENS
            size = _chars(messages[turn_at + 1 :])
            batch = (
                not recover
                and window
                and (window >= 131072)
                and validating()
                and (self.live.get("repo_milestones") is True)
                and callable(self.live.get("git_check"))
                and (not mem.get("steer_seen"))
                and (not mem.get("steer_pending"))
                and (not mem.get("resuming_empty"))
                and (not mem["partial"])
            )
            if batch and self.live.get("retain_repository_context") is True:
                # The external, long-context path can use a stable prefix.
                # No effect on small windows or ambiguous tool sessions.
                threshold = intact_history_budget(window, max_out)
            previous = mem.get("pruned_at") if batch else None
            prune = not previous or gen - previous[0] >= 4 or size >= previous[1] + 12000
            soft = prune and len(messages) > turn_at + 6 and size >= threshold * cpt()
            retain = soft and not recover and validating() and self.live.get("repo_milestones") is True
            context = None
            if soft and retained_windows and not (
                recover or cache_seen or resume is not None or policy.tainted or policy.ask_runs or run.flagged
                or mem.get("steer_seen") or mem.get("steer_pending") or mem.get("partial")
                or self.extra.get("page") or self.project.get("external_revision_seen")
            ):
                context = retained_windows, self.project.get("head")
            keep_failed = ()
            if retain and failed_observations and not (
                resume is not None or mem.get("steer_seen") or mem.get("steer_pending")
                or mem.get("partial") or self.project.get("external_revision_seen")
            ):
                keep_failed = open_failures(self.project, failed_observations)
            if soft and microcompact(
                messages, turn_at, early=True, retain_reads=retain, read_context=context,
                failed_results=keep_failed,
            ):
                mark()
                mem["compact"]["micro"] += 1
                if batch:
                    mem["pruned_at"] = (gen, _chars(messages[turn_at + 1 :]))
            prompt = render_prompt(agent.tok, messages, offered, think)
            if not window:
                return (prompt, max_out)
            # Extra pages must never force an older repository anchor out
            # of a small context. Fall back to the original soft pass before
            # hard pruning, even when the first pass preserved every result.
            if (context or keep_failed) and over(prompt) and microcompact(
                messages, turn_at, early=True, retain_reads=retain
            ):
                mark()
                mem["compact"]["micro"] += 1
                prompt = render_prompt(agent.tok, messages, offered, think)
            for keep in MICRO_KEEP:
                if not over(prompt):
                    break
                if microcompact(messages, turn_at, keep):
                    mark()
                    mem["compact"]["micro"] += 1
                    prompt = render_prompt(agent.tok, messages, offered, think)
            if over(prompt) and trim_overview(prompt):
                mark()
                mem["compact"]["micro"] += 1
                prompt = render_prompt(agent.tok, messages, offered, think)
            if gen and over(prompt) and handoff(mark):
                prompt = render_prompt(agent.tok, messages, offered, think)
            for _ in range(8):
                if tokens_of(prompt) + min(max_out, OUT_FLOOR) + MARGIN <= window or not shrink_messages(
                    messages, turn_at
                ):
                    break
                mark()
                prompt = render_prompt(agent.tok, messages, offered, think)
            return (prompt, room_for(prompt))

        def result_cap() -> int:
            if not window:
                return int(cfg.max_result_chars)
            return int(min(cfg.max_result_chars, max(RESULT_FLOOR, window * RESULT_SHARE * CPT)))

        removed_pages = {}

        def supersede(path: str, span: tuple | None = None, *, edited: bool = False) -> None:
            kept = []
            for r in mem["reads"]:
                at, p = (r[0], r[1])
                a, b = (r[2], r[3]) if len(r) >= 4 else (1, None)
                if span is None:
                    again = True
                elif len(r) > 4 and r[4] == "sparse":
                    # The next ordinary page may be clipped before the matching rows.
                    again = False
                elif span[1] is None:
                    again = a == span[0] and b is None
                else:
                    again = b is not None and span[0] <= a and (b <= span[1])
                if p != path or not again:
                    kept.append(r)
                elif at < len(messages) and messages[at].get("role") == "tool":
                    if edited and 0 <= at and (not messages[at].get("images")):
                        prior = messages[at].get("content")
                        if (
                            isinstance(prior, str)
                            and prior.startswith(guard.wrap_untrusted("Total lines: ", lang))
                            and (CLEARED not in prior)
                            and (not guard.scan_injection(prior))
                        ):
                            retain = self.live.get("retain_unchanged_page")
                            if (callable(retain) and not (run.flagged or policy.tainted or step.flags)
                                    and not self.project.get("save_uncertain")
                                    and retain(path, self.project.get("head"), prior)):
                                mem["retained_ranges"] = mem.get("retained_ranges", 0) + 1
                                kept.append(r)
                                continue
                            removed_pages[_digest(path), _digest(prior)] = (a, b)
                            if len(removed_pages) > 16:
                                del removed_pages[next(iter(removed_pages))]
                    messages[at]["content"] = SUPERSEDED.format(path=path)
            mem["reads"] = kept

        def redundant_read(args: dict, head) -> str:
            miss = self.live.get("misplaced_edit")
            if "find" in args or not head or not miss or miss[:2] != (head, args.get("path")):
                return ""
            from . import exactedit

            _, path, lines, hint = miss
            first = _read_first(args)
            last = min(len(lines), _int(args.get("to_line")) or len(lines))
            if first > last:
                return ""
            quote = "\n" + exactedit.numbered(lines, first - 1, last) + "\n"
            for at, read, *_ in reversed(mem["reads"]):
                if read == path and 0 <= at < len(messages) and (messages[at].get("role") == "tool"):
                    if quote in messages[at]["content"] + "\n":
                        return "Not read again. Those exact lines are still visible. " + hint
            return ""

        def pause(step, why: str):
            run.stop_reason = why
            if box is not None:
                mem["steer_pending"] = [*mem["steer_pending"], *STEER.close(self.steer, box)][:STEER_MAX]
            if step is not None:
                run.pending = {"tool": step.tool, "arguments": step.arguments}
            policy.spent_s += self.clock() - t0
            run.state = self.state(messages, run, gen, queue, pre_notes, mem, why)
            run.messages = messages
            return run

        def finish(reason: str, text: str, detail: str = ""):
            mem["stop_detail"] = detail
            if reason == "answer":
                self.reask_context = {
                    k: mem[k]
                    for k in (
                        "turn_at",
                        "context_limit",
                        "cpt",
                        "compact",
                        "summary",
                        "reads",
                        "files",
                        "steers",
                        "steer_seen",
                    )
                    if k in mem
                }
            run.stop_reason, run.answer = (reason, text)
            run.messages = messages
            if box is not None:
                STEER.close(self.steer, box)
            if callable(self.live.get("bg_end")):
                try:
                    self.live["bg_end"](run.steps)
                except Exception:
                    pass
            policy.spent_s += self.clock() - t0
            try:
                run.report = meter.report(
                    run.usage,
                    wall_seconds=policy.spent_s,
                    tool_calls=policy.calls,
                    bytes_fetched=0,
                    measured_wh=None,
                    **meter.energy_options(cfg),
                )
            except Exception:
                run.report = {}
            run.report["work"] = {
                "steps": gen,
                "calls": policy.calls,
                "writes": policy.wrote,
                "runs": policy.ran,
                "seconds": round(policy.spent_s, 1),
                "tokens_out": tokens_out(),
                "model_timeouts": mem["model_timeouts"],
                "model_disconnects": mem["model_disconnects"],
                "gates": mem["gates"],
                "reason": reason,
                "compactions": mem["compact"]["n"],
                "microcompactions": mem["compact"]["micro"],
                "cut_calls": mem["cuts"],
                "parallel_reads": mem["parallel"],
                "malformed_calls": mem["malformed_n"],
                "flips": mem["flips"],
                "runs_refused": mem["runs_refused"],
                "extended": policy.extended,
                "stop_detail": mem.get("stop_detail") or "",
                "max_steps": policy.max_steps,
            }
            for counter in (
                *RUN_REFUSALS,
                *work_evidence.BEHAVIOR_COUNTERS,
                "read_overlaps",
                "read_restorations",
                "retained_ranges", "edit_previews",
                "shell_overlaps",
                "native_rows", "native_new_rows", "native_after_shell", "shell_after_native",
                "source_rows",
                "new_rows",
                "inspection_reviews", "inspection_prompts",
                "drifting_views",
                "retry_after_edit",
                "repeat_risk_notice", "revised_check_recovery",
                "post_commit_status",
                "terminal_views",
                "terminal_read_pairs",
                "test_scope_progress",
                "opening_read",
                "delivery_review",
                "finish_review",
                "idle_finish_review",
                "refreshed_review",
                "revision_reviews",
                "after_commit_review",
                "first_check_prompt",
                "build_test_hint",
                "pre_edit_hint",
                "growth_review",
                "filter_review",
                "example_test_hint",
                "read_schema_retry",
                "checkpoint_read",
                "piped_check_prompt",
                "scope_check_prompt",
            ):
                if counter in mem:
                    run.report["work"][counter] = mem[counter]
            if idle_review_block and mem.get("stop_detail") == "idle":
                run.report["work"][idle_review_block] = 1
            if drift_stats:
                run.report["work"].update(drift_stats)
            if drift.events:
                run.report["work"].update(revision_events=drift.events, revision_probes=drift.probes)
            if self.project.get("check_evidence"):
                head = self.project.get("head")
                rows = self.project["check_evidence"].values()
                run.report["work"].update(
                    tracked_checks=len(rows),
                    check_overflow=int(bool(self.project.get("check_overflow"))),
                    stale_checks=sum(r.get("head") != head for r in rows),
                    failed_here=sum(r.get("head") == head and r.get("status") == "failed" for r in rows),
                )
                run.report["work"]["open_checks"] = len(work_evidence.pending(self.project, head)) + int(
                    bool(self.project.get("check_overflow"))
                )
            return run

        def remember_effects():
            effects = {}
            for step in run.steps[mem.get("steer_at", 0) :]:
                tool = self.tools.get(step.tool)
                if (
                    not tool
                    or step.decision not in ("allow", "confirmed")
                    or step.tool == "todo_write"
                    or (tool.kind == "read" and step.tool != "check_page")
                ):
                    continue
                if tool.kind == "write" and (not step.error):
                    effects = _after_change(effects, step.arguments)
                path = step.arguments.get("path") if tool.kind == "write" else None
                effects[_effect_key(step.tool, step.arguments)] = _digest(path) if path else ""
            if effects:
                mem["resume_effects"] = effects

        def delivery_enabled():
            return bool(
                self.extra.get("delivery_checkpoints") is True
                and (
                    not (
                        self.extra.get("page")
                        or self.extra.get("review_checkpoints")
                        or policy.ask_runs
                        or policy.tainted
                        or run.flagged
                        or mem["partial"]
                    )
                )
                and ("project_run" in self.tools)
                and ("project_write" in self.tools)
            )

        def delivery_note(left):
            if (
                not delivery_enabled()
                or left < 2
                or (not run.steps)
                or (run.steps[-1].tool != "project_run")
                or (run.steps[-1].decision != "allow")
                or run.steps[-1].error
                or mem.get("resuming_empty")
                or mem.get("steer_pending")
                or (mem.get("asset_recovery") == "fill")
            ):
                return ""
            last = self.project.get("last_run") or {}
            if (
                last.get("complete") is not True
                or type(last.get("exit")) is not int
                or (not last.get("head"))
                or (last.get("head") != self.project.get("head"))
                or last.get("unverified")
                or last.get("background")
                or last.get("timed_out")
            ):
                return ""
            if (
                2 <= left <= 5
                and (not mem.get("repair_prompt"))
                and (last.get("ok") is False)
                and (last["exit"] != 0)
                and self.project.get("made")
            ):
                mem["repair_prompt"] = True
                return (
                    "Le dernier contrôle a échoué. Si le défaut est réel, corrige sa cause maintenant, puis vérifie ce même comportement. Signale toute limite restante."
                    if lang == "fr"
                    else "The last command failed. If it exposed a defect, fix the cause now, then check the same behavior. Report any remaining limitation."
                )
            if (
                not mem.get("delivery_prompt")
                and (not self.project.get("made"))
                and (mem["runs_idle"] >= 3)
                and (last.get("ok") is True)
                and (last["exit"] == 0)
            ):
                mem["delivery_prompt"] = True
                return (
                    "Si une modification est demandée et les informations suffisantes, enregistre maintenant une première partie fonctionnelle. Sinon, cible la seule inconnue qui bloque. Pour une demande de lecture seule, ne change rien."
                    if lang == "fr"
                    else "If a change is requested and the inputs are clear, save a working first part now. Otherwise resolve the specific missing fact. Keep read-only requests read-only."
                )
            return ""

        controller = self.live.get("git_turns") if resume is None and not box else None

        def direct_ok():
            return (controller is not None and lang == "en" and validating()
                    and self.live.get("repo_milestones") is True
                    and callable(self.live.get("git_check"))
                    and not (self.project.get("save_error") or self.project.get("save_uncertain"))
                    and not any(mem.get(k) for k in ("steer_seen", "steer_pending", "partial",
                                "asset_recovery", "read_retry_only", "delivered_at_limit"))
                    and not (hooks.cancel and hooks.cancel.is_set()))

        def direct_state():
            head = self.project.get("head")
            assertion = any(r.get("head") == head and r.get("status") == "failed"
                            and r.get("assertion_failed") is True and not r.get("partial_output")
                            for r in (self.project.get("check_evidence") or {}).values())
            gap = self.live.get("test_gap")
            requested = callable(gap) and self.live.get("pre_edit_allowed") is True
            verified = (work_evidence.current_test(self.project, head) and not assertion
                        and not (callable(gap) and gap()))
            return assertion, requested, verified

        def direct_review():
            # One opportunity to close a verified pending change before an idle stop.
            # The normal end gate owns eligibility, including cancellation and budget.
            nonlocal last_gate_serial
            if (not direct_ok() or controller.reviewed or mem.get("finish_review")
                    or self.live.get("pre_edit_allowed") is not True):
                return False
            review = submission_review(idle=True)
            if not review:
                return False
            controller.reviewed = True
            controller.counts["turn_reviews"] += 1
            controller.barrier()
            last_gate_serial = self.project.get("check_serial", 0)
            mem["gates"] += 1
            mem["idle"] = 0
            messages.append({"role": "user", "content": harness_note(review)})
            return True

        def graph_hint(*, interrupted):
            if (lang == "en" and validating() and not resume and not box
                    and self.live.get("repo_milestones") is True
                    and self.live.get("pre_edit_allowed") is True
                    and callable(self.live.get("git_check"))
                    and not (hooks.cancel and hooks.cancel.is_set())
                    and mem["runs_idle"] < policy.runs_idle[1]
                    and "project_run" in offered_names and "project_write" in offered_names
                    and (runner := self.tools.get("project_run")) and runner.origin == "project"
                    and runner.kind == "exec" and runner.sandboxed and not policy.capped(runner)):
                from birds.canvas import recovery_graph

                return recovery_graph.suggest(
                    self.project, mem, run.steps, test_gap=self.live.get("test_gap"),
                    git_observation=_git_observation, router=self.live.get("hybrid_router"),
                    log=decisions, interrupted=interrupted,
                )
            return ""

        def prepare_recovery(*, empty_length=False):
            remember_effects()
            if self.project.get("made"):
                mem["artifact_reminder_head"] = self.project.get("head")
            note = CONTINUE[lang] if mem["partial"] else reflexion.resume_note(lang, page=False)
            if empty_length and delivery_enabled():
                note = (
                    "La réponse précédente a été coupée avant toute action. Garde les résultats existants. Donne une seule action courte et complète pour avancer, ou réponds si les preuves suffisent. Ne répète aucune action et ne modifie rien sans demande."
                    if lang == "fr"
                    else "The last generation ended before any usable action. Use the existing results. Emit one short complete next action now, or answer if the evidence suffices. Never repeat an action or make unrequested changes."
                )
            if (
                empty_length
                and (not mem["partial"])
                and run.steps
                and (not run.flagged)
                and (not policy.tainted)
                and (not self.project.get("save_uncertain"))
            ):
                mem["compact_empty_step"] = True
                project = self.project
                receipt = project.get("last_run") or {}
                pending = sum(t.get("status") != "done" for t in project.get("todos") or [])
                n = len(mem["files"])
                stale = (
                    not project.get("head")
                    or receipt.get("head") != project.get("head")
                    or receipt.get("complete") is not True
                    or receipt.get("unverified")
                    or receipt.get("timed_out")
                    or receipt.get("background")
                )
                if lang == "fr":
                    note += f" Fichiers touchés par les outils d’édition : {n}. Tâches ouvertes : {pending}. Isole la première exigence sans preuve. Ne répète aucune écriture. "
                    if stale:
                        note += "Aucun résultat de commande confirmé sur cette version."
                    elif receipt.get("ok") is False:
                        note += "La dernière commande a échoué. Vérifie la cause avant de poursuivre."
                else:
                    note += f" Files touched by editing tools: {n}. Open tasks: {pending}. Isolate the first unverified requirement. Do not replay a write. "
                    if stale:
                        note += "No confirmed command result on this revision."
                    elif receipt.get("ok") is False:
                        note += "The last command failed. Resolve the cause before continuing."
                # Refine the existing one-shot retry only. No Git probe, tool
                # dispatch, new gate, budget change or additional model turn.
                hint = graph_hint(interrupted=True)
                if hint:
                    note += " " + hint
            messages.append({"role": "user", "content": harness_note(note)})

        def inspect_unfinished_page(error):
            project = self.project
            made = project.get("made")
            missing = project.get("web_missing") or []
            inventory = self.tools.get("project_files")
            live = getattr(agent, "_live", None)
            if (
                not self.extra.get("new")
                or self.extra.get("attached")
                or project.get("base")
                or (not made)
                or (not missing)
                or mem.get("asset_recovery")
                or mem["partial"]
                or (error.status is not None)
                or error.retry_after
                or (error.kind not in ("timeout", "unreachable"))
                or (live and (live.streamed or live.buf))
                or run.flagged
                or policy.tainted
                or project.get("save_error")
                or project.get("save_uncertain")
                or policy.ran
                or (not inventory)
                or (inventory.origin != "project")
                or (inventory.kind != "read")
                or budget_left()
                or (policy.calls + 1 + len(missing) > policy.tool_calls)
                or (policy.wrote + len(missing) > policy.writes)
                or (policy.spent_s + (self.clock() - t0) + MIN_GENERATION_S > policy.session_s)
                or any(p in mem["files"] for p in missing)
                or (not callable(self.head))
                or (made[-1] != project.get("head"))
                or (self.head() != made[-1])
            ):
                return False
            if any(

                    step.error
                    or step.decision != "allow"
                    or step.arguments.get("append")
                    or (
                        step.tool
                        not in (
                            "todo_write",
                            "project_write",
                            "project_files",
                            "project_read",
                            "project_search",
                        )
                    )
                    for step in run.steps

            ):
                return False
            remember_effects()
            mem["asset_recovery"] = "inspect"
            call = {"name": "project_files", "arguments": {}}
            queue.append({**call, "gate": True, "inventory": True})
            pre_notes.append([])
            messages.append(
                {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": call}]}
            )
            return True

        def defer_generation(*, error=None):
            if hooks.cancel is not None and hooks.cancel.is_set():
                return finish("stopped", content)
            if error is not None:
                disconnected = error.kind != "timeout"
                mem["model_disconnects" if disconnected else "model_timeouts"] += 1
                mem["consecutive_timeouts"] += 1
                if not getattr(agent.llm, "RETRIES", 1):
                    if inspect_unfinished_page(error):
                        return pause(None, "continue")
                    return finish("timeout", MODEL_UNCERTAIN[lang])
                if mem["consecutive_timeouts"] >= MAX_GENERATION_STALLS:
                    return finish("timeout", (MODEL_DISCONNECTED if disconnected else MODEL_TIMEOUT)[lang])
                if policy.calls:
                    prepare_recovery()
            elif fresh:
                mem["short_segments"] += 1
                if mem["short_segments"] >= MAX_GENERATION_STALLS:
                    return finish("timeout", SEGMENT_TOO_SHORT[lang])
            return pause(None, "continue")

        serial_reads = False

        def prefetch() -> dict:
            nonlocal serial_reads
            if serial_reads:
                return {}
            batch = []
            for c in queue[:PARALLEL_MAX]:
                t = self.tools.get(c.get("name"))
                a = c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
                if (
                    t is None
                    or t.kind != "read"
                    or t.after is not None
                    or c.get("gate")
                    or (t.name == "todo_write")
                    or (c.get("cut") is not None)
                ):
                    break
                checked, err = extras.validate(t, a)
                if err or policy.confirm(t, checked):
                    break
                batch.append((c, t, checked))
            # A prefetched read has already run when extras.call charges it.
            # Leave any over-budget tail for normal serial admission.
            if len(batch) < 2 or policy.calls + len(batch) > policy.tool_calls:
                return {}

            def one(item):
                try:
                    return ("ok", item[1].run(item[2]))
                except Exception as e:
                    return ("err", e)

            # submit() can enqueue a read before failing to start its thread.
            # Release workers only after the whole batch was accepted. An
            # aborted batch runs no tools, so normal serial dispatch is safe.
            ready = threading.Event()
            accepted = False

            def gated(item):
                ready.wait()
                if accepted:
                    return one(item)
                return None

            with ThreadPoolExecutor(max_workers=len(batch)) as pool:
                try:
                    pending = [pool.submit(gated, item) for item in batch]
                    accepted = True
                except RuntimeError as exc:
                    if str(exc) != "can't start new thread":
                        raise
                    serial_reads = True
                    return {}
                finally:
                    ready.set()
                got = [future.result() for future in pending]
            mem["parallel"] += len(batch)
            return {id(c): r for (c, _, _), r in zip(batch, got, strict=True)}

        pre: dict = {}
        self.live.pop("misplaced_edit", None)
        self.live.pop("verified_page", None)
        unproven_page = repeated_call = None
        repeated_batches = 0
        delivery_receipt = None
        context_retries = 0
        retry_output = max_out
        while True:
            if hooks.cancel is not None and hooks.cancel.is_set():
                return finish("stopped", content)
            validated_batch = False
            read_ids = ()
            if not queue:
                if mem.get("asset_recovery") == "fill":
                    if self.head() != self.project.get("head"):
                        return finish("timeout", MODEL_UNCERTAIN[lang])
                    if not self.project.get("web_missing"):
                        mem["asset_recovery"] = "done"
                for said in self._steered(mem, box):
                    messages.append({"role": "user", "content": said})
                    mem["steers"] = [*mem["steers"], said][-STEER_MAX:]
                    mem["errors"], mem["fail_seen"] = ({}, [])
                    mem["idle"], mem["nudged"], mem["gates"], mem["todo_told"] = (0, False, 0, False)
                    mem["conts"], mem["partial"] = (0, "")
                    mem["steer_at"] = len(run.steps)
                    self.live.pop("misplaced_edit", None)
                    mem.pop("resume_effects", None)
                    mem.pop("resuming_empty", None)
                    mem.pop("compact_empty_step", None)
                    if mem.get("asset_recovery"):
                        mem["asset_recovery"] = "done"
                    unproven_page = repeated_call = None
                    repeated_batches = 0
                told = self._background_notes()
                if told:
                    messages.append({"role": "user", "content": harness_note(told)})
                if (
                    gen >= policy.max_steps
                    and (not policy.extended)
                    and (policy.extend_steps > 0)
                    and (gen - int(mem["wrote_at"]) <= EXTEND_RECENT)
                ):
                    policy.max_steps += int(policy.extend_steps)
                    policy.extended = True
                    mem["steps_told"] = policy.max_steps - gen
                    messages.append(
                        {
                            "role": "user",
                            "content": harness_note(STEPS_EXTENDED[lang].format(n=int(policy.extend_steps))),
                        }
                    )
                spent = budget_left()
                if spent:
                    return finish("budget", wrap_up("budget", why=spent))
                if reserve_page():
                    continue
                left_n = policy.max_steps - gen
                if (
                    self.extra.get("review_checkpoints")
                    and "project_run" in self.tools
                    and (not self.extra.get("page"))
                    and (not policy.tainted)
                    and (not policy.ask_runs)
                    and (not mem.get("resuming_empty"))
                ):
                    if review := work_evidence.review(self.project, mem, lang, gen, policy.max_steps):
                        messages.append({"role": "user", "content": harness_note(review)})
                guidance = delivery_note(left_n)
                if (
                    controller is None and not guidance
                    and left_n >= 2
                    and (policy.ran < policy.execs)
                    and ("project_run" in self.tools)
                    and (
                        not (
                            self.extra.get("page")
                            or run.flagged
                            or policy.tainted
                            or policy.ask_runs
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                            or mem.get("steer_seen")
                            or mem.get("delivered_at_limit")
                        )
                    )
                ):
                    guidance = work_evidence.red_baseline_prompt(
                        self.project, mem, lang
                    ) or work_evidence.contrast_prompt(self.project, mem, lang)
                reading = False
                if (
                    controller is None and not mem.get("read_checkpoint")
                    and len(run.steps) >= 6
                    and mem["files"]
                    and (
                        not (
                            self.extra.get("page")
                            or run.flagged
                            or policy.tainted
                            or policy.ask_runs
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                        )
                    )
                    and (left_n >= 2)
                    and (policy.ran < policy.execs)
                    and ("project_run" in self.tools)
                    and all(

                            step.tool == "project_read" and (not step.error) and (step.decision == "allow")
                            for step in run.steps[-6:]

                    )
                ):
                    reading = mem["read_checkpoint"] = True
                    guidance = (
                        guidance
                        + " "
                        + (
                            "Après ces lectures, vérifie la modification enregistrée avec un cas qui pourrait échouer. Si une exigence manque, corrige-la avant de conclure."
                            if lang == "fr"
                            else "After these reads, check the saved change with a case that could fail. Address any missing requirement before finishing."
                        )
                    ).strip()
                delivery_notice = ""
                check = getattr(self, "live", {}).get("git_check")
                if controller is not None:
                    # Only one source of optional Git guidance in the direct loop.
                    # Keep hard gates, scope checks and tool permissions intact.
                    if (direct_ok() and not guidance and left_n >= 2 and policy.ran < policy.execs
                            and not mem.get("resuming_empty") and not mem.get("finish_review")
                            and "project_run" in offered_names):
                        revision = self.project.get("head")
                        assertion, requested, verified = direct_state()
                        guidance = controller.advice(
                            head=revision, edited=bool(mem["files"] and revision
                                and (self.project.get("made") or [None])[-1] == revision),
                            failed=assertion, verified=verified, need_test=requested,
                            allow_check=self.live.get("pre_edit_allowed") is True,
                            checked=bool(self.project.get("check_evidence")),
                            fresh_run=bool(run.steps and run.steps[-1].tool == "project_run"),
                            pending=self.live.get("unsubmitted") or self.live.get("review_pending"),
                        )
                elif (
                    callable(check)
                    and (not (policy.tainted or policy.ask_runs or run.flagged or mem["partial"]))
                    and (not mem.get("steer_pending"))
                    and (not mem.get("resuming_empty"))
                ):
                    if (
                        gen
                        and "delivery_deadline" in self.live
                        and ("project_run" in self.tools)
                        and (
                            not (
                                self.extra.get("page")
                                or mem.get("steer_seen")
                                or mem.get("asset_recovery")
                                or mem.get("read_retry_only")
                                or mem.get("delivered_at_limit")
                            )
                        )
                        and delivery_clock.due(self.clock())
                    ):
                        delivery_notice = check()

                        def check(receipt=delivery_notice):
                            return receipt

                    if (
                        validating()
                        and self.live.get("repo_milestones") is True
                        and (not mem.get("steer_seen"))
                        and (not guidance)
                        and (not mem.get("asset_recovery"))
                    ):
                        note = ""
                        if (
                            not mem.get("delivered_at_limit")
                            and left_n >= 2
                            and (policy.ran < policy.execs)
                            and ("project_run" in self.tools)
                        ):
                            if (run.steps and run.steps[-1].tool == "project_run"
                                    and run.steps[-1].decision == "allow"
                                    and not (run.steps[-1].flags or run.steps[-1].error)):
                                guidance = drift.review(
                                    self.project, mem, gen, self.live.get("unsubmitted")
                                ) or work_evidence.behavior_probe(
                                    self.project, mem, lang=lang,
                                    scopes=probe_scopes if (
                                        not resume and not delivery_notice and policy.end_gates > 0
                                        and not policy.capped(self.tools["project_run"])
                                        and mem["runs_idle"] < policy.runs_idle[1]
                                        and not (box and box.waiting())
                                        and not (hooks.cancel is not None and hooks.cancel.is_set())
                                    ) else None,
                                )
                                if (not guidance and not resume and not delivery_notice
                                        and self.live.get("pre_edit_allowed") is True
                                        and self.live.get("retain_repository_context") is True
                                        and "project_output" in self.tools and not policy.capped(self.tools["project_run"])):
                                    # Reuse the native-save proof from submission_review.
                                    # A reminder on an ordinary model turn costs no new gate.
                                    revised = bool(
                                        first_review_head and revised_delivery_head
                                        and revised_delivery_head != first_review_head
                                        and revised_delivery_head == self.project.get("head")
                                        and not (mem.get("refreshed_review") or mem.get("after_commit_review")
                                                 or mem.get("git_after_repair") or mem.get("cuts"))
                                        and mem["gates"] < policy.end_gates
                                        and mem["runs_idle"] < policy.runs_idle[1] and not budget_left()
                                        and not (box and box.waiting())
                                        and not (hooks.cancel and hooks.cancel.is_set())
                                    )
                                    guidance = work_evidence.review_test_progress(
                                        self.project, mem, self.live.get("unsubmitted"), revised=revised
                                    )
                                    if (not guidance and repeat_failure and repeat_notice_at == gen
                                            and repeat_revision == self.project.get("head")
                                            and mem["gates"] < policy.end_gates
                                            and mem["runs_idle"] < policy.runs_idle[1] and not budget_left()
                                            and not (box and box.waiting())
                                            and not (hooks.cancel and hooks.cancel.is_set())):
                                        guidance = _repeat_risk_note(
                                            self.project, mem, repeat_failure, self.live.get("idle_review"), lang
                                        )
                                        if guidance:
                                            mem["repeat_risk_notice"] = 1
                                    if (not guidance and git_read_pair and git_read_pair[0] == gen
                                            and git_read_pair[2] == self.project.get("head")
                                            and mem["gates"] < policy.end_gates
                                            and mem["runs_idle"] < policy.runs_idle[1] and not budget_left()
                                            and not (box and box.waiting())
                                            and not (hooks.cancel and hooks.cancel.is_set())):
                                        guidance = _stale_review_note(
                                            self.project, mem, self.live.get("idle_review"), lang
                                        )
                                        if guidance:
                                            advised_read = git_read_pair[1:3]
                            if not guidance:
                                note = work_evidence.repo_transition(self.project, mem)
                            if (
                                not guidance and not note
                                and run.steps
                                and (run.steps[-1].decision == "allow")
                                and (not (run.steps[-1].flags or run.steps[-1].error))
                            ):
                                if (run.steps[-1].tool == "project_run" and not resume and not delivery_notice
                                        and not policy.capped(self.tools["project_run"])
                                        and mem["runs_idle"] < policy.runs_idle[1]
                                        and not (box and box.waiting())
                                        and not (hooks.cancel is not None and hooks.cancel.is_set())):
                                    guidance = demonstrations.hint(self.project, mem, gen, lang)
                                if not guidance:
                                    guidance = work_evidence.first_check_hint(
                                        self.project, mem, gen, run.steps[-1].tool
                                    )
                        if guidance:
                            mem.pop("inspection_due", None)
                        elif note:
                            mem.pop("inspection_due", None)
                            notice = check()
                            if notice == work_evidence.NO_LOCAL_COMMIT:
                                note = work_evidence.inspection_review(self.project, mem, notice, gen) or note
                                guidance = work_evidence.git_progress(notice, note)
                            elif notice:
                                # Keep independent repair guidance when Git needs attention,
                                # without advising a commit from an unverified base.
                                phase = mem.get("last_repo_transition")
                                guidance = (work_evidence.git_progress(notice, note)
                                            if phase in ("stale", "repair") else notice)
                            elif work_evidence.current_test(self.project, self.project.get("head")):
                                if mem.get("acknowledged_commit") != self.project.get("head"):
                                    mem["acknowledged_commit"] = self.project.get("head")
                                    guidance = "Local commit found. Check the remaining requirements and report any limitations. Do not create a duplicate commit."
                            else:
                                guidance = work_evidence.git_progress(notice, note)
                        else:
                            note = work_evidence.inspection_step(self.project, mem)
                            inspection = bool(note)
                            if note:
                                repeated = mem.pop("filter_due", None)
                                if repeated and self.project.get("head") == mem.get("filter_head"):
                                    note = (
                                        f"{repeated[0]} of the last {repeated[1]} filtered views only repeated source lines already seen. Change strategy. "
                                        + note
                                    )
                                mem["inspection_prompts"] = mem.get("inspection_prompts", 0) + 1
                            else:
                                note = work_evidence.repository_step(self.project, mem, gen)
                            if note:
                                notice = check()
                                if inspection:
                                    note = work_evidence.inspection_review(self.project, mem, notice, gen) or note
                                guidance = work_evidence.git_progress(notice, note)
                        if guidance:
                            mem["next_repo_step"] = max(mem.get("next_repo_step", 0), gen + 5)
                    remaining = min(policy.execs - policy.ran, left_n)
                    milestone = "final" if remaining <= 6 else "early" if remaining <= 12 or gen >= 24 else ""
                    if (
                        reading
                        and mem.get("runs_idle", 0) < policy.runs_idle[1]
                        and (not milestone or mem.get("git_" + milestone))
                    ):
                        milestone = "inspection"
                    if (
                        (not guidance or reading)
                        and milestone
                        and (remaining >= 2)
                        and (not mem.get("git_" + milestone))
                    ):
                        mem["git_" + milestone] = True
                        if notice := check():
                            limit = (
                                f"At most {remaining} more single-command steps. " if remaining <= 12 else ""
                            )
                            guidance = " ".join(
                                filter(
                                    None,
                                    [
                                        guidance,
                                        notice,
                                        limit
                                        + "Prioritize a working patch now. Use project_read for inspection. Check the diff, test, and follow the user's Git instructions. Never stage unrelated files. Report any remaining limitations.",
                                    ],
                                )
                            )
                if (
                    validating()
                    and self.live.get("repo_milestones") is True
                    and callable(check)
                    and (
                        not (
                            mem.get("coverage_told")
                            or mem.get("resuming_empty")
                            or mem.get("steer_pending")
                            or mem.get("steer_seen")
                            or mem["partial"]
                            or mem.get("delivered_at_limit")
                        )
                    )
                    and (left_n > 2)
                    and (policy.ran < policy.execs)
                    and ("project_run" in self.tools)
                    and work_evidence.focused_scope(self.project, self.project.get("head"))
                ):
                    mem["coverage_told"] = True
                    note = (
                        "Seul le test ciblé a réussi. Si la demande le permet, vérifie le module de test entier pour détecter les régressions avant la livraison."
                        if lang == "fr"
                        else "Only the focused test has passed. If in scope, check the enclosing test module for regressions before delivery."
                    )
                    guidance = (note + " " + guidance).strip()
                if (
                    gen
                    and mem.get("steps_told") != left_n
                    and (
                        left_n == STEPS_LAST < policy.max_steps // 2
                        or (
                            left_n == policy.max_steps // 2 and policy.max_steps >= 16 and (not policy.extended)
                        )
                    )
                ):
                    mem["steps_told"] = left_n
                    guidance = (STEPS_LEFT[lang].format(n=left_n) + " " + guidance).strip()
                # One opt-in advisory on a normal turn. Never replace existing guidance,
                # solicit an extra response, or let a forecast authorize any operation.
                if (self.live.get("hybrid_router") is not None and not guidance and left_n > 2
                        and not mem.get("hybrid_seen") and not mem.get("resuming_empty")
                        and not mem.get("files") and "project_edit" in offered_names
                        and run.steps and run.steps[-1].tool == "project_read"
                        and len({s.arguments.get("path") for s in run.steps if s.tool == "project_read"
                                 and isinstance(s.arguments.get("path"), str)}) >= 2):
                    mem["hybrid_seen"] = True
                    guidance = graph_hint(interrupted=False)
                if guidance:
                    row = {"role": "user", "content": harness_note(guidance)}
                    messages.append(row)
                    if validating() and self.live.get("repo_milestones") is True and callable(check):
                        reminders[id(row)] = (row, row["content"])
                recent = mem["speed"][-3:]
                est = (
                    MIN_GENERATION_S
                    if fresh or not recent
                    else max(MIN_GENERATION_S, 1.3 * sum(recent) / len(recent))
                )
                if self.clock() + est > segment_end:
                    return defer_generation()
                if not context_retries:
                    think = self.thinking and (not mem.get("plain", False)) and models.work_reasoning(agent.llm)
                handoffs = mem["compact"]["n"]
                with compaction.progress(hooks.on_status) as mark:
                    prompt, room = fit(think, mark)
                room = min(room, retry_output)
                if window and room < OUT_MIN:
                    if reserve_page(context_full=True):
                        continue
                    return finish("budget", wrap_up("budget", why=CONTEXT_FULL[lang]))
                t_gen = self.clock()
                if mem["compact"]["n"] != handoffs and t_gen + MIN_GENERATION_S > segment_end:
                    return defer_generation()
                try:
                    if pre_edit_rendered:
                        mem["pre_edit_hint"] = 1
                    out, stream = generate(prompt, think, hard_end, room)
                except EndpointError as e:
                    if e.kind in ("context_full", "context_too_long") and context_retries < MAX_CONTEXT_RETRIES:
                        gap_chars = context_gap(e, prompt, room + MARGIN)
                        measured = all(type(n) is int and 0 < n <= 10**9 for n in (e.context, e.input_tokens))
                        if measured:
                            window = min(window or e.context, e.context)
                            mem["context_limit"], mem["measured_at"] = (window, gen)
                            mem["cpt"] = round(min(4.5, max(1.5, len(prompt) / e.input_tokens)), 3)
                            spare = window - e.input_tokens - MARGIN
                            if OUT_MIN <= spare < room:
                                retry_output = spare
                                context_retries += 1
                                run.shrunk += 1
                                continue
                            short = room_for(prompt) < room
                        else:
                            short = window and cpt() > 1.5
                            if short:
                                mem["cpt"] = round(max(1.5, cpt() * 0.8), 3)
                        changed = shrink_messages(messages, turn_at, gap_chars=gap_chars, thinking=think)
                        if not changed and short and (not measured) and (room_for(prompt) >= room):
                            retry_output = max(OUT_MIN, room // 2)
                            short = retry_output < room
                        if changed or short:
                            context_retries += 1
                            run.shrunk += 1
                            continue
                    if e.kind == "timeout" or (
                        policy.calls
                        and e.kind in ("unreachable", "server")
                        and (e.status in (None, 500, 502, 503, 504))
                    ):
                        return defer_generation(error=e)
                    raise
                if hooks.cancel is not None and hooks.cancel.is_set():
                    return finish("stopped", content)
                if not gen and callable(self.live.get("shown")):
                    body = str(messages[turn_at].get("content") or "")
                    try:
                        self.live["shown"](body[ask_n:] if type(ask_n) is int and ask_n > 0 else body)
                    except Exception:
                        pass
                context_retries = 0
                retry_output = max_out
                mem["consecutive_timeouts"] = mem["short_segments"] = 0
                mem.pop("plain", None)
                fresh = False
                mem["speed"] = [*mem["speed"][-4:], round(self.clock() - t_gen, 1)]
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
                            or not 1 <= len(native.calls) <= cfg.max_calls_per_step):
                        broken_batch = True
                    parsed = {"reasoning": "", "content": "",
                              "tool_calls": [] if broken_batch else list(native.calls)}
                    parse_error = bool(broken_batch)
                elif example:
                    parsed, parse_error = ({"reasoning": "", "content": text, "tool_calls": []}, False)
                else:
                    parsed, parse_error = parse_step(text, truncated=limit_hit)
                if mem.pop("read_retry_only", False) and (not broken_batch):
                    proposed = parsed["tool_calls"]
                    args = proposed[0]["arguments"] if len(proposed) == 1 else {}
                    reader = self.tools.get("project_read")
                    if (
                        limit_hit
                        or parse_error
                        or out.get("cut_call")
                        or parsed["content"].strip()
                        or (len(proposed) != 1)
                        or (proposed[0]["name"] != "project_read")
                        or (not isinstance(args, dict))
                        or (set(args) != {"path"})
                        or (not isinstance(args["path"], str))
                        or (not args["path"].strip())
                        or (getattr(reader, "origin", "") != "project")
                        or (reader.kind != "read")
                        or policy.tainted
                        or policy.ask_runs
                        or run.flagged
                    ):
                        # Keep the path-only contract. A provider can still produce an otherwise
                        # valid ranged read under the narrower repair schema. Never execute it,
                        # discard it and request an explicit fresh path-only read once in Git.
                        if (
                            not mem.get("read_schema_retry") and not mem.get("opening_read")
                            and callable(self.live.get("git_check"))
                            and not (mem.get("steer_pending") or mem.get("resuming_empty"))
                            and not (limit_hit or parse_error or out.get("cut_call") or parsed["content"].strip())
                            and len(proposed) == 1 and proposed[0]["name"] == "project_read"
                            and isinstance(args, dict) and "path" in args
                            and isinstance(args["path"], str) and args["path"].strip()
                            and {"path"} < set(args) <= {"path", "start", "to_line"}
                            and all(type(v) is int and v >= 1 for k, v in args.items() if k != "path")
                            and args.get("start", 1) <= args.get("to_line", args.get("start", 1))
                            and getattr(reader, "origin", "") == "project" and reader.kind == "read"
                            and not (run.flagged or policy.tainted or policy.ask_runs or policy.capped(reader))
                            and not self.extra.get("page")
                        ):
                            mem["read_schema_retry"] = 1
                            mem["read_retry_only"] = True
                            mem["read_retry_used"] = True
                            gen += 1
                            if stream is not None and stream.streamed and hooks.on_reset:
                                agent._reset("tool")
                            note = (
                                "Lecture non exécutée. Pour cette reprise, retire start et to_line. "
                                "Envoie un seul project_read avec le chemin path uniquement."
                                if lang == "fr"
                                else "Read not executed. Remove start and to_line on this retry. "
                                "Send one project_read with path only."
                            )
                            messages.append({"role": "assistant", "content": ""})
                            messages.append({"role": "user", "content": harness_note(note)})
                            continue
                        return finish("empty_output", reflexion.EMPTY_RESULT[lang], "restricted_read")
                if parsed["reasoning"]:
                    agent._thought(run, parsed["reasoning"], stream, t_gen)
                calls = parsed["tool_calls"][: cfg.max_calls_per_step]
                said = parsed["content"]
                answer = text.split("</think>", 1)[-1]
                dangling = cut_call(answer) if limit_hit else None
                native_cut = out.get("cut_call") if limit_hit and dangling is None else None
                if isinstance(native_cut, dict):
                    dangling = {
                        "at": len(answer),
                        "name": str(native_cut.get("name") or ""),
                        "path": str(native_cut.get("path") or ""),
                    }
                elif broken_batch:
                    mem["malformed_n"] += 1
                    issue = out.get("batch_issue")
                    extra_retry = (
                        mem["malformed"] == MALFORMED_MAX
                        and (not mem.get("native_grace_used"))
                        and callable(self.live.get("git_check"))
                        and (not (policy.tainted or policy.ask_runs or run.flagged))
                        and (not (mem.get("resuming_empty") or mem.get("steer_pending")))
                        and isinstance(issue, dict)
                        and (
                            issue.get("kind") in ("edit", "read_cli", "overflow", "mixed_actions")
                            or (issue.get("kind") == "commit" and issue.get("single_commit") is True
                                and issue.get("commit_problem") in ("fields", "count", "duplicate", "path", "title")
                                and "project_commit" in self.tools)
                        )
                    )
                    single = (
                        isinstance(issue, dict)
                        and issue.get("single_read") is True
                        and (issue.get("kind") in ("read_cli", "read_hosted"))
                    )
                    reader = self.tools.get("project_read")
                    reads_only = (
                        single
                        and mem["malformed"] >= MALFORMED_MAX
                        and mem.get("last_bad_read")
                        and (
                            not (
                                mem.get("read_retry_used")
                                or mem.get("steer_pending")
                                or mem.get("resuming_empty")
                            )
                        )
                        and (not (policy.tainted or policy.ask_runs or run.flagged or self.extra.get("page")))
                        and (getattr(reader, "origin", "") == "project")
                        and (reader.kind == "read")
                        and (not policy.capped(reader))
                    )
                    operation = issue.get("saved_operation") if isinstance(issue, dict) else None
                    checkpoint_read = (
                        operation in ("project_edit", "project_write", "project_run")
                        and mem["malformed"] == MALFORMED_MAX
                        and mem.get("last_bad_operation") == operation
                        and not (mem.get("read_retry_used") or mem.get("steer_pending")
                                 or mem.get("resuming_empty") or mem.get("checkpoint_read"))
                        and not (policy.tainted or policy.ask_runs or run.flagged or self.extra.get("page"))
                        and not callable(self.live.get("git_check"))
                        and getattr(reader, "origin", "") == "project" and reader.kind == "read"
                        and not policy.capped(reader)
                    )
                    # A schema error and a grouping error can alternate before
                    # the first file is inspected. Once ordinary repair is spent,
                    # narrow the interface for one new read. No batch is salvaged.
                    kind = issue.get("kind") if isinstance(issue, dict) else None
                    if not mem["malformed"]:
                        opening_errors.clear()
                    opening_errors.add(kind if kind in ("mixed_actions", "schema") else "other")
                    opening = self.live.get("opening_read")
                    last = self.project.get("last_run") or {}
                    rescue = (
                        not extra_retry and not reads_only and mem["malformed"] >= MALFORMED_MAX
                        and opening_errors == {"mixed_actions", "schema"} and callable(opening) and validating()
                        and self.live.get("repo_milestones") is True and callable(self.live.get("git_check"))
                        and out.get("native_transport") is True and not limit_hit and not resume
                        and not budget_left() and not policy.wrote and policy.ran > 0
                        and not (mem["runs_refused"] or mem["gates"] or mem["cuts"] or self.project.get("made")
                                 or self.project.get("external_revision_seen")
                                 or self.project.get("save_error") or self.project.get("save_uncertain")
                                 or self.project.get("check_evidence") or self.project.get("script_diagnostic")
                                 or mem.get("read_retry_used") or mem.get("steer_pending") or mem.get("steer_seen")
                                 or mem.get("resuming_empty") or mem.get("partial") or mem.get("opening_read")
                                 or mem.get("asset_recovery") or (box and box.waiting())
                                 or (hooks.cancel and hooks.cancel.is_set()))
                        and getattr(reader, "origin", "") == "project" and reader.kind == "read"
                        and reader.read_only and reader.sandboxed and not policy.capped(reader)
                        and last.get("head") and last["head"] == self.project.get("head")
                        and last.get("complete") is True and last.get("ok") is True
                        and type(last.get("exit")) is int and last["exit"] == 0
                        and not any(last.get(k) for k in ("timed_out", "unverified", "background",
                                                          "changed_during_run", "capture_incomplete"))
                        and opening() is True
                    )
                    if rescue:
                        mem["opening_read"] = 1
                        reads_only = True
                    mem["last_bad_operation"] = operation
                    if checkpoint_read:
                        mem["checkpoint_read"] = 1
                        reads_only = True
                    mem["last_bad_read"] = single
                    if mem["malformed"] < MALFORMED_MAX or extra_retry or reads_only:
                        if reads_only:
                            mem["read_retry_only"] = True
                            if not extra_retry:
                                mem["read_retry_used"] = True
                        if extra_retry:
                            mem["native_grace_used"] = True
                        mem["malformed"] += 1
                        gen += 1
                        if stream is not None and stream.streamed and hooks.on_reset:
                            agent._reset("tool")
                        messages.append(
                            {"role": "assistant", "content": "", "reasoning_content": parsed["reasoning"]}
                        )
                        retry_note = _native_retry(issue, lang)
                        if reads_only:
                            retry_note = (
                                "Lectures refusées. Rien n’a été exécuté. Renvoie un unique project_read avec le seul argument path, sans bornes ni autre action."
                                if lang == "fr"
                                else "Those reads were rejected. Nothing ran. Send exactly one project_read with only the path argument. No range or other action."
                            )
                        if rescue:
                            retry_note = (
                                "Les groupes refusés n’ont pas été exécutés. Pour reprendre, choisis une seule "
                                "lecture project_read avec le seul argument path. Aucune autre action."
                                if lang == "fr" else
                                "Rejected batches did not run. Choose one new project_read with path only "
                                "to inspect a relevant file. No other action."
                            )
                        elif checkpoint_read:
                            retry_note = (
                                "Les deux opérations ont été refusées. Aucun de ces appels n’a été exécuté. "
                                "Relis le travail enregistré avec un seul project_read et son argument path."
                                if lang == "fr" else
                                "Neither rejected operation ran. Re-establish the saved state with one fresh "
                                "project_read using only path. Do not retry the discarded batch."
                            )
                        elif extra_retry and not reads_only:
                            retry_note += (
                                " Aucun des deux derniers lots n’a été exécuté. Envoie un seul appel valide, sans action supplémentaire."
                                if lang == "fr"
                                else " Neither of the last two batches ran. Send exactly one valid call, with no other actions."
                            )
                        messages.append({"role": "user", "content": harness_note(retry_note)})
                        continue
                    detail = "invalid_read" if isinstance(issue, dict) and issue.get("kind") in (
                        "read_cli", "read_hosted"
                    ) else "invalid_batch"
                    return finish("empty_output", reflexion.EMPTY_RESULT[lang], detail)
                if dangling is not None:
                    calls = []
                    prior, broken = parse_step(answer[: dangling["at"]], truncated=True)
                    said = prior["content"] if not broken else ""
                    earlier = prior["tool_calls"]
                    if (
                        len(earlier) == 1
                        and earlier[0]["name"] == dangling["name"] == "project_write"
                        and (getattr(self.tools.get("project_write"), "origin", "") == "project")
                        and dangling["path"]
                        and (earlier[0]["arguments"].get("path") != dangling["path"])
                        and (not earlier[0]["arguments"].get("append"))
                    ):
                        calls = earlier
                content = guard.redact(said)
                if (
                    not calls
                    and said
                    and (dangling is None)
                    and (not example)
                    and (not out.get("native_transport"))
                ):
                    got, before, note = repair.salvage_calls(said, offered_names, flagged=run.flagged)
                    if got:
                        calls, content, said = (got[: cfg.max_calls_per_step], guard.redact(before), before)
                calls, pre_notes = agent._repair_calls(calls, offered_names, ctx)
                gen += 1
                if dangling is not None:
                    mem["cuts"] += 1
                    used = int(out.get("completion_tokens") or 0)
                    name = repair.resolve_tool(dangling["name"], offered_names)[0] if dangling["name"] else ""
                    if name in self.tools:
                        calls.append(
                            {
                                "name": name,
                                "arguments": {"path": dangling["path"]} if dangling["path"] else {},
                                "cut": used,
                            }
                        )
                        pre_notes.append([])
                    elif not calls:
                        if stream is not None and stream.streamed and hooks.on_reset:
                            agent._reset("tool")
                        messages.append(
                            {"role": "assistant", "content": said, "reasoning_content": parsed["reasoning"]}
                        )
                        messages.append(
                            {"role": "user", "content": harness_note(CUT_NOTE[lang].format(tokens=used))}
                        )
                        continue
                if calls:
                    mem["malformed"] = 0
                elif not example and dangling is None and ((bad := _CALL_OPEN.search(answer)) is not None):
                    mem["malformed_n"] += 1
                    said = answer[: bad.start()].strip()
                    content = guard.redact(said)
                    if mem["malformed"] < MALFORMED_MAX:
                        mem["malformed"] += 1
                        if stream is not None and stream.streamed and hooks.on_reset:
                            agent._reset("tool")
                        messages.append(
                            {"role": "assistant", "content": said, "reasoning_content": parsed["reasoning"]}
                        )
                        messages.append({"role": "user", "content": harness_note(MALFORMED[lang])})
                        continue
                resuming_empty = mem.pop("resuming_empty", False)
                if not calls:
                    incomplete = (
                        mem["partial"]
                        or self.project.get("web_missing")
                        or (self.extra.get("new") and (not self.project.get("made")))
                        or any(t.get("status") != "done" for t in self.project.get("todos") or [])
                    )
                    reason = out.get("finish_reason")
                    if not content.strip() and (
                        resuming_empty
                        or reason in ("length", "think_budget")
                        or (incomplete and reason in (None, "stop"))
                    ):
                        if (direct_ok() and reason == "length" and run.steps and not budget_left()
                                and not (dangling or parse_error or broken_batch or out.get("cut_call"))
                                and self.live.get("pre_edit_allowed") is True and gen < policy.max_steps
                                and not mem.get("finish_review") and not mem.get("delivery_review")
                                and not self.project.get("external_revision_seen")):
                            assertion, requested, verified = direct_state()
                            repair = controller.interrupted(
                                edited=bool(mem["files"] or self.project.get("made")),
                                assertion=assertion, verified=verified, requested=requested,
                                second=resuming_empty,
                            )
                            if repair:
                                remember_effects()
                                mem["plain"] = mem["resuming_empty"] = mem["compact_empty_step"] = True
                                messages.append({"role": "user", "content": harness_note(repair)})
                                continue
                        if resuming_empty or budget_left():
                            written = [p for p, did in mem["files"].items() if did != "delete"]
                            shown = ", ".join(written[-4:]) + (" …" if len(written) > 4 else "")
                            return finish(
                                "empty_output",
                                EMPTY_AFTER_WRITES[lang].format(files=shown)
                                if written
                                else reflexion.EMPTY_RESULT[lang],
                            )
                        mem["plain"] = mem["resuming_empty"] = True
                        prepare_recovery(empty_length=reason == "length")
                        continue
                    messages.append(
                        {"role": "assistant", "content": said, "reasoning_content": parsed["reasoning"]}
                    )
                    if limit_hit and content.strip() and (mem["conts"] < CONTINUE_MAX):
                        mem["conts"] += 1
                        mem["partial"] = join_cut(mem["partial"], content)
                        messages.append({"role": "user", "content": harness_note(CONTINUE[lang])})
                        continue
                    if mem["partial"]:
                        content, mem["partial"] = (join_cut(mem["partial"], content), "")
                    if mem["steer_pending"] or (box is not None and box.waiting()):
                        continue
                    gate = self._gate(mem, budget_left(), unproven_page)
                    # A new failure can veto closing just once, after the ordinary
                    # reminders. Never queue a command or extend the run's limits.
                    if (
                        gate is None and validating() and not (resume or limit_hit or budget_left())
                        and (late := self._late_failure_note(mem, failed_observations, last_gate_serial, hooks.cancel))
                    ):
                        gate = ("note", late)
                    if (
                        gate is None
                        and validating()
                        and (policy.ran < policy.execs)
                        and (self.live.get("repo_milestones") is True)
                        and ("project_run" in self.tools)
                        and (mem["gates"] < policy.end_gates)
                        and (mem["runs_idle"] < policy.runs_idle[1])
                        and (
                            not (
                                resume
                                or budget_left()
                                or policy.capped(self.tools["project_run"])
                                or (hooks.cancel and hooks.cancel.is_set())
                            )
                        )
                        and (
                            review := work_evidence.missing_delivery(
                                self.project, mem, self.live.get("git_check"), self.live.get("review_pending")
                            )
                        )
                    ):
                        mem["delivery_review"] = 1
                        gate = ("note", review)
                    if (gate is None or gate[0] == "note") and (review := submission_review()):
                        gate = ("note", (gate[1] + " " if gate else "") + review)
                    if gate is None:
                        if limit_hit:
                            # The last chunk is still a fragment. Retain the text,
                            # but never report a completed answer or replay a tool.
                            return finish("budget", content, "partial_text")
                        return finish("answer", content)
                    last_gate_serial = self.project.get("check_serial", 0)
                    mem["gates"] += 1
                    if gate[0] in ("rerun", "check"):
                        call = (
                            {"name": "project_run", "arguments": {"command": gate[1]}}
                            if gate[0] == "rerun"
                            else {"name": "check_page", "arguments": {}}
                        )
                        if gate[0] == "rerun" and (directory := mem.pop("retry_directory", "")):
                            call["arguments"]["directory"] = directory
                        queue = [{**call, "gate": True}]
                        pre_notes = [[]]
                        messages.append(
                            {
                                "role": "assistant",
                                "content": "",
                                "tool_calls": [{"type": "function", "function": dict(call)}],
                            }
                        )
                    else:
                        if hooks.on_reset and stream is not None and stream.streamed:
                            agent._reset("check")
                        messages.append({"role": "user", "content": harness_note(gate[1])})
                    continue
                mem["partial"] = ""
                if stream is not None and stream.streamed and hooks.on_reset:
                    agent._reset("tool")
                messages.append(
                    {
                        "role": "assistant",
                        "content": (native.annotation if isinstance(native, NativeCalls)
                                    and direct_ok() and not any(pre_notes) and not mem.get("read_retry_only")
                                    else said),
                        "reasoning_content": parsed["reasoning"],
                        "tool_calls": [
                            {
                                **({"id": f"bird_{gen}_{idx}"} if isinstance(native, NativeCalls) else {}),
                                "type": "function",
                                "function": {"name": c["name"], "arguments": c.get("arguments")},
                            }
                            for idx, c in enumerate(calls)
                        ],
                    }
                )
                validated_batch = (
                    out.get("native_transport") is True
                    and not (parse_error or limit_hit or dangling or broken_batch or any(pre_notes))
                    and len(calls) == len(parsed["tool_calls"])
                )
                # Keep native read receipts paired before rendering. The
                # wire adapter fills in missing ids later, after retention
                # checks. Never adopt a provider id or reconstruct on resume.
                if (validated_batch and isinstance(native, NativeCalls)
                        and self.live.get("output_pages") is True
                        and all(c["name"] == "project_read" for c in calls)):
                    read_ids = tuple(item["id"] for item in messages[-1]["tool_calls"])
                queue = copy.deepcopy(calls)
                pre_notes = list(pre_notes) + [[] for _ in range(len(queue) - len(pre_notes))]
                progress = False
                for c in () if validating() else queue:
                    tgt = _target(c["name"], c.get("arguments") or {})
                    if tgt not in mem["targets"]:
                        mem["targets"].append(tgt)
                        progress = True
                mem["idle"] = 0 if progress else mem["idle"] + 1
            wrote_now = False
            batch_size, refused_checks = (len(queue), 0)
            observe_turn = validated_batch and direct_ok()
            turn_actions, turn_results = [], []
            turn_changed = turn_failed = review_before_stop = False
            unit_streak = 0
            # One generation, not one decision per file. Never carry partial
            # counts across a pause, a mixed batch or a subsequent generation.
            read_batch = (
                work_evidence.ReadBatch(batch_size)
                if not resume and 2 <= batch_size <= 3 and all(c["name"] == "project_read" for c in queue)
                else None
            )
            pending_read_stop = 0
            while queue:
                if hooks.cancel is not None and hooks.cancel.is_set():
                    return finish("stopped", content)
                c = queue[0]
                name, args = (c["name"], c.get("arguments") if isinstance(c.get("arguments"), dict) else {})
                if name != "check_page" or c.get("gate") or mem.get("steer_seen"):
                    self.live.pop("verified_page", None)
                tool = self.tools.get(name)
                if c.get("inventory") and (
                    not tool
                    or tool.origin != "project"
                    or tool.kind != "read"
                    or (self.head() != self.project.get("head"))
                ):
                    return finish("timeout", MODEL_UNCERTAIN[lang])
                now = self.clock()
                if (
                    tool is not None
                    and (not fresh)
                    and (now > segment_end or now + self._call_time(tool, args) > hard_end)
                ):
                    return pause(None, "continue")
                fixes = pre_notes.pop(0) if pre_notes else []
                if mem.get("asset_recovery") == "fill" and name != "todo_write":
                    if (
                        name != "project_write"
                        or args.get("append")
                        or (not tool)
                        or (tool.origin != "project")
                        or (args.get("path") not in self.project.get("web_missing", ()))
                    ):
                        queue.pop(0)
                        messages.append(
                            {"role": "tool", "content": "Not run. Only create the missing local assets."}
                        )
                        continue
                    if self.head() != self.project.get("head"):
                        return finish("timeout", MODEL_UNCERTAIN[lang])
                if c.get("cut") is not None and tool is not None:
                    queue.pop(0)
                    where = f" for {args['path']}" if args.get("path") else ""
                    told = (
                        CUT_WRITE.format(tokens=c["cut"], tool=name, where=where, lines=CUT_SKELETON)
                        if tool.kind == "write"
                        else CUT_CALL.format(tokens=c["cut"], tool=name)
                    )
                    n = mem["tool_errors"][name + ":cut"] = mem["tool_errors"].get(name + ":cut", 0) + 1
                    if n >= SAME_TOOL_ERROR:
                        told += STOP_RETRY.format(tool=name, n=n, hint=RETRY_HINTS.get(name, RETRY_HINTS[""]))
                    messages.append({"role": "tool", "content": told})
                    continue
                if tool is None:
                    queue.pop(0)
                    near = ", ".join(nearest_tools(name, self.tools))
                    messages.append(
                        {
                            "role": "tool",
                            "content": f"Error: there is no tool {name!r} here; tools must be called by their exact name. Nearest tools: {near}. Use one of them, or go on without it.",
                        }
                    )
                    continue
                if _abbreviated(name, args):
                    queue.pop(0)
                    messages.append({"role": "tool", "content": STUB_REFUSED})
                    mem["plain"] = True
                    continue
                if (
                    mem.get("resume_effects")
                    and forced is None
                    and (not c.get("gate"))
                    and (_effect_key(name, args) in mem["resume_effects"])
                ):
                    queue.pop(0)
                    if tool.kind == "write":
                        mem["artifact_reminder_head"] = self.project.get("head")
                    if tool.kind == "exec" or name == "check_page":
                        _refuse_run(mem, "refused_resume", decisions)
                    messages.append(
                        {
                            "role": "tool",
                            "content": "Already attempted before the interruption. Not run again. Inspect the saved state or use the previous result. Continue with the remaining work.",
                        }
                    )
                    continue
                head = self.head() if callable(self.head) else None
                if (
                    name == "check_page"
                    and tool.origin == "project"
                    and (stop := browser_retry_stop(self.project.get("last_page") or {}, head, args))
                ):
                    queue.pop(0)
                    _refuse_run(mem, "refused_browser_retry", decisions)
                    refused_checks += 1
                    messages.append({"role": "tool", "content": "Not rerun. " + stop})
                    continue
                if name == "project_read" and tool.origin == "project" and self.live.get("misplaced_edit"):
                    checked, error = extras.validate(tool, args)
                    if not error and (hint := redundant_read(checked, head)):
                        queue.pop(0)
                        pre.pop(id(c), None)
                        messages.append(
                            {
                                "role": "tool",
                                "content": guard.wrap_untrusted(guard.defang(guard.redact(hint)), lang),
                            }
                        )
                        continue
                key = _call_key(name, args)
                # Git staging and commit can change a read-only observation
                # without changing any source files. Keep the original effect
                # keys for resume, permissions and mutations. Do not clear the
                # global idle counter, test evidence or other history.
                if (name == "project_run" and tool.origin == "project"
                        and not args.get("background") and args.get("directory") in (None, "", ".")
                        and (scope := _git_observation(args.get("command")))
                        and callable(position := self.live.get(scope))):
                    epoch = position()
                    if type(epoch) is int and epoch > 0:
                        key += f":review:{epoch}"
                if (
                    name == "check_page"
                    and repeated_call == (key, head)
                    and (not c.get("gate"))
                    and (self.project.get("last_page") is unproven_page)
                ):
                    queue.pop(0)
                    _refuse_run(mem, "refused_browser_incomplete", decisions)
                    refused_checks += 1
                    messages.append(
                        {
                            "role": "tool",
                            "content": "Not rerun. Send a corrected check only, or conclude with what is not verified.",
                        }
                    )
                    continue
                same = [h for h in mem["hist"] if h[0] == key and h[1] == head]
                previous = same[-1][3:] if same and head and (not c.get("gate")) and (forced is None) else []
                if previous == ["unchanged"]:
                    queue.pop(0)
                    messages.append({"role": "tool", "content": _REWRITE})
                    continue
                if (
                    previous == ["probe"]
                    and same[-1] is mem["hist"][-1]
                    and _successful_probe(self.project.get("last_run") or {})
                ):
                    queue.pop(0)
                    _refuse_run(mem, "refused_probe", decisions)
                    messages.append(
                        {
                            "role": "tool",
                            "content": "Command not run again. The identical /tmp probe already succeeded. It did not change or test the project. Apply the requested change with project_edit or project_write, then test the saved project.",
                        }
                    )
                    continue
                grade = None
                if (
                    tool.kind != "write"
                    and len(same) >= policy.same_result
                    and (len({h[2] for h in same}) == 1)
                    and (not c.get("gate"))
                ):
                    streak = len(same) + 1
                    refused = ""
                    if streak >= REPEAT_AT[2]:
                        refused = REPEAT_NOTES[2].format(n=len(same))
                    elif tool.kind == "exec":
                        last_run = self.project.get("last_run") or {}
                        state = ""
                        if (
                            name == "project_run"
                            and (not args.get("background"))
                            and (last_run.get("head") == head)
                            and (last_run.get("command") == str(args.get("command") or "").strip())
                            and ((last_run.get("directory") or "") == (args.get("directory") or ""))
                            and (not last_run.get("unverified"))
                            and (not last_run.get("suite_issue"))
                        ):
                            state = (
                                " (timed out)"
                                if last_run.get("timed_out")
                                else f" (exit {last_run['exit']})" if type(last_run.get("exit")) is int else ""
                            )
                        refused = REPEAT_RUN.format(n=len(same), state=state)
                        if advised_read == (key, head):
                            refused = ("Commande non relancée. Cette inspection Git a déjà donné le même résultat."
                                       if lang == "fr" else
                                       "Not run again. This Git inspection already returned the same result.")
                    if refused:
                        if (
                            unit_refusals and unit_refusals[:3] == (gen - 1, key, head)
                            and name == "project_run" and tool.origin == "project" and tool.sandboxed
                            and validated_batch and batch_size == 1 and validating() and not resume
                            and policy.same_result == 2 and policy.no_progress == 4
                            and policy.runs_idle == (5, 8) and forced is None
                            and not (box or mem["steer_pending"] or mem["steer_seen"] or mem["partial"]
                                     or mem.get("resuming_empty") or mem.get("asset_recovery"))
                            and self.project.get("last_run") is unit_refusals[3]
                            and work_evidence._completed_module(self.project, head, args)
                        ):
                            unit_streak = unit_refusals[4] + 1
                            unit_refusals = (gen, key, head, self.project["last_run"], unit_streak)
                            refused = (
                                "Non relancé. Deux résultats identiques ont confirmé ce module uniquement. "
                                "Vérifie une autre exigence, revois la livraison demandée ou indique les limites."
                                if lang == "fr" else
                                "Not rerun. Two matching results confirmed this module only. Check a different "
                                "requirement, review the requested delivery or report what remains unverified."
                            )
                        queue.pop(0)
                        pre.pop(id(c), None)
                        if (observe_turn and batch_size == 1 and name == "project_run"
                                and tool.origin == "project" and tool.sandboxed
                                and not mem.get("finish_review") and not mem.get("delivery_review")
                                and not mem.get("resuming_empty") and not budget_left() and direct_ok()):
                            nudge = controller.refusal_note(
                                gen, head=head,
                                edited=bool(mem["files"] and (self.project.get("made") or [None])[-1] == head),
                                pending=self.live.get("unsubmitted") or self.live.get("review_pending"),
                                assertion=direct_state()[0],
                            )
                            if nudge:
                                refused += " " + nudge
                        messages.append({"role": "tool", "content": refused})
                        # A refused command has no result. Do not copy the
                        # previous receipt or count it as another execution.
                        if tool.kind == "exec":
                            _refuse_run(mem, "refused_repeat", decisions)
                        continue
                    grade = 0 if streak == REPEAT_AT[0] else 1 if streak == REPEAT_AT[1] else None
                looks = (tool.kind == "exec" or name == "check_page") and (not c.get("gate"))
                shell_digest = ""
                shell_stage = False
                delivery_candidate = False
                if (
                    looks
                    and name == "project_run"
                    and (tool.origin == "project")
                    and validating()
                    and (self.live.get("repo_milestones") is True)
                    and callable(self.live.get("git_check"))
                    and (mem["runs_idle"] in (7, 8))
                    and head
                    and (not mem["files"])
                    and callable(self.live.get("same_shell_index"))
                    and (
                        not (
                            mem.get("steer_seen")
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                            or budget_left()
                        )
                    )
                ):
                    shell_digest = self.live.get("shell_scope", {}).get(head, "")
                rechecking = (
                    looks
                    and name == "project_run"
                    and (tool.origin == "project")
                    and mem["files"]
                    and (policy.runs_idle == (5, 8))
                    and (mem["runs_idle"] == 8)
                    and validating()
                    and (self.live.get("repo_milestones") is True)
                    and callable(self.live.get("git_check"))
                    and (not budget_left())
                    and (
                        not (
                            mem.get("steer_seen")
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                            or mem.get("reserved_suite")
                            or mem.get("delivered_at_limit")
                        )
                    )
                    and work_evidence.requested_recheck(self.project, args, head)
                )
                if (
                    looks
                    and name == "project_run"
                    and (tool.origin == "project")
                    and validating()
                    and (self.live.get("repo_milestones") is True)
                    and callable(self.live.get("git_check"))
                    and (
                        not (
                            mem.get("steer_seen")
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                        )
                    )
                    and work_evidence.current_failure(self.project, head, args)
                ):
                    queue.pop(0)
                    pre.pop(id(c), None)
                    _refuse_run(mem, "refused_failing_test", decisions)
                    messages.append(
                        {
                            "role": "tool",
                            "content": "Not run. A test reported failure on these exact files. Check the first assertion against the requested behavior. Preserve existing tests, correct the cause and repeat the failing check. If blocked, explain what remains.",
                        }
                    )
                    continue
                if (
                    looks
                    and name == "project_run"
                    and (tool.origin == "project")
                    and (policy.runs_idle == (5, 8))
                    and (mem["runs_idle"] == 8)
                    and (policy.end_gates > 0)
                    and validating()
                    and (self.live.get("repo_milestones") is True)
                    and callable(self.live.get("git_check"))
                    and (mem["files"] or shell_digest)
                    and (
                        not (
                            mem.get("checked_coverage")
                            or mem.get("steer_seen")
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                            or mem.get("delivered_at_limit")
                            or policy.capped(tool)
                            or policy.confirm(tool, args)
                            or budget_left()
                        )
                    )
                    and work_evidence.requested_coverage(self.project, args, head)
                ):
                    mem["checked_coverage"] = True
                    looks = False
                last_suite = (
                    looks
                    and policy.runs_idle == (5, 8)
                    and (mem["runs_idle"] in (7, 8))
                    and (name == "project_run")
                    and (tool.origin == "project")
                    and (mem["files"] or shell_digest)
                    and (not mem.get("reserved_suite"))
                    and (policy.end_gates > 0)
                    and (not (policy.tainted or policy.ask_runs or run.flagged or policy.capped(tool)))
                    and (not policy.confirm(tool, args))
                    and (
                        rechecking
                        or work_evidence.final_suite(self.project, args, head)
                        or (
                            validating()
                            and self.live.get("repo_milestones") is True
                            and callable(self.live.get("git_check"))
                            and (not budget_left())
                            and (
                                not (
                                    mem.get("steer_seen")
                                    or mem.get("steer_pending")
                                    or mem.get("resuming_empty")
                                    or mem["partial"]
                                )
                            )
                            and work_evidence.requested_repo_suite(self.project, args, head)
                        )
                    )
                )
                if last_suite and mem["runs_idle"] == policy.runs_idle[1]:
                    mem["reserved_suite"] = True
                    looks = False
                if (
                    looks
                    and policy.runs_idle == (5, 8)
                    and (mem["runs_idle"] == 8)
                    and (name == "project_run")
                    and (tool.origin == "project")
                    and callable(self.live.get("git_check"))
                    and (policy.end_gates > 0)
                    and (
                        not (
                            self.extra.get("page")
                            or run.flagged
                            or policy.tainted
                            or policy.ask_runs
                            or policy.capped(tool)
                            or policy.confirm(tool, args)
                            or budget_left()
                        )
                    )
                    and work_evidence.local_delivery(self.project, mem, head, args, shell_digest=shell_digest)
                    and (
                        not shell_digest
                        or (self.live.get("shell_staged") == head and self.live["same_shell_index"](True))
                    )
                ):
                    mem["delivered_at_limit"] = True
                    delivery_candidate = True
                    looks = False
                if (
                    looks
                    and validating()
                    and (self.live.get("repo_milestones") is True)
                    and (mem["runs_idle"] in (7, 8))
                    and (policy.runs_idle == (5, 8))
                    and (name == "project_run")
                    and (tool.origin == "project")
                    and callable(self.live.get("git_check"))
                    and (policy.end_gates > 0)
                    and (
                        not (
                            mem.get("resuming_empty")
                            or mem["partial"]
                            or policy.capped(tool)
                            or policy.confirm(tool, args)
                            or budget_left()
                        )
                    )
                    and (
                        stage := work_evidence.delivery_stage(
                            self.project, mem, head, args, shell_digest=shell_digest
                        )
                    )
                    and (not shell_digest or stage != "stage" or self.live["same_shell_index"](False))
                ):
                    shell_stage = bool(shell_digest and stage == "stage")
                    review = mem.setdefault("reviewed_at_limit", {"head": head})
                    if review["head"] != head:
                        review = mem["reviewed_at_limit"] = {"head": head, "second": True}
                    review[stage] = True
                    if mem["runs_idle"] == 8:
                        looks = False
                if looks and mem["runs_idle"] >= policy.runs_idle[1]:
                    queue.pop(0)
                    pre.pop(id(c), None)
                    _refuse_run(mem, "refused_idle", decisions)
                    note = RUNS_REFUSED.format(n=mem["runs_idle"])
                    if (terminal_mode() and shell_unavailable()
                            and name == "project_run" and tool.origin == "project" and tool.sandboxed):
                        shell_pause = mem["wrote_at"]
                        note = ("Command not run. The shell limit is unchanged by reading files. Use project_read for "
                                "specific evidence, make only required edits, or report what remains unverified. "
                                "Do not make cosmetic writes to reset a limit.")
                    if validating() and self.live.get("repo_milestones") is True:
                        note = "Command not run. Repeated shell inspection is paused. Use project_read for a specific file. Fix a real missing requirement with project_edit or project_write. Do not touch files just to reset the counter. If blocked, report the gap."
                        if work_evidence.current_test(self.project, head) and (mem["files"] or shell_digest):
                            note = "Command not run. A test passed. Review with git status --short and git diff --stat. For explicitly requested local delivery use separate calls to git add -- PATHS and git commit -m 'message' -- PATHS for edited files only. No unrelated paths. If blocked, report why."
                        if mem.get("delivered_at_limit"):
                            note = "Command not run. A local commit was already attempted. Do not repeat it. Report any remaining uncertainty."
                            status = self.live.get("delivery_status")
                            if (
                                delivery_receipt is not None
                                and delivery_receipt is self.project.get("last_run")
                                and (name == "project_run")
                                and (tool.origin == "project")
                                and (set(args) == {"command"})
                                and (args["command"] in ("git status", "git status --short", "git status -s"))
                                and callable(status)
                                and head
                                and (policy.end_gates > 0)
                                and (
                                    not (
                                        self.extra.get("page")
                                        or run.flagged
                                        or policy.tainted
                                        or policy.ask_runs
                                        or mem.get("steer_seen")
                                        or mem.get("steer_pending")
                                        or mem["partial"]
                                        or mem.get("resuming_empty")
                                        or policy.capped(tool)
                                        or policy.confirm(tool, args)
                                        or budget_left()
                                    )
                                )
                                and work_evidence.current_test(self.project, head)
                            ):
                                delivery_receipt = None
                                if status(head) is True:
                                    mem["post_commit_status"] = 1
                                    note = "Command not run. An independent Git check confirms a new local commit and clean working tree on the tested files. This does not prove all requirements. Do not repeat the commit."
                    messages.append({"role": "tool", "content": note})
                    continue
                redo = 0
                made_n = len(self.project.get("made") or [])
                if tool.kind == "write" and name != "todo_write" and (not c.get("gate")):
                    redo = sum(1 for h in mem["hist"] if h[0] == key and h[3:] == ["ok"]) + 1
                    if redo >= REDO_AT[1]:
                        queue.pop(0)
                        pre.pop(id(c), None)
                        where = str(args.get("path") or "the project")
                        messages.append(
                            {"role": "tool", "content": REDO_REFUSED.format(n=redo - 1, where=where)}
                        )
                        continue
                if (
                    not pre
                    and len(queue) > 1
                    and (forced is None)
                    and (mem.get("asset_recovery") != "fill")
                    and (not self.live.get("serial_worker"))
                ):
                    pre = prefetch()
                run_tool = tool
                cached_edit = previous[:1] == ["edit_failed"]
                if cached_edit:
                    prior_error = run.steps[previous[1]].error

                    def refused_edit(_args, error=prior_error):
                        raise guard.ToolError(error)

                    run_tool = dataclasses.replace(tool, run=refused_edit)
                if id(c) in pre:
                    how, val = pre.pop(id(c))

                    def replay(_args, how=how, val=val):
                        if how == "err":
                            raise val
                        return val

                    run_tool = dataclasses.replace(tool, run=replay)
                at = len(run.steps)
                self.live["on_output"] = (
                    (lambda data, i=at, n=name: hooks.on_step_output(i, n, data))
                    if hooks.on_step_output
                    else None
                )
                previous_receipt = self.project.get("last_run")
                step, result = extras.call(agent, run_tool, args, gen - 1, run, ctx, forced, pre_notes=fixes)
                measured_result = (
                    result.removeprefix(guard.wrap_untrusted("", run.lang))
                    if name in ("project_run", "project_read")
                    else ""
                )
                fresh = False
                self.live["on_output"] = None
                if step.decision == "pause":
                    pre_notes.insert(0, fixes)
                    return pause(step, "confirm")
                if forced == "confirmed" or step.decision == "confirmed":
                    policy.allow(tool, args)
                forced = None
                queue.pop(0)
                same_error = 0
                unchanged = (
                    name in ("project_edit", "project_write")
                    and tool.origin == "project"
                    and (not step.error)
                    and ("made" in self.project)
                    and (len(self.project["made"]) == made_n)
                )
                if cached_edit and step.error == prior_error:
                    step.info["reused"] = True
                    if not self.live.get("misplaced_edit"):
                        result += "\n" + _REWRITE
                if unchanged:
                    result += "\nNo change was saved. Check the existing behavior or correct the proposed replacement."
                if c.get("gate"):
                    step.info["auto"] = True
                    step.info["gate"] = True
                    if c.get("reserve"):
                        step.info["reserve"] = True
                if name == "check_page":
                    if step.error:
                        self.live.pop("verified_page", None)
                    unproven_page = repeated_call = None
                    page = self.project.get("last_page") or {}
                    if (
                        not step.error
                        and step.info.get("replay_blocked")
                        and (tool.origin == "project")
                        and head
                        and (page.get("head") == head)
                        and (not page.get("problems"))
                    ):
                        unproven_page, repeated_call = (page, (key, head))
                        looks = False
                    elif (
                        not step.error
                        and step.info.get("reused") is True
                        and (tool.origin == "project")
                        and head
                        and (page.get("head") == head)
                        and page.get("browser_ok")
                        and (not page.get("ok"))
                    ):
                        unproven_page, repeated_call = (page, (key, head))
                        result = "Not rerun. The check did not prove the expected effect. Fix the interaction and replay it, send a corrected test, or state what remains unverified."
                        looks = False
                if step.decision == "rejected":
                    result += example_of(tool, self.live.get("examples"))
                if step.error and step.decision not in ("denied_unconfirmed", "denied_cap"):
                    sig = _tool_error_signature(name, step.error, args, head)
                    n = mem["tool_errors"][sig] = mem["tool_errors"].get(sig, 0) + 1
                    same_error = n
                    if n >= 2 and name == "project_edit" and str(step.error).startswith("No edits applied."):
                        result += "\n" + EDIT_RETRY
                    elif n >= SAME_TOOL_ERROR:
                        result += STOP_RETRY.format(tool=name, n=n, hint=RETRY_HINTS.get(name, RETRY_HINTS[""]))
                    elif (
                        n == 2
                        and tool.kind == "write"
                        and (head is not None)
                        and (mem["error_heads"].get(sig) == [head])
                    ):
                        where = (
                            f" on {args['path']}" if isinstance(args.get("path"), str) and args["path"] else ""
                        )
                        result += SAME_AGAIN.format(tool=name, where=where)
                    mem["error_heads"][sig] = [head]
                elif not step.error:
                    mem["tool_errors"] = {
                        k: v for k, v in mem["tool_errors"].items() if not k.startswith(name + ":")
                    }
                    mem["error_heads"] = {
                        k: v for k, v in mem["error_heads"].items() if not k.startswith(name + ":")
                    }
                digest = _digest(result)
                coverage = None
                fresh_observation = False
                if removed_pages and (tool.kind == "write" or head != self.project.get("head")):
                    removed_pages.clear()
                if (
                    validating()
                    and tool.origin == "project"
                    and (not step.error)
                    and (step.decision in ("allow", "confirmed"))
                    and (not c.get("gate"))
                ):
                    observation = ""
                    fresh_window = new_slice = False
                    if (
                        name == "project_output"
                        and self.live.get("output_pages") is True
                        and (step.decision == "allow")
                    ):
                        observation = "page:" + digest
                    if name == "project_read":
                        measured_read = (
                            self.live.get("repo_milestones") is True
                            and step.decision == "allow"
                            and callable(self.live.get("git_check"))
                            and (policy.runs_idle == (5, 8))
                            and (
                                not (
                                    mem.get("steer_seen")
                                    or mem.get("steer_pending")
                                    or mem.get("resuming_empty")
                                    or mem["partial"]
                                )
                            )
                            and (len(result) <= result_cap())
                        )
                        if (
                            measured_read
                            and head == self.project.get("head")
                            and (not step.flags)
                            and measured_result.startswith("Total lines: ")
                        ):
                            work_evidence.exploration_turn(mem, gen, head)
                        if measured_read:
                            coverage = work_evidence.native_window(mem, args, measured_result, batch=read_batch)
                        if coverage is not None and coverage[1] == 0:
                            mem["read_overlaps"] = mem.get("read_overlaps", 0) + 1
                            if (
                                removed_pages
                                and (_digest(str(args.get("path"))), digest) in removed_pages
                                and (mem.get("read_restorations", 0) < 16)
                            ):
                                mem["read_restorations"] = mem.get("read_restorations", 0) + 1
                                mem["idle"] = 0
                            elif mem["read_overlaps"] in (2, 8, 32):
                                result += "\n[These lines were shown earlier. Use them for a targeted change or check. If information is missing, inspect a different range.]"
                        else:
                            observation = "read:" + _digest(str(args.get("path"))) + ":" + digest
                    if name == "project_run":
                        receipt = self.project.get("last_run") or {}
                        if (
                            receipt is not previous_receipt
                            and receipt.get("complete") is True
                            and (
                                not (
                                    receipt.get("timed_out")
                                    or receipt.get("unverified")
                                    or receipt.get("background")
                                )
                            )
                        ):
                            observation = _effect_key(name, args) + ":" + str(head)
                            if (
                                self.live.get("repo_milestones") is True
                                and step.decision == "allow"
                                and callable(self.live.get("git_check"))
                                and (policy.runs_idle == (5, 8))
                                and (
                                    not (
                                        mem.get("steer_seen")
                                        or mem.get("steer_pending")
                                        or mem.get("resuming_empty")
                                        or mem["partial"]
                                    )
                                )
                                and (len(result) <= result_cap())
                            ):
                                evidence = work_evidence.source_window(
                                    self.project, mem, head, args, measured_result
                                )
                                overlap = work_evidence.filtered_overlap(
                                    self.project, mem, head, args, measured_result
                                )
                                if not step.flags and (
                                    evidence
                                    or overlap
                                    or (
                                        head
                                        and head == receipt.get("head") == self.project.get("head")
                                        and (receipt.get("ok") is True)
                                        and (receipt.get("exit") == 0)
                                        and (not receipt.get("changed_during_run"))
                                        and work_evidence._filtered_view(
                                            args.get("command"), args.get("directory") or ""
                                        )
                                    )
                                ):
                                    work_evidence.exploration_turn(mem, gen, head)
                                if overlap and (not evidence):
                                    observation = ""
                                if evidence:
                                    seen_rows, added_rows = evidence
                                    if args.get("command", "").startswith(("sed ", "head ", "cat ")):
                                        coverage = evidence
                                    fresh_window = added_rows == seen_rows == 1
                                    new_slice = added_rows > 0 and seen_rows > 1
                                    mem["source_rows"] = mem.get("source_rows", 0) + seen_rows
                                    mem["new_rows"] = mem.get("new_rows", 0) + added_rows
                                    if mem.get("inspection_head") != head:
                                        mem.update(inspection_head=head, inspections=0, overlap_streak=0)
                                    mem["inspections"] += 1
                                    mem["overlap_streak"] = 0 if added_rows else mem["overlap_streak"] + 1
                                    if not added_rows:
                                        observation = ""
                                        mem["shell_overlaps"] = mem.get("shell_overlaps", 0) + 1
                                    if mem["overlap_streak"] == 2 or mem["inspections"] % 12 == 0:
                                        mem["inspection_due"] = True
                                    if added_rows and observation in mem["targets"]:
                                        observation += ":" + digest
                    if (
                        coverage and observation and batch_size == 1 and not resume
                        and not step.flags and not c.get("gate") and step.decision == "allow"
                        and head == self.project.get("head") and "Next page:" not in measured_result
                        and motion.observe(gen, head, name, args, coverage)
                    ):
                        # Keep all text, including the novel lines. Do not earn an
                        # entire extra cycle from a one-line drift. Ordinary idle
                        # recovery still allows a different range, test or edit.
                        observation = ""
                        mem["drifting_views"] = mem.get("drifting_views", 0) + 1
                        if motion.streak == 4:
                            result += (
                                "\n[Successive ranges almost entirely overlap. Use what you have to "
                                "test the missing behavior or make a focused edit. If you still need "
                                "source, jump to the next unseen section instead of shifting one line.]"
                            )
                    if observation and observation not in mem["targets"]:
                        fresh_observation = True
                        if (
                            step.decision == "allow"
                            and self.live.get("repo_milestones") is True
                            and (policy.runs_idle == (5, 8))
                            and callable(self.live.get("git_check"))
                            and (
                                not (
                                    mem.get("steer_seen")
                                    or mem.get("steer_pending")
                                    or mem.get("resuming_empty")
                                    or mem["partial"]
                                )
                            )
                        ):
                            source = (
                                looks
                                and name == "project_run"
                                and work_evidence.fresh_source(self.project, mem, head, args, measured_result)
                            )
                            if (
                                looks
                                and new_slice
                                and (not source)
                                and (name == "project_run")
                                and (
                                    not (
                                        policy.tainted
                                        or policy.ask_runs
                                        or run.flagged
                                        or self.extra.get("page")
                                    )
                                )
                            ):
                                source = work_evidence.fresh_slice(mem, measured_result)
                            if (
                                looks
                                and fresh_window
                                and (not source)
                                and (name == "project_run")
                                and (
                                    not (
                                        policy.tainted
                                        or policy.ask_runs
                                        or run.flagged
                                        or self.extra.get("page")
                                    )
                                )
                            ):
                                source = work_evidence.focused_lookup(mem, measured_result)
                            new_evidence = source or (
                                looks
                                and name == "project_run"
                                and work_evidence.new_repo_output(self.project, mem, head, measured_result)
                            )
                            if new_evidence or (
                                name == "project_read"
                                and work_evidence.distinct_read(mem, head, measured_result)
                            ):
                                mem["runs_idle"] = 0
                                looks = False
                            if (
                                source
                                and (not fresh_window)
                                and (len(mem["source_observations"]) in (6, 16, 32, 64))
                            ):
                                result += "\n[You have inspected multiple source excerpts. Identify the exact gap, make one targeted change and check it. Review the diff, cover the remaining requirements and follow the user's Git instructions.]"
                        if (
                            looks
                            and name == "project_run"
                            and (step.decision == "allow")
                            and (self.live.get("terminal_inspection") is True)
                            and (not self.live.get("repo_milestones"))
                            and (not self.live.get("git_check"))
                            and (policy.runs_idle == (5, 8))
                            and (not resume)
                            and (not step.flags)
                            and (
                                not (
                                    mem.get("steer_seen")
                                    or mem.get("steer_pending")
                                    or mem["partial"]
                                    or mem.get("resuming_empty")
                                    or args.get("background")
                                )
                            )
                            and (len(result) <= result_cap())
                            and work_evidence.terminal_source(self.project, mem, head, args, measured_result)
                        ):
                            looks = False
                            mem["runs_idle"] = 0
                            mem["terminal_views"] = mem.get("terminal_views", 0) + 1
                            if mem["terminal_views"] in (8, 24, 64):
                                result += "\n[You have located several sections. Check the behavior in question, then use a focused change if required. Do not edit to reset a counter.]"
                        mem["targets"].append(observation)
                        mem["idle"] = 0
                failures = 0
                revised_recovery = False
                failed_row = None
                prior_check = mem.pop("checked_before_inspection", "")
                if (
                    name == "project_run"
                    and step.decision in ("allow", "confirmed")
                    and (self.project.get("last_run") is not previous_receipt)
                ):
                    observed = self.project.get("last_run") or {}
                    if observed.get("ok") is True and (
                        step.error or step.flags or (not result.startswith(guard.wrap_untrusted("", run.lang)))
                    ):
                        observed["unverified"] = True
                    take_go = self.live.get("take_go_summary")
                    prior_changes = (drift_stats or {}).get("changed_test_runs", 0)
                    failure = work_evidence.observe(
                        self.project, args, observed, measured_result,
                        host_go_summary=callable(take_go) and take_go(observed, measured_result),
                        drift_stats=drift_stats,
                        long_repository=self.live.get("retain_repository_context") is True,
                    )
                    if (
                        tool.origin == "project"
                        and (not step.error)
                        and (step.decision == "allow")
                        and (
                            not (
                                self.extra.get("page")
                                or run.flagged
                                or policy.tainted
                                or policy.ask_runs
                                or mem.get("steer_seen")
                                or mem.get("steer_pending")
                            )
                        )
                    ):
                        if (failure and validating() and not (step.flags or resume or c.get("gate"))
                                and self.live.get("repo_milestones") is True and not mem.get("partial")
                                and head and head == failure.get("head") == self.project.get("head")
                                and not observed.get("changed_during_run")
                                and result.startswith(guard.wrap_untrusted("", run.lang))
                                and len(result) + 32 <= result_cap()
                                and (label := work_evidence.check_label(failure, lang))):
                            result += f"\n[{label}]"
                            failed_row = failure
                        if (not c.get("gate") and not step.flags and not resume and validating()
                                and self.live.get("repo_milestones") is True
                                and callable(self.live.get("unsubmitted"))):
                            # An identical short green summary can belong to a different
                            # module. Count only distinct selections after actual dispatch.
                            if (validated_batch and batch_size == 1 and tool.sandboxed
                                    and callable(snapshot_delivery) and callable(self.live.get("git_check"))
                                    and self.live.get("retain_repository_context") is True
                                    and self.live.get("pre_edit_allowed") is True and mem.get("files")
                                    and policy.runs_idle == (5, 8) and mem["runs_idle"] < policy.runs_idle[1]
                                    and not (mem["runs_refused"] or mem["gates"] or mem["cuts"]
                                             or mem.get("resuming_empty") or mem.get("partial")
                                             or mem.get("read_retry_only") or mem.get("delivered_at_limit")
                                             or mem.get("reserved_suite") or mem.get("asset_recovery"))
                                    and len(result) <= result_cap()
                                    and work_evidence.fresh_test_module(self.project, head, args, checked_modules)
                                    and looks):
                                looks = False
                                mem["test_scope_progress"] = mem.get("test_scope_progress", 0) + 1
                            if (tool.sandboxed and self.live.get("retain_repository_context") is True
                                    and self.live.get("pre_edit_allowed") is True
                                    and observed is self.project.get("last_run")
                                    and args.get("command") == observed.get("command")):
                                work_evidence.remember_probe_scope(self.project, probe_scopes)
                                if validated_batch and batch_size == 1:
                                    demonstrations.observe(self.project, args, gen)
                            drift.observe(self.project, head, args, gen)
                            # Notify on the actual test receipt. A generated report
                            # is enough to invalidate the revision. Do not mark the
                            # suite green, grant a retry or alter either idle limit.
                            if (callable(snapshot_delivery) and tool.sandboxed
                                    and self.live.get("pre_edit_allowed") is True
                                    and drift_stats and not drift_stats.get("test_change_notice")
                                    and drift_stats.get("changed_test_runs") == prior_changes + 1
                                    and drift.last_turn == gen and observed.get("ok") is True
                                    and not any(observed.get(k) for k in ("error", "suite_issue", "empty_suite"))
                                    and mem.get("files") and not mem.get("partial") and not mem.get("cuts")
                                    and not self.project.get("check_overflow")
                                    and len(result) + 360 <= result_cap()):
                                drift_stats["test_change_notice"] = 1
                                result += (
                                    "\n[La révision a changé pendant le test. Le code de sortie ne valide pas "
                                    "les fichiers actuels. Distinguez les modifications prévues des rapports "
                                    "générés. Préservez les autres fichiers. Évitez les relances identiques. "
                                    "Signalez ce qui reste à vérifier.]"
                                    if lang == "fr"
                                    else "\n[Revision changed during this test. Exit zero does not verify the current "
                                         "files. Distinguish intended changes from generated reports. Preserve "
                                         "unrelated work. Keep scratch output outside the source tree when allowed. "
                                         "Avoid repeating an unchanged command. Report any remaining uncertainty.]"
                                )
                        if (
                            delivery_candidate
                            and (not c.get("gate"))
                            and (observed.get("command") == args["command"])
                            and work_evidence.current_test(self.project, head)
                        ):
                            delivery_receipt = observed
                        if checked := work_evidence.reviewed_head(self.project, args, result, prior_check):
                            mem["checked_before_inspection"] = checked
                    if observed.get("regression"):
                        result += (
                            "\n[Cette même suite réussissait avant les modifications. Compare le diff à la première erreur. Corrige le code, conserve le test et relance la même suite.]"
                            if lang == "fr"
                            else "\n[This suite passed before the edits. Check the first failure against your diff. Fix the code, keep the test intact and run the same suite again.]"
                        )
                    if reason := work_evidence.suite_notice(observed, lang):
                        result += (
                            f"\n[Tests à vérifier — {reason}.]"
                            if lang == "fr"
                            else f"\n[Tests to verify — {reason}.]"
                        )
                    elif (self.live.get("repo_milestones") is True and not c.get("gate")
                            and not (run.flagged or policy.tainted or policy.ask_runs or resume
                                     or step.error or step.flags or mem.get("steer_pending") or mem.get("steer_seen"))
                            and (advice := work_evidence.go_observation_notice(observed, mem, lang))):
                        result += f"\n[{advice}]"
                if name == "project_run" and (not step.error):
                    last = self.project.get("last_run") or {}
                    failures = command_failure_count(mem["errors"], last, args)
                    # The error count intentionally survives full saves. Track the exact
                    # failed row in memory only. An edit, a retry or a changed ledger
                    # invalidates this association. Never clear a failure on a full save.
                    if (validated_batch and batch_size == 1 and not resume and validating()
                            and self.live.get("retain_repository_context") is True
                            and callable(snapshot_delivery) and not mem.get("revised_check_recovery")
                            and policy.same_error == 3 and tool.origin == "project" and tool.sandboxed
                            and step.decision == "allow" and not (step.flags or c.get("gate"))
                            and last is not previous_receipt and head == last.get("head") == self.project.get("head")
                            and not (last.get("changed_during_run") or last.get("timed_out"))):
                        if failures == 2 and failed_row and failed_row.get("assertion_failed") is True:
                            repeat_failure, repeat_blobs, repeat_revision = failed_row, snapshot_delivery(), None
                            repeat_digest = (_effect_key(name, args), _failure_digest(last))
                        elif repeat_revision and repeat_revision == head:
                            if last.get("ok") is True and not mem.get("repeat_risk_notice"):
                                repeat_notice_at = gen
                            # Exactly one opportunity to repair an actual rewrite. Do not
                            # rerun, reset the counter, grant a tool or extend any budget.
                            elif (failures == 3 and failed_row
                                  and repeat_digest == (_effect_key(name, args), _failure_digest(last))
                                  and not (last.get("background") or last.get("unverified") or queue or policy.capped(tool))
                                  and len(result) + 320 <= result_cap() and not budget_left()
                                  and policy.ran < policy.execs and mem["runs_idle"] < policy.runs_idle[1]
                                  and not (hooks.cancel and hooks.cancel.is_set())
                                  and not (box and box.waiting())
                                  and (note := _revised_failure_note(
                                      self.project, mem, repeat_failure, failed_row, self.live.get("idle_review"), lang
                                  ))):
                                mem["revised_check_recovery"] = 1
                                revised_recovery = True
                                result += f"\n[{note}]"
                    if failures and failures == policy.same_error - 1:
                        result += (
                            "\n[This command timed out again. Narrow the check or inspect the stalled operation before retrying.]"
                            if last.get("timed_out")
                            else "\n[The same check is still failing. Inspect the failing assertion and the relevant source, then try a different correction. Keep the requested behavior and original test intact. Re-run the check after the change.]"
                        )
                if grade is not None:
                    if set(self.tools) != {"project_read"}:
                        result += REPEAT_NOTES[grade].format(n=len(same) + 1)
                if redo >= REDO_AT[0] and (not step.error) and (not unchanged):
                    result += REDO_NOTE.format(n=redo, where=str(args.get("path") or "the project"))
                flip = 0
                if tool.kind == "write" and (not step.error) and (len(self.project.get("made") or []) > made_n):
                    if mem.get("resume_effects"):
                        mem["resume_effects"] = _after_change(mem["resume_effects"], step.arguments)
                    if missing := self.project.get("web_missing"):
                        result += "\n" + missing_web_note(missing, self.lang)
                    trees = self.project.get("trees") or []
                    flip = trees.count(trees[-1]) if trees else 0
                    if flip >= FLIP_AT[0]:
                        mem["flips"] += 1
                        result += (FLIP_STOP if flip >= FLIP_AT[1] else FLIP_NOTE).format(
                            n=flip - 1 if flip < FLIP_AT[1] else flip
                        )
                same_fail = 0
                if name == "check_page" and (not step.error) and (not c.get("gate")):
                    pg = self.project.get("last_page") or {}
                    if pg.get("checked") and (not pg.get("ok")) and pg.get("problems") and (head is not None):
                        sig = _digest(_NOISE.sub("#", "\n".join(map(str, pg["problems"])).lower()))
                        was = mem["fail_seen"]
                        same_fail = was[2] + (was[1] != head) if was and was[0] == sig else 1
                        mem["fail_seen"] = [sig, head, same_fail]
                        if same_fail >= SAME_FAIL_AT[0]:
                            last = (
                                " One more change that leaves it as it is ends the turn."
                                if same_fail == SAME_FAIL_AT[1] - 1
                                else ""
                            )
                            result += SAME_FAIL_NOTE.format(n=same_fail - 1, last=last)
                    elif pg.get("checked") and pg.get("ok"):
                        mem["fail_seen"] = []
                if (
                    looks
                    and validating()
                    and (name == "project_run")
                    and (tool.origin == "project")
                    and (step.decision == "allow")
                    and (not step.error)
                    and (not args.get("background"))
                    and (self.live.get("repo_milestones") is True)
                    and (
                        not (
                            mem.get("files")
                            or mem.get("steer_seen")
                            or mem.get("steer_pending")
                            or mem["partial"]
                            or mem.get("resuming_empty")
                        )
                    )
                    and (policy.runs_idle == (5, 8))
                    and callable(self.live.get("git_check"))
                    and callable(self.live.get("pending_git_change"))
                    and head
                    and (head != self.project.get("head"))
                    and (
                        not mem.get("shell_probe")
                        and (not made_n)
                        or (made_n == 1 and self.live.get("shell_scope", {}).get(head))
                    )
                    and (len(self.project.get("made") or []) == made_n + 1)
                ):
                    receipt = self.project.get("last_run") or {}
                    if (
                        receipt is not previous_receipt
                        and receipt.get("complete") is True
                        and (receipt.get("ok") is True)
                        and (receipt.get("head") == head)
                        and (type(receipt.get("exit")) is int)
                        and (receipt["exit"] == 0)
                        and (receipt.get("changed_during_run") is True)
                        and (
                            not any(

                                    receipt.get(k)
                                    for k in (
                                        "timed_out",
                                        "unverified",
                                        "background",
                                        "empty_suite",
                                        "suite_issue",
                                        "error",
                                    )

                            )
                        )
                    ):
                        mem["shell_probe"] = True
                        if self.live["pending_git_change"](self.project["head"]) is True and (not made_n):
                            mem["runs_idle"] = 0
                            looks = False
                # Classify only after dispatch, charging and receipt checks. A read
                # never lowers runs_idle or reopens a refused command.
                if (fresh_observation and self.live.get("terminal_read_progress") is True
                        and self.live.get("terminal_inspection") is True and validating()
                        and validated_batch and batch_size == 1 and not resume
                        and policy.runs_idle == (5, 8) and mem["runs_idle"] < policy.runs_idle[1]
                        and step.decision == "allow" and tool.sandboxed and head == self.project.get("head")
                        and not (self.live.get("git_check") or self.live.get("repo_milestones")
                                 or step.flags or step.error or c.get("gate") or mem["runs_refused"]
                                 or mem["gates"] or mem["files"] or self.project.get("made")
                                 or self.project.get("external_revision_seen")
                                 or self.project.get("save_error") or self.project.get("save_uncertain")
                                 or self.project.get("check_overflow") or self.project.get("script_diagnostic")
                                 or mem["steer_seen"] or mem["steer_pending"] or mem["partial"]
                                 or mem.get("resuming_empty") or mem.get("asset_recovery")
                                 or mem.get("read_retry_only") or mem["cuts"] or mem["malformed_n"]
                                 or (box and box.waiting()) or (hooks.cancel and hooks.cancel.is_set()))
                        and len(result) <= result_cap() and result.startswith(guard.wrap_untrusted("", run.lang))
                        and ((name == "project_read" and tool.read_only and tool.kind == "read")
                             or (name == "project_run" and looks and self.project.get("last_run") is not previous_receipt))
                        and (runner := self.tools.get("project_run")) and runner.origin == "project"
                        and runner.kind == "exec" and runner.sandboxed and not policy.capped(runner)
                        and not policy.confirm(tool, args) and not budget_left()
                        and terminal_reads.observe(self.project, mem, gen, head, name, args, measured_result)):
                    looks = False
                    mem["terminal_read_pairs"] = terminal_reads.pairs
                if looks and (not step.error) and (step.decision in ("allow", "confirmed")):
                    mem["runs_idle"] += 1
                    if (self.live.get("terminal_inspection") is True and mem["runs_idle"] == policy.runs_idle[1]
                            and name == "project_run" and tool.origin == "project" and tool.sandboxed
                            and step.decision == "allow" and not step.flags):
                        terminal_notice_at = gen
                    if mem["runs_idle"] == policy.runs_idle[0]:
                        result += RUNS_NOTE.format(n=mem["runs_idle"])
                        if (policy.runs_idle == (5, 8) and self.live.get("repo_milestones") is True
                                and validating() and mem.get("inspection_head") == self.project.get("head")
                                and mem.get("inspections", 0) >= 5 and self.project.get("made")):
                            mem["inspection_due"] = True
                if (
                    shell_stage
                    and (not step.error)
                    and (step.decision == "allow")
                    and (self.project.get("last_run") is not previous_receipt)
                    and work_evidence.current_test(self.project, head)
                    and (self.project["last_run"].get("command") == args["command"])
                ):
                    self.live["shell_staged"] = head
                if (
                    last_suite
                    and (not rechecking)
                    and (not shell_digest)
                    and (not mem.get("git_handoff_slot"))
                    and (not step.error)
                    and (step.decision == "allow")
                    and (not (run.flagged or policy.tainted or policy.ask_runs))
                    and callable(self.live.get("git_check"))
                    and (policy.ran < policy.execs)
                    and (self.project.get("last_run") is not previous_receipt)
                    and work_evidence.current_test(self.project, head)
                ):
                    mem["git_handoff_slot"] = True
                    mem["runs_idle"] -= 1
                cap = result_cap()
                clipped = len(result) > cap
                if clipped:
                    rid, keep_out = ("", self.live.get("keep_output"))
                    if callable(keep_out) and "project_output" in self.tools and (name != "project_output"):
                        try:
                            rid = str(
                                keep_out(
                                    f"{name} {json.dumps(args, ensure_ascii=False, default=str)[:160]}", result
                                )
                                or ""
                            )
                        except Exception:
                            rid = ""
                    result = clip(result, cap, rid)
                if c.get("inventory") and (not step.error):
                    result += "\n" + json.dumps({"missing_assets": self.project["web_missing"]})
                result = unforge(result)
                step.chars, step.result = (len(result), result[:200])
                run.steps.append(step)
                if decisions is not None:
                    decisions.action(step, head, self.project, previous_receipt)
                    if revised_recovery:
                        decisions.recovery(revised=True)
                if hooks.on_step_end:
                    hooks.on_step_end(len(run.steps) - 1, step)
                # A shell script may already have exercised the behavior without a
                # recognized suite receipt. Only known inspections keep this hint.
                if (pre_edit_head and name == "project_run" and not coverage
                        and not re.fullmatch(r"(?:git (?:status|diff|log|branch|switch|checkout|rev-parse)|"
                                             r"rg|grep|ls|pwd)(?: [\w./=+ -]{1,512})?", str(args.get("command")))):
                    pre_edit_head = None
                if (name == "project_read" and coverage and coverage[1] > 0 and validated_batch
                        and (batch_size == 1 or read_batch is not None)
                        and pre_edit_head and not mem.get("pre_edit_hint")
                        and head == pre_edit_head == self.project.get("head")
                        and tool.read_only and tool.sandboxed and not (step.error or step.flags or clipped)
                        and (role := work_evidence.pre_edit_role(args.get("path")))):
                    pre_edit_roles.add(role)
                else:
                    pre_edit_roles.clear()
                read_progress.observe(
                    gen, self.project, name, args, measured_result,
                    coverage=coverage if read_batch is not None or (batch_size == 1 and not resume) else None,
                    batch=read_batch,
                    eligible=(tool.origin == "project" and step.decision == "allow"
                              and not (step.error or step.flags or c.get("gate") or clipped or run.flagged
                                       or policy.tainted or policy.ask_runs or self.extra.get("page"))
                              and head == self.project.get("head")
                              and result.startswith(guard.wrap_untrusted("", run.lang))
                              and (name != "project_run" or previous_receipt is not self.project.get("last_run"))),
                )
                # Add a bounded view to the untrusted tool message only. Do not
                # change the recorded step, read coverage or any test receipt.
                if (name == "project_edit" and validated_batch and batch_size == 1
                        and tool.origin == "project" and tool.sandboxed and step.decision == "allow"
                        and not (resume or clipped or step.error or step.flags or run.flagged
                                 or policy.ask_runs or policy.tainted or c.get("gate") or self.extra.get("page")
                                 or mem.get("steer_seen") or mem.get("steer_pending") or mem.get("partial")
                                 or self.project.get("save_uncertain") or self.project.get("save_error"))
                        and head and head != self.project.get("head")
                        and len(self.project.get("made") or []) == made_n + 1
                        and callable(take_context := self.live.get("take_edit_context"))
                        and result.startswith(guard.wrap_untrusted("", run.lang))
                        and (context := take_context(args, self.project["head"],
                                                     result.removeprefix(guard.wrap_untrusted("", run.lang))))
                        and len(result) + 1 + len(context) <= cap):
                    result += "\n" + context
                    mem["edit_previews"] = mem.get("edit_previews", 0) + 1
                tool_row = {"role": "tool", "content": result}
                if read_ids and name == "project_read" and len(read_ids) == batch_size:
                    tool_row["tool_call_id"] = read_ids[batch_size - len(queue) - 1]
                messages.append(tool_row)
                if failed_row and len(result) <= 1800 and not guard.scan_injection(result):
                    failed_observations.append((failed_row, tool_row))
                    del failed_observations[:-2]
                if (
                    not cache_seen
                    and name == "project_run"
                    and (tool.origin == "project")
                    and (not (step.error or step.flags))
                    and (step.decision == "allow")
                    and (not (policy.tainted or policy.ask_runs or run.flagged))
                    and (self.project.get("head") == head)
                    and (not mem.get("steer_seen"))
                    and (self.project.get("last_run") is not previous_receipt)
                ):
                    window_seen = work_focus.remember_window(
                        len(messages) - 1,
                        args,
                        head,
                        self.project.get("last_run") or {},
                        result,
                        guard.wrap_untrusted("", run.lang),
                    )
                    if window_seen:
                        windows.append(window_seen)
                        del windows[:-24]
                if (
                    not cache_seen
                    and name == "project_read"
                    and (tool.origin == "project")
                    and (not (step.error or step.flags or mem.get("steer_seen") or mem.get("steer_pending")))
                    and (step.decision == "allow")
                    and (self.project.get("head") == head)
                ):
                    repository = (validating() and self.live.get("repo_milestones") is True
                                  and callable(self.live.get("git_check")))
                    standalone = (uncached and self.live.get("output_pages") is True
                                  and batch_size == 1 and tool.read_only and tool.sandboxed
                                  and not (clipped or c.get("gate") or self.extra.get("page")))
                    retain = (self.live.get("output_pages") is True and batch_size == 1
                              and tool.read_only and tool.sandboxed
                              and not (clipped or c.get("gate") or self.extra.get("page")
                                       or policy.tainted or policy.ask_runs or run.flagged))
                    if repository or standalone or retain:
                        entry = work_focus.read_window(
                            len(messages) - 1, args, head, result, guard.wrap_untrusted("", run.lang)
                        )
                        if entry and retain:
                            retained_windows.append(entry)
                            del retained_windows[:-24]
                        if entry and repository:
                            windows.append(entry)
                            del windows[:-24]
                        # A nonempty footer means the read stopped before EOF.
                        if (entry and standalone and not entry[6]
                                and guard.redact(args["path"]) == args["path"]):
                            whole_reads.append((entry, "to_line" in args))
                            del whole_reads[:-24]
                if (
                    focus
                    and name == "project_run"
                    and (tool.origin == "project")
                    and (not step.error)
                    and (step.decision == "allow")
                    and (not (policy.tainted or policy.ask_runs or run.flagged))
                    and (self.project.get("last_run") is not previous_receipt)
                ):
                    work_focus.remember(
                        mem, len(messages) - 1, gen, args, self.project.get("last_run") or {}, result
                    )
                if c.get("inventory"):
                    if step.error or step.decision != "allow" or self.head() != self.project.get("head"):
                        return finish("timeout", MODEL_UNCERTAIN[lang])
                    mem["asset_recovery"] = "fill"
                    mem["plain"] = True
                    note = (
                        "Conserve la page enregistrée. Crée uniquement les ressources locales manquantes puis vérifie la page."
                        if lang == "fr"
                        else "Keep the saved page. Create only the missing local assets and then check the page."
                    )
                    messages.append({"role": "user", "content": harness_note(note)})
                outcome = ["ok"] if redo and (not step.error) else []
                if unchanged:
                    outcome = ["unchanged"]
                elif (
                    name == "project_edit"
                    and tool.origin == "project"
                    and str(step.error).startswith("edit_failed:")
                ):
                    outcome = ["edit_failed", len(run.steps) - 1]
                elif (
                    name == "project_run"
                    and tool.origin == "project"
                    and (not step.error)
                    and (not args.get("background"))
                    and _successful_probe(self.project.get("last_run") or {})
                ):
                    outcome = ["probe"]
                # Intervene on the second read, before a third one is refused. Both
                # receipts must be fresh, adjacent, and from the same Git index epoch.
                if (not advised_read and name == "project_run" and tool.origin == "project" and tool.sandboxed
                        and validated_batch and batch_size == 1 and not resume and validating()
                        and policy.same_result == 2 and policy.runs_idle == (5, 8)
                        and ":review:" in key and step.decision == "allow"
                        and not (step.error or step.flags or c.get("gate") or clipped)
                        and head == self.project.get("head") and self.project.get("last_run") is not previous_receipt
                        and _clean_git_read(self.project.get("last_run"), args, head)):
                    if (len(same) == 1 and same[-1] is mem["hist"][-1]
                            and git_read == (gen - 1, key, head, digest)):
                        git_read_pair = (gen, key, head)
                    git_read = (gen, key, head, digest)
                # A unittest stopwatch is not a new test observation. Only collapse
                # bare successful module footers, leaving all downstream evidence intact.
                history_digest = digest
                if (name == "project_run" and tool.origin == "project" and tool.sandboxed
                        and validated_batch and batch_size == 1 and not resume and validating()
                        and step.decision == "allow" and not (step.error or step.flags or c.get("gate") or clipped)
                        and self.project.get("last_run") is not previous_receipt
                        and (normalized := work_evidence.unit_repeat_key(self.project, head, args, measured_result))):
                    history_digest = _digest("module-summary/" + normalized)
                    if prior_unit == (gen - 1, key, head, history_digest):
                        unit_refusals = (gen, key, head, self.project["last_run"], 0)
                    prior_unit = (gen, key, head, history_digest)
                if observe_turn:
                    # Pair receipts only after dispatch. No model text, guessed
                    # outcomes, refused calls or stale command receipts enter the watch.
                    receipt_now = self.project.get("last_run") if name == "project_run" else None
                    if (step.decision != "allow" or step.flags or c.get("gate") or clipped
                            or tool.origin != "project" or not tool.sandboxed
                            or (name == "project_run" and (not receipt_now or receipt_now is previous_receipt
                                or receipt_now.get("head") != head or receipt_now.get("complete") is not True
                                or type(receipt_now.get("exit")) is not int
                                or any(receipt_now.get(k) for k in ("unverified", "background", "omitted",
                                            "timed_out", "capture_incomplete", "changed_during_run"))))):
                        observe_turn = False
                    else:
                        status = (receipt_now or {}).get("exit")
                        error = bool(step.error or (type(status) is int and status != 0))
                        turn_actions.append(key)
                        turn_results.append(("error:" if error else "ok:") + str(status) + "/" + history_digest)
                        turn_changed |= head != self.project.get("head") or name == "project_commit"
                        turn_failed |= error
                mem["hist"] = [*mem["hist"][-60:], [key, head, history_digest, *outcome]]
                path = str(args.get("path") or "")
                if name == "project_read" and path and (not step.error):
                    first, last = (_read_first(args), _int(args.get("to_line")))
                    sparse = "find" in args
                    if removed_pages and not sparse:
                        path_key = _digest(path)
                        for page_key, (a, b) in list(removed_pages.items()):
                            if (
                                page_key[0] == path_key
                                and (b is None or first <= b)
                                and (last is None or a <= last)
                            ):
                                del removed_pages[page_key]
                    if sparse:
                        # Searches never cover the requested span. Retain until a write.
                        mem["reads"].append([len(messages) - 1, path, first, last, "sparse"])
                    else:
                        if not last or not (
                            clipped
                            or "Next page: project_read" in result
                            or "[line clipped" in result
                            or ("[…line cut:" in result)
                        ):
                            supersede(path, (first, last))
                        mem["reads"].append([len(messages) - 1, path, first, last])
                elif tool.kind == "write" and (not step.error) and (name != "todo_write") and (not unchanged):
                    if name in ("project_edit", "project_write") and path:
                        saved_revision = (
                            validating()
                            and (step.decision == "allow")
                            and (tool.origin == "project")
                            and (not c.get("gate"))
                            and (not resume)
                            and (self.live.get("repo_milestones") is True)
                            and callable(self.live.get("git_check"))
                            and (policy.runs_idle == (5, 8))
                            and (
                                not (
                                    mem.get("steer_seen")
                                    or mem.get("steer_pending")
                                    or mem.get("resuming_empty")
                                    or mem["partial"]
                                )
                            )
                            and head
                            and self.project.get("head")
                            and (head != self.project.get("head"))
                            and (len(self.project.get("made") or []) == made_n + 1)
                            and (self.project["made"][-1] == self.project["head"])
                        )
                        if (saved_revision and first_review_head and tool.sandboxed
                                and not (mem.get("refreshed_review") or step.flags or self.project.get("save_error")
                                         or self.project.get("save_uncertain"))):
                            # Inode and timestamp changes alone are not progress.
                            # Only a full save can supply a digest. Unknown prior
                            # contents require a native edit or verified creation.
                            digest = snapshot_delivery().get(path)
                            comparable = (name == "project_edit" or path in reviewed_blobs
                                          or self.project.get("created_in_save") is True)
                            if digest and comparable and digest != reviewed_blobs.get(path):
                                revised_delivery_head = self.project["head"]
                        edited = name == "project_edit" and saved_revision
                        if (repeat_failure and saved_revision and tool.sandboxed and not step.flags
                                and name == "project_write" and not args.get("append") and repeat_blobs.get(path)
                                and (new_digest := snapshot_delivery().get(path)) and new_digest != repeat_blobs[path]):
                            repeat_revision = self.project["head"]
                        if edited and mem["errors"]:
                            repeat_failure = repeat_revision = None
                            # A new confirmed edit can legitimately need the same
                            # failing test. Preserve diagnostic history, unresolved
                            # checks, flip detection and the overall task deadline.
                            mem["errors"].clear()
                            mem["retry_after_edit"] = mem.get("retry_after_edit", 0) + 1
                            if decisions is not None:
                                decisions.recovery()
                        supersede(path, edited=edited)
                    wrote_now = True
                    review = mem.get("reviewed_at_limit")
                    if (
                        review
                        and (not review.get("second"))
                        and (not mem.get("delivered_at_limit"))
                        and validating()
                        and (self.live.get("repo_milestones") is True)
                        and (name == "project_edit")
                        and path
                        and (tool.origin == "project")
                        and (step.decision == "allow")
                        and head
                        and (head != self.project.get("head"))
                        and (len(self.project.get("made") or []) > made_n)
                    ):
                        review["repair_head"] = self.project["head"]
                    if (
                        validating()
                        and mem["nudged"]
                        and (mem.get("rearmed", 0) < 2)
                        and head
                        and (self.project.get("head") != head)
                        and (len(self.project.get("made") or []) > made_n)
                    ):
                        mem["nudged"] = False
                        mem["rearmed"] = mem.get("rearmed", 0) + 1
                    mem["runs_idle"], mem["wrote_at"] = (0, gen)
                    for p in (
                        [path]
                        if path
                        else [str(x) for x in args.get("paths") or []] or [str(args.get("to") or "")]
                    ):
                        if p:
                            mem["files"] = {
                                **{k: v for k, v in mem["files"].items() if k != p},
                                p: name.removeprefix("project_"),
                            }
                    mem["files"] = dict(list(mem["files"].items())[-40:])
                if name == "todo_write" and (not step.error):
                    mem["todo_at"] = gen
                    if hooks.on_plan:
                        hooks.on_plan(todo_plan(self.project.get("todos") or [], lang))
                if (observe_turn and not queue and len(turn_results) == batch_size
                        and (flip >= FLIP_AT[2] or same_fail >= SAME_FAIL_AT[1]
                             or same_error >= SAME_ERROR_END
                             or (failures and failures >= policy.same_error and not revised_recovery))
                        and direct_review()):
                    review_before_stop = True
                    break
                if (
                    failures
                    and failures >= policy.same_error
                    and not revised_recovery
                    and (not mem["steer_pending"])
                    and (not (box and box.waiting()))
                ):
                    return finish("stuck", wrap_up("stuck", n=failures), "command_failure")
                if flip >= FLIP_AT[2]:
                    return finish("no_progress", wrap_up("no_progress"), "flip")
                if same_fail >= SAME_FAIL_AT[1]:
                    return finish("no_progress", wrap_up("no_progress"), "same_check")
                if same_error >= SAME_ERROR_END:
                    # An admitted sibling may already be prefetched. Finish only
                    # this read-only batch, through the ordinary dispatch path.
                    if not (
                        validated_batch and read_batch is not None and queue
                        and tool.origin == "project" and tool.kind == "read"
                        and tool.read_only and tool.sandboxed and tool.after is None
                        and step.decision == "allow" and not step.flags
                        and step.info["studio"].get("failed", {}).get("code") == "tool_error"
                        and not (policy.tainted or run.flagged or policy.ask_runs or mem.get("steer_pending"))
                        and policy.calls + len(queue) <= policy.tool_calls
                    ):
                        return finish("stuck", wrap_up("stuck", n=same_error), "tool_failure")
                    pending_read_stop = same_error
                elif pending_read_stop and step.decision == "allow" and not (step.error or step.flags):
                    pending_read_stop = 0
                if step.error == "runner_down" or "runner_down" in str(step.error or ""):
                    self.tools.pop("project_run", None)
                    offered = [t.schema for t in self.tools.values()]
                    offered_names = set(self.tools)
            if review_before_stop:
                pre = {}
                continue
            if controller is not None:
                if observe_turn and direct_ok() and len(turn_results) == batch_size:
                    controller.observe(gen, tuple(turn_actions), tuple(turn_results),
                                       head=self.project.get("head"), changed=turn_changed,
                                       edited=wrote_now, failed=turn_failed,
                                       # One complete source window only. Unknown and mixed
                                       # groups are not evidence of redundant reading.
                                       coverage=coverage if batch_size == 1 else None)
                else:
                    controller.rejected()
            if pending_read_stop:
                return finish("stuck", wrap_up("stuck", n=pending_read_stop), "read_batch_failure")
            pre = {}
            if (
                wrote_now
                and gen == policy.max_steps
                and (policy.extended or policy.extend_steps <= 0)
                and reserve_page(final_batch=True)
            ):
                continue
            repeated_batches = repeated_batches + 1 if batch_size and refused_checks == batch_size else 0
            if repeated_batches >= 2 and (not mem["steer_pending"]) and (not (box and box.waiting())):
                if direct_review():
                    continue
                return finish("no_progress", wrap_up("inconclusive"), "replays")
            if wrote_now:
                mem.pop("inspection_due", None)
                mem["idle"] = 0
            remind = self._todo_reminder(mem, gen)
            if remind:
                messages.append({"role": "user", "content": harness_note(remind)})
            # Only accelerate the ordinary idle path after an ignored nudge.
            # Keep the existing delivery review and its chance to request Git.
            # Any other generation breaks adjacency without consuming its turn.
            if mem["idle"] >= policy.no_progress or (
                unit_streak >= policy.no_progress and mem["nudged"] and not budget_left()
                and not (hooks.cancel and hooks.cancel.is_set())
            ):
                if mem["nudged"]:
                    if not queue and (review := submission_review(idle=True)):
                        mem["idle_finish_review"] = 1
                        last_gate_serial = self.project.get("check_serial", 0)
                        mem["gates"] += 1
                        mem["idle"] = 0
                        messages.append({"role": "user", "content": harness_note(review)})
                        continue
                    return finish("no_progress", wrap_up("no_progress"), "idle")
                mem["nudged"], mem["idle"] = (True, 0)
                message = READ_NUDGE[lang] if set(self.tools) == {"project_read"} else NUDGE[lang]
                check = getattr(self, "live", {}).get("git_check")
                if (
                    callable(check)
                    and (not mem.get("git_stall"))
                    and mem["files"]
                    and (not budget_left())
                    and (
                        not (
                            self.extra.get("page")
                            or run.flagged
                            or policy.tainted
                            or policy.ask_runs
                            or mem.get("steer_pending")
                            or mem.get("resuming_empty")
                            or mem["partial"]
                            or (box and box.waiting())
                            or (hooks.cancel and hooks.cancel.is_set())
                        )
                    )
                    and (policy.ran < policy.execs)
                    and (mem["runs_idle"] < policy.runs_idle[1])
                ):
                    mem["git_stall"] = True
                    if notice := check():
                        message += " " + notice + " Verify the diff and follow the user's Git instructions."
                if (
                    validating()
                    and self.live.get("repo_milestones") is True
                    and callable(check)
                    and (policy.ran < policy.execs)
                    and (policy.end_gates > 0)
                    and (not budget_left())
                    and ("project_run" in self.tools)
                    and (not (box and box.waiting()))
                    and (not (hooks.cancel and hooks.cancel.is_set()))
                ):
                    message = (
                        work_evidence.review_stalled_change(self.project, mem, self.live.get("idle_review"))
                        or message
                    )
                messages.append({"role": "user", "content": harness_note(message)})

    def _state_lines(self, mem: dict, lang: str) -> str:
        fr = lang != "en"
        project = self.project
        rows = []
        files = mem.get("files") or {}
        if files:
            rows.append(
                ("- Fichiers changés ce tour" if fr else "- Files changed this turn")
                + f" ({len(project.get('made') or [])} versions) : "
                + ", ".join((f"{p} ({op})" for p, op in list(files.items())[-20:]))
            )
        else:
            rows.append("- Aucun fichier changé pour l'instant." if fr else "- No file changed so far.")
        todos = project.get("todos") or []
        if todos:
            rows.append(
                ("- Liste de tâches : " if fr else "- To-do list: ")
                + "; ".join(f"[{t.get('status')}] {t.get('text')}" for t in todos)
            )
        head = self.head() if callable(self.head) else project.get("head")
        last = project.get("last_run") or {}
        if last:
            state = (
                ("délai dépassé" if fr else "timed out")
                if last.get("timed_out")
                else f"exit {last['exit']}" if type(last.get("exit")) is int
                else ("statut indisponible" if fr else "status unavailable")
            )
            stale = (
                ""
                if last.get("head") == head
                else " (avant tes derniers changements)"
                if fr
                else " (before your last changes)"
            )
            if reason := work_evidence.suite_notice(last, "fr" if fr else "en"):
                state = reason
            elif last.get("unverified"):
                state = "résultat indisponible" if fr else "result unavailable"
            elif last.get("ok") and last.get("empty_suite"):
                state = "aucun test exécuté" if fr else "no tests run"
            elif last.get("ok") and any(last.get(k) for k in (
                "truncated", "clipped", "omitted", "capture_incomplete", "checked_tail"
            )):
                state = "sortie partielle" if fr else "partial output"
            rows.append(
                ("- Dernière commande : " if fr else "- Last command: ")
                + f"`{str(last.get('command') or '')[:160]}` → {state}{stale}"
                + (
                    "\n  " + str(last.get("error") or "")[-600:].replace("\n", "\n  ")
                    if not last.get("ok") and last.get("error")
                    else ""
                )
            )
        else:
            rows.append("- Aucune commande lancée pour l'instant." if fr else "- No command run so far.")
        if pending := work_evidence.summary(project, head, lang):
            rows.append("- " + pending)
        if diagnostic := work_evidence.diagnostic(project, lang):
            rows.append("- " + diagnostic)
        page = project.get("last_page") or {}
        if head and page.get("head") == head and page.get("prior_js"):
            rows.append("- " + PRIOR_JS[lang].format(error=page["prior_js"]))
        if page.get("checked") and (not page.get("prior_js") or page.get("problems")):
            probs = "; ".join(page.get("problems") or [])[:400]
            ok = ("sans problème" if fr else "no problem") if page.get("ok") else probs or "?"
            stale = (
                "" if page.get("head") == head else " (version précédente)" if fr else " (an earlier version)"
            )
            rows.append(("- Dernière vérification de la page : " if fr else "- Last page check: ") + ok + stale)
        running = [
            f"{k} (`{str(t.get('command') or '')[:80]}`)"
            for k, t in (project.get("bg") or {}).items()
            if isinstance(t, dict) and t.get("status") == "running"
        ]
        if running:
            rows.append(
                ("- Tâches en arrière-plan en cours : " if fr else "- Background tasks running: ")
                + ", ".join(running)
            )
        return "\n".join(unforge(r) for r in rows)

    def _restored(self, mem: dict, window: int, cpt: float) -> list[dict]:
        from birds.harness import guard

        reread = self.live.get("reread")
        if not callable(reread) or not window:
            return []
        lang = self.lang if self.lang in LANGS else "fr"
        cap = int(window * RESTORE_SHARE * cpt)
        parts = []
        for path, op in reversed(list((mem.get("files") or {}).items())):
            if len(parts) >= RESTORE_FILES:
                break
            if op in ("delete", "move"):
                continue
            try:
                text = reread(path, cap)
            except Exception:
                text = None
            if text:
                parts.append(f"{path}:\n{text}")
        if not parts:
            return []
        data = unforge(guard.defang(guard.redact("\n\n".join(parts))))
        return [
            {"role": "user", "content": harness_note(RESTORED[lang]) + "\n" + guard.wrap_untrusted(data, lang)}
        ]

    def _todo_reminder(self, mem: dict, gen: int) -> str:
        left = [t["text"] for t in self.project.get("todos") or [] if t.get("status") != "done"]
        at = int(mem.get("todo_at", 0) or 0)
        if not left or gen - at < TODO_EVERY:
            return ""
        mem["todo_at"] = gen
        lang = self.lang if self.lang in LANGS else "fr"
        return TODO_REMIND[lang].format(n=gen - at, items="; ".join(left[:5]))

    def _steered(self, mem: dict, box) -> list[str]:
        got = [*mem["steer_pending"], *(box.take() if box is not None else [])]
        mem["steer_pending"] = []
        out, ids = ([], [])
        for item in got:
            sid = str(item.get("id") or "")
            if not sid or sid in mem["steer_seen"]:
                continue
            mem["steer_seen"] = [*mem["steer_seen"][-40:], sid]
            ids.append(sid)
            out.append(unforge(str(item.get("text") or "")[:STEER_CHARS]))
        if ids and callable(self.live.get("emit")):
            try:
                self.live["emit"]({"type": "work_steer_seen", "ids": ids})
            except Exception:
                pass
        return out

    def _background_notes(self) -> str:
        poll = self.live.get("bg_poll")
        if not callable(poll):
            return ""
        try:
            got = poll()
        except Exception:
            return ""
        if not got:
            return ""
        lang = self.lang if self.lang in LANGS else "fr"
        return BG_ENDED[lang] + "\n" + "\n".join(f"- {unforge(x)}" for x in got)

    def _call_time(self, tool, args: dict) -> float:
        if getattr(tool, "name", "") == "check_page":
            return 60.0
        if getattr(tool, "name", "") == "read_page":
            return 2 * self.agent.cfg.http_timeout + 5.0
        if getattr(tool, "name", "") == "project_output":
            wait = args.get("wait_s")
            return 10.0 + (float(wait) if isinstance(wait, int) and (not isinstance(wait, bool)) else 0.0)
        if getattr(tool, "name", "") == "project_run" and args.get("background") is True:
            return 30.0
        if getattr(tool, "kind", "") != "exec":
            return 5.0
        cfg = self.agent.cfg
        wall = float(getattr(cfg, "runner_wall_s", 0) or 0) or float(getattr(cfg, "python_wall_s", 30) or 30)
        want = args.get("timeout_s")
        if "timeout_s" not in args and getattr(tool, "name", "") == "project_run":
            metadata = getattr(tool, "info", None)
            default = metadata.get("run_default_s") if isinstance(metadata, dict) else None
            if type(default) is int and default > 0:
                want = default
        if isinstance(want, int | float) and (not isinstance(want, bool)):
            wall = max(5.0, min(float(want), wall))
        return wall + 10.0

    def _late_failure_note(self, mem, observations, since, cancel):
        """One new live failure can challenge closing. Never interpret tool text."""
        policy = self.policy
        tool = self.tools.get("project_run")
        if (
            type(since) is not int or since <= 0 or not mem.get("test_notice")
            or policy.end_gates <= 0 or mem["gates"] != policy.end_gates
            or self.live.get("repo_milestones") is not True or self.live.get("pre_edit_allowed") is not True
            or mem.get("steer_seen") or (cancel is not None and cancel.is_set())
            or not tool or tool.origin != "project" or policy.capped(tool)
            or policy.ran >= policy.execs or mem["runs_idle"] >= policy.runs_idle[1]
            or self.project.get("check_overflow") or self.project.get("save_uncertain")
            or self.project.get("save_error")
        ):
            return ""
        head = self.project.get("head")
        # Only the host's recent displayed failures retained by this run qualify.
        # Another selection, revision, or later attempt can retire the exact row.
        current = (self.project.get("check_evidence") or {}).values()
        for row, _ in reversed(observations):
            if (not head or row.get("head") != head or row.get("status") != "failed"
                    or row.get("partial_output") or not any(r is row for r in current)
                    or not (label := work_evidence.check_label(row, self.lang))
                    or row["check_number"] <= since):
                continue
            return label + " · " + work_evidence.next_check(self.project, head, self.lang)
        return ""

    def _gate(self, mem: dict, spent: str, unproven_page=None) -> tuple[str, str] | None:
        if spent or self.policy.end_gates <= 0:
            return None
        lang = self.lang if self.lang in LANGS else "fr"
        left = [t["text"] for t in self.project.get("todos") or [] if t.get("status") != "done"]
        check = getattr(self, "live", {}).get("git_check")
        can_review = (
            callable(check)
            and (not (self.policy.tainted or self.policy.ask_runs))
            and (self.policy.ran < self.policy.execs)
            and ("project_run" in self.tools)
            and (
                mem.get("runs_idle", 0) < self.policy.runs_idle[1]
                or (
                    self.policy.runs_idle == (5, 8)
                    and mem.get("runs_idle") == 8
                    and (not self.extra.get("page"))
                    and work_evidence.local_delivery(self.project, mem, self.project.get("head"))
                )
            )
        )
        if (
            can_review
            and "git_review_head" in mem
            and (not mem.get("git_after_repair"))
            and (not self.extra.get("page"))
            and self.project.get("made")
            and (current := (self.head() if callable(self.head) else self.project.get("head")))
            and (current == self.project["made"][-1])
            and (current != mem["git_review_head"])
            and work_evidence.current_test(self.project, current)
        ):
            mem["git_after_repair"] = mem["git_notice"] = True
            if notice := check():
                return (
                    "note",
                    notice
                    + " Check the diff against the request and follow the user's Git instructions. Never stage unrelated files or claim a commit without evidence.",
                )
        if mem["gates"] >= self.policy.end_gates:
            page = self.project.get("last_page") or {}
            if (
                self.extra.get("page")
                and "check_page" in self.tools
                and (not mem.get("final_page_checked"))
                and (page.get("prior_js") or (page.get("checked") and page.get("problems")))
                and (not page.get("ok"))
                and (not self.project.get("web_missing"))
                and callable(self.head)
                and (current := self.head())
                and (page.get("head") != current)
            ):
                mem["final_page_checked"] = True
                return ("check", "")
            if left and (not mem.get("todo_told")):
                mem["todo_told"] = True
                return ("note", GATE_TODO[lang].format(items="; ".join(left[:5])))
            return None
        if can_review and (not mem.get("git_notice")):
            current = self.head() if callable(self.head) else self.project.get("head")
            mem.setdefault("git_review_head", current)
            latest = self.project.get("last_run") or {}
            if (
                not work_evidence.summary(self.project, current, lang)
                and (not work_evidence.diagnostic(self.project, lang))
                and (not (latest and (not latest.get("ok") or latest.get("unverified"))))
                and (notice := check())
            ):
                mem["git_notice"] = True
                return (
                    "note",
                    notice + " Verify the diff against the request. Do not claim a commit without evidence.",
                )
        receipt = getattr(self, "live", {}).get("delivery_check")
        if (
            callable(receipt)
            and (not mem.get("delivery_notice"))
            and (not (self.policy.tainted or self.policy.ask_runs))
            and (receipt() == "missing")
        ):
            mem["delivery_notice"] = True
            return (
                "note",
                "Le fichier Office demandé est absent ou son conteneur est invalide. Vérifie le chemin, corrige la création et rouvre le fichier avant de conclure."
                if lang == "fr"
                else "The requested Office file is missing or its package is invalid. Inspect the path and any errors, fix the cause, then reopen the saved file. Do not claim delivery without evidence.",
            )
        last = self.project.get("last_run") or {}
        head = self.head() if callable(self.head) else self.project.get("head")
        mem.pop("retry_directory", None)
        incomplete = not last.get("complete") and len(last.get("command") or "") == 300
        missing_dir = last.get("directory") and (
            not getattr(self.tools.get("project_run"), "info", {}).get("atelier")
        )
        if last.get("unverified") or (last.get("head") != head and (incomplete or missing_dir)):
            if not mem.get("unverified_told"):
                mem["unverified_told"] = True
                mem["artifact_reminder_head"] = head
                return ("note", GATE_UNVERIFIED[lang])
            last = {}
        if last and (not last.get("ok")):
            if last.get("head") == head:
                if (
                    head
                    and self.extra.get("page")
                    and ("check_page" in self.tools)
                    and (not self.project.get("web_missing"))
                    and ((self.project.get("last_page") or {}).get("head") != head)
                    and (mem.get("fallback_page_at") != head)
                ):
                    mem["fallback_page_at"] = head
                    return ("check", "")
                state = "timeout" if last.get("timed_out") else f"exit {last.get('exit')}"
                return ("note", GATE_FAILED[lang].format(cmd=last.get("command", "")[:120], state=state))
        browser_due = (
            self.extra.get("page")
            and "check_page" in self.tools
            and ((self.project.get("last_page") or {}).get("head") != head)
        )
        if (
            "project_run" in self.tools
            and last
            and (not self.policy.ask_runs)
            and (not self.policy.tainted)
            and (not (browser_due and mem["gates"] + 1 >= self.policy.end_gates))
        ):
            atelier = bool(getattr(self.tools["project_run"], "info", {}).get("atelier"))
            replay = work_evidence.retry(self.project, head, subdirectories=atelier)
            if (
                not replay
                and head
                and (last.get("head") != head)
                and (not self.project.get("check_evidence"))
                and work_evidence.replayable(last)
            ):
                replay = last
            if replay:
                mem["retry_directory"] = replay.get("directory") or ""
                return ("rerun", replay["command"])
        if self.project.get("web_missing") and self.project.get("head") == head:
            missing = self.project["web_missing"]
            if mem.get("web_retry") != missing:
                mem["web_retry"] = missing
                return ("note", missing_web_note(missing, lang))
            return None
        if self.extra.get("page") and "check_page" in self.tools and (head or not self.extra.get("new")):
            page = self.project.get("last_page") or {}
            if not page or page.get("head") != head:
                return ("check", "")
            if head and page.get("prior_js"):
                return ("note", PRIOR_JS[lang].format(error=page["prior_js"]))
            if (
                page.get("checked")
                and (not page.get("ok"))
                and (page is not unproven_page)
                and (not page.get("incomplete"))
                and (not page.get("replay_exhausted"))
            ):
                return (
                    "note",
                    GATE_PAGE[lang].format(problems="; ".join(page.get("problems") or [])[:600] or "?"),
                )
        if pending := work_evidence.summary(self.project, head, lang):
            if mem.get("test_notice") != (notice := _digest(str(head) + pending)):
                mem["test_notice"] = notice
                return ("note", pending + " " + work_evidence.next_check(self.project, head, lang))
        if (
            not pending
            and "project_run" in self.tools
            and (not self.extra.get("page"))
            and (not (self.policy.ask_runs or self.policy.tainted))
            and (not left)
            and (diagnostic := work_evidence.diagnostic(self.project, lang))
        ):
            stamp = _digest(str(self.project["script_diagnostic"]))
            if mem.get("script_notice") != stamp:
                mem["script_notice"] = stamp
                mem["artifact_reminder_head"] = head
                return ("note", diagnostic)
        test_gap = getattr(self, "live", {}).get("test_gap")
        if (
            callable(test_gap)
            and (not mem.get("test_gap_told"))
            and (not pending)
            and ("project_run" in self.tools)
            and (self.policy.ran < self.policy.execs)
            and (mem.get("runs_idle", 0) < self.policy.runs_idle[1])
            and (
                not (
                    self.policy.tainted
                    or self.policy.ask_runs
                    or self.extra.get("page")
                    or mem.get("steer_pending")
                    or mem.get("steer_seen")
                    or mem.get("partial")
                    or mem.get("resuming_empty")
                )
            )
            and (gap := test_gap())
        ):
            mem["test_gap_told"] = True
            mem["artifact_reminder_head"] = head
            return (
                "note",
                gap
                + " If permitted, run the requested checks on the saved revision. Do not repeat a completed action. If blocked, explain the limitation.",
            )
        if (
            head
            and self.project.get("made")
            and ("project_run" in self.tools)
            and (not (self.policy.ask_runs or self.policy.tainted or self.extra.get("page")))
            and (not pending)
            and (not mem.get("artifact_notice"))
            and (not left)
            and (mem.get("artifact_reminder_head") != head)
            and (not last or last.get("head") != head or work_evidence.probe(last)
                 or (callable(unchecked := getattr(self, "live", {}).get("unchecked_save"))
                     and not any(mem.get(k) for k in ("steer_seen", "steer_pending", "partial", "resuming_empty"))
                     and self.policy.ran < self.policy.execs and mem.get("runs_idle", 0) < self.policy.runs_idle[1]
                     and unchecked(last, head)))
            and (
                not (
                    mem.get("checked_before_inspection") == head
                    and (not mem.get("steer_seen"))
                    and (not mem.get("steer_pending"))
                    and work_evidence.current_test(self.project, head)
                )
            )
        ):
            mem["artifact_notice"] = True
            return (
                "note",
                "Le résultat enregistré reste à vérifier. Relis-le et teste une contrainte qui pourrait échouer. Si le contrôle est impossible, précise cette limite."
                if lang == "fr"
                else "The saved result needs an independent check. Reopen it and test one observable constraint that could fail. If this is impossible, report that limitation.",
            )
        if left and (not mem.get("todo_told")):
            mem["todo_told"] = True
            return ("note", GATE_TODO[lang].format(items="; ".join(left[:5])))
        return None


STEER_MAX = 8
STEER_CHARS = 8000


class SteerBox:
    def __init__(self):
        self._lock = threading.Lock()
        self._items: list[dict] = []
        self.closed = False

    def put(self, item: dict) -> bool:
        with self._lock:
            if self.closed or len(self._items) >= STEER_MAX:
                return False
            self._items.append(
                {"id": str(item.get("id") or "")[:32], "text": str(item.get("text") or "")[:STEER_CHARS]}
            )
            return True

    def waiting(self) -> bool:
        with self._lock:
            return bool(self._items)

    def take(self) -> list[dict]:
        with self._lock:
            out, self._items = (self._items, [])
            return out

    def close(self) -> list[dict]:
        with self._lock:
            self.closed = True
            out, self._items = (self._items, [])
            return out


class Steering:
    TTL = 900.0

    def __init__(self):
        self._lock = threading.Lock()
        self._boxes: dict[str, tuple[float, SteerBox]] = {}

    def open(self, run_id: str) -> SteerBox:
        box = SteerBox()
        now = time.monotonic()
        with self._lock:
            self._boxes = {k: v for k, v in self._boxes.items() if now - v[0] < self.TTL and (not v[1].closed)}
            self._boxes[run_id] = (now, box)
        return box

    def deliver(self, run_id: str, item: dict) -> bool:
        with self._lock:
            got = self._boxes.get(run_id)
        return bool(got) and got[1].put(item)

    def close(self, run_id: str, box: SteerBox) -> list[dict]:
        with self._lock:
            got = self._boxes.get(run_id)
            if got is not None and got[1] is box:
                self._boxes.pop(run_id)
        return box.close()


STEER = Steering()


def todo_plan(todos: list[dict], lang: str) -> dict:
    mark = {"pending": "todo", "in_progress": "running", "done": "done", "completed": "done"}
    items = [
        {"kind": "todo", "label": t["text"][:60], "status": mark.get(t.get("status"), "todo")} for t in todos
    ]
    return {
        "items": items,
        "done": sum(i["status"] == "done" for i in items),
        "total": len(items),
        "final": False,
        "source": "model",
    }


def check_line(project: dict, lang: str) -> str:
    last = project.get("last_run") or {}
    fr = lang != "en"
    out = ""
    if last:
        cmd = str(last.get("command") or "")[:80]
        if reason := work_evidence.suite_notice(last, lang):
            out = f"`{cmd}` — {reason}."
        elif last.get("unverified"):
            out = f"Résultat indisponible pour `{cmd}`." if fr else f"Result unavailable for `{cmd}`."
        elif last.get("ok"):
            out = f"Commande `{cmd}` terminée sans erreur." if fr else f"Command `{cmd}` ended without error."
        else:
            state = (
                ("délai dépassé" if fr else "timed out")
                if last.get("timed_out")
                else f"exit {last.get('exit')}"
            )
            out = (
                f"Dernière vérification : `{cmd}` échoue ({state})."
                if fr
                else f"Last check: `{cmd}` fails ({state})."
            )
    if outstanding := work_evidence.summary(project, project.get("head"), lang):
        out = (out + "\n" if out else "") + outstanding
    elif contrast := work_evidence.contrast_note(project, lang):
        out = (out + "\n" if out else "") + contrast
    page = project.get("last_page") or {}
    if page.get("checked"):
        n = len(page.get("problems") or [])
        said = (
            (
                "Page vérifiée dans un navigateur (360 et 1280 px) : elle s'affiche, sans erreur JavaScript."
                if fr
                else "Page checked in a browser (360 and 1280 px): it renders, no JavaScript error."
            )
            if page.get("ok")
            else f"Page vérifiée dans un navigateur : {n} problème{('s' if n > 1 else '')} restant{('s' if n > 1 else '')}."
            if fr
            else f"Page checked in a browser: {n} problem{('s' if n != 1 else '')} left."
        )
        if page.get("incomplete"):
            said = "Vérification incomplète dans le navigateur." if fr else "Browser verification incomplete."
        out = (out + "\n" if out else "") + said
    return out
