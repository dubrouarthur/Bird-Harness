"""Bounded advice on an existing turn. No tools, state writes or replay."""

from . import work_evidence


_SLICE = (
    "If the cause is clear and an edit is requested, make one small, complete change "
    "to the relevant code now. Prefer a targeted edit over rewriting the file. "
    "If evidence is missing, inspect only the specific gap. Follow the requested order."
)
_REPRODUCE = (
    "Before designing the full patch, take one short step to reproduce a requested behavior "
    "with an already permitted check. Respect the user's sequence and scope."
)
_CHECK = (
    "The saved revision needs a fresh check. Take one short step to verify the changed behavior "
    "using the requested test, if permitted. Do not rewrite the patch."
)
_REVIEW = (
    "A requested test passed on this revision. Review outstanding behavior and local delivery "
    "requirements against the evidence. A passing check does not establish delivery."
)


def advice(project, mem, steps, *, test_gap, git_observation):
    return diagnose(project, mem, steps, test_gap=test_gap, git_observation=git_observation)[0]


def _inspection(command, git_observation):
    """Classify an already executed observation. Never interpret or replay shell syntax."""
    if not command or len(command) > 1024:
        return False
    parts = command.split("&&")
    if len(parts) > 4:
        return False
    for part in parts:
        atom = part.strip(" \t")
        if not atom or not (git_observation(atom) or atom in (
                "git branch --show-current", "git rev-parse --abbrev-ref HEAD",
                "pwd", "ls", "ls -a", "ls -l", "ls -la", "ls -al", "ls -lah", "ls -alh")):
            return False
    return True


def _plan(args, project):
    """Only a successful local todo replacement is neutral, never evidence."""
    if not isinstance(args, dict) or set(args) != {"todos"} or not project.get("todos"):
        return False
    rows = args["todos"]
    return (isinstance(rows, list) and 1 <= len(rows) <= work_evidence.TODO_MAX
            and all(isinstance(row, dict) and set(row) <= {"text", "status", "id"}
                    and isinstance(row.get("text"), str) and 0 < len(row["text"]) <= 120
                    and row["text"].strip() and row.get("status") in ("pending", "in_progress", "done", "completed")
                    and isinstance(row.get("id", ""), str) and len(row.get("id", "")) <= 8
                    for row in rows))


def diagnose(project, mem, steps, *, test_gap, git_observation):
    """Return only fixed advice and a fixed reason. Never expose inputs to telemetry."""
    head = project.get("head")
    if not head or not steps or not callable(test_gap) or not callable(git_observation):
        return "", "context"
    if (any(project.get(k) for k in ("save_error", "save_uncertain", "external_revision_seen",
                                     "script_diagnostic", "check_overflow"))
            or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "malformed",
                                        "asset_recovery", "read_retry_only", "delivered_at_limit",
                                        "gates", "runs_refused", "tool_errors", "finish_review"))):
        return "", "guarded"
    last = project.get("last_run") or {}
    checks = (project.get("check_evidence") or {}).values()
    if any(not row.get("head") or row.get("status") != "ok" or row.get("confirmed_summary") is not True
           or row.get("partial_output") or row.get("regression") for row in checks):
        return "", "evidence"
    edited = False
    read = False
    run = None
    ran_since_edit = False
    for step in steps:
        if step.decision != "allow" or step.error or step.flags or step.repairs:
            return "", "action"
        if step.tool in ("project_write", "project_edit"):
            edited = True
            ran_since_edit = False
        elif step.tool == "project_run":
            run = step.arguments
            ran_since_edit = True
            if run.get("background") or not isinstance(run.get("command"), str):
                return "", "command"
            # The standalone receipt trims its command. Restrict normalization
            # here to harmless surrounding shell whitespace, never operators.
            command = run["command"].strip(" \t\n")
            if not _inspection(command, git_observation):
                # Only a recognized test can follow inspection on the advice path.
                if not any(row.get("command") == command and
                           row.get("directory") == run.get("directory", "") for row in checks):
                    return "", "command"
        elif step.tool == "project_read":
            read = True
        elif step.tool != "todo_write" or not _plan(step.arguments, project):
            return "", "action"
    if run is not None:
        if (not last.get("head") or (last.get("head") == head) != ran_since_edit
                or last.get("command") != command
                or last.get("directory", "") != run.get("directory", "")
                or last.get("complete") is not True or last.get("ok") is not True
                or type(last.get("exit")) is not int or last["exit"] != 0
                or any(last.get(k) for k in ("unverified", "timed_out", "changed_during_run", "omitted",
                                             "checked_tail", "background", "error", "empty_suite", "suite_issue"))):
            return "", "receipt"
    elif last or checks:
        return "", "receipt"
    made = project.get("made")
    if not edited:
        if made or mem.get("files") or checks or (last and last["head"] != head):
            return "", "revision"
        if not read and run is None:
            return "", "context"
        return _REPRODUCE, "reproduce"
    if not made or made[-1] != head or not mem.get("files"):
        return "", "revision"
    if not any(row["head"] == head for row in checks):
        return _CHECK, "check"
    if work_evidence.current_test(project, head) and test_gap() == "":
        return _REVIEW, "review"
    return "", "gap"

def forecast(router, history):
    """Only allow four categories across the optional predictor boundary."""
    if not history:
        return ()
    try:
        labels = router(history)
    except Exception:
        return ()
    if (type(labels) is tuple and len(labels) == 3
            and all(type(x) is str and x in ("read", "edit", "run", "other") for x in labels)):
        return labels
    return ()


def suggest(project, mem, steps, *, test_gap, git_observation, router, log, interrupted):
    """After a cut, evidence owns recovery. Otherwise intervene only before a likely edit."""
    hint, reason = diagnose(project, mem, steps, test_gap=test_gap, git_observation=git_observation)
    if router is None or log is None:
        return hint if interrupted else ""
    pred = forecast(router, log.encode(interrupted=interrupted)) if hint else ()
    if not interrupted:
        if reason == "reproduce" and pred and pred[-1] == "edit":
            hint, reason = _SLICE, "slice"
        elif hint:
            hint, reason = "", "abstain" if pred else "unavailable"
    log.plan_graph(reason, hint, pred)
    return hint
