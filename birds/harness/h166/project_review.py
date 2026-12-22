"""One project review strategy across SDK hosts. The host retains all permissions."""

import re

_SCRIPT = re.compile(r"(?:[a-zA-Z0-9_][a-zA-Z0-9_-]*/){0,4}[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,80}\.(?:js|mjs)")
_RESTRICTED = re.compile(
    r"\b(?:sans|aucun\w*|ne|pas|jamais|uniquement|seulement|no|never|avoid|do not|only|without|skip|don.t)\b", re.I
)


def syntax_check(entry, files, links, changes):
    """Suggest a bounded parser check. Project data cannot supply command syntax."""
    if not entry or entry not in files or "package.json" in files:
        return ""
    if re.search(r"""<script\b[^>]*\btype\s*=\s*['"]?module\b""", files[entry], re.I):
        return ""
    candidates = []
    for path in dict.fromkeys(links):
        if (path in files and changes.get(path) in ("edit", "write") and len(path) <= 120
                and _SCRIPT.fullmatch(path) and not path.endswith(".min.js")):
            candidates.append("node --check ./" + path)
            if len(candidates) == 2:
                break
    return " && ".join(candidates)


def review_source(loop, memory, spent, gate):
    """Ask the model for missing source evidence once, preserving stronger gates."""
    read = loop.live.get("review_sources")
    if spent or not callable(read) or (gate and gate[0] != "check"):
        return gate
    request, project, policy = loop.extra, loop.project, loop.policy
    if not (loop.live.get("web_project_views") and loop.live.get("has_terminal")
            and request.get("new") and request.get("page") and project.get("made")
            and project.get("workspace_kind") == "private"):
        return gate
    if (loop.live.get("project_preferences") or request.get("base") or request.get("attached")
            or project.get("last_run") or project.get("web_missing") or policy.ran or policy.tainted
            or policy.ask_runs or memory.get("syntax_offered") or memory.get("runs_refused")
            or memory.get("steer_seen") or memory.get("steer_pending")
            or memory["gates"] + 1 >= policy.end_gates or policy.calls + 1 >= policy.tool_calls):
        return gate
    tool = loop.tools.get("project_run")
    if not tool or (tool.origin, tool.kind) != ("project", "exec") or policy.capped(tool):
        return gate
    words = request.get("words", "")
    if len(words) >= 2000 or _RESTRICTED.search(words):
        return gate
    if loop.deadline is not None and loop.deadline - loop.clock() < loop._call_time(tool, {}) + 65:
        return gate
    head = project["made"][-1]
    if not head or head != project.get("head"):
        return gate
    snapshot = read(head)
    if not snapshot:
        return gate
    command = syntax_check(*snapshot, memory["files"])
    if not command or policy.confirm(tool, {"command": command}):
        return gate
    memory["syntax_offered"] = True
    hint = ("Aucun résultat de terminal pour les scripts modifiés. Si la demande le permet, "
            "vérifie leur syntaxe avec project_run, par exemple " if loop.lang == "fr" else
            "No terminal result for the changed scripts. If the request permits it, "
            "check their syntax with project_run, for example ")
    return "note", hint + command


def retain_reads(loop, memory, *, web, flagged):
    """Keep useful source anchors only while they are current and trusted."""
    if (not web or flagged or loop.project.get("workspace_kind") != "private"
            or loop.policy.tainted or loop.policy.ask_runs or not callable(loop.head)
            or any(memory.get(k) for k in ("steer_seen", "steer_pending", "resuming_empty", "partial"))):
        return False
    expected = loop.project.get("head")
    try:
        return bool(expected and loop.head() == expected)
    except Exception:
        return False


def terminal_hint(live, project, words):
    """A browser observation is never a terminal receipt. No automatic shell invocation."""
    head = (project.get("last_page") or {}).get("head")
    if (not head or not live or not live.get("has_terminal") or live.get("shell_hint") == head
            or (project.get("last_run") or {}).get("head") == head
            or not re.search(r"\b(?:terminal|project_run|shell|ligne de commande|command line)\b", words, re.I)):
        return ""
    live["shell_hint"] = head
    return ("\nThis checked the browser only. No terminal result on this revision. "
            "If the user requested and permits a command, use project_run separately. "
            "Otherwise do not run it. Report any missing verification.")
