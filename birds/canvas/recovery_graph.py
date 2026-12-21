"""Fixed advice for an existing empty-length retry. No tools, state writes or replay."""

from . import work_evidence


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
    """Choose a single fixed sentence from host receipts, never tool or model text."""
    head = project.get("head")
    if (not head or not steps or not callable(test_gap)
            or any(project.get(k) for k in ("save_error", "save_uncertain", "external_revision_seen",
                                            "script_diagnostic", "check_overflow"))
            or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "malformed",
                                        "asset_recovery", "read_retry_only", "delivered_at_limit",
                                        "gates", "runs_refused", "tool_errors", "finish_review"))):
        return ""
    last = project.get("last_run") or {}
    checks = (project.get("check_evidence") or {}).values()
    if any(not row.get("head") or row.get("status") != "ok" or row.get("confirmed_summary") is not True
           or row.get("partial_output") or row.get("regression") for row in checks):
        return ""
    edited = False
    run = None
    ran_since_edit = False
    for step in steps:
        if step.decision != "allow" or step.error or step.flags or step.repairs:
            return ""
        if step.tool in ("project_write", "project_edit"):
            edited = True
            ran_since_edit = False
        elif step.tool == "project_run":
            run = step.arguments
            ran_since_edit = True
            if run.get("background"):
                return ""
            if not (git_observation(run.get("command")) or run.get("command") in (
                    "git branch --show-current", "git rev-parse --abbrev-ref HEAD")):
                # Only a recognized test can follow inspection on the advice path.
                if not any(row.get("command") == run.get("command") and
                           row.get("directory") == run.get("directory", "") for row in checks):
                    return ""
        elif step.tool != "project_read":
            return ""
    if run is not None:
        if (not last.get("head") or (last.get("head") == head) != ran_since_edit
                or last.get("command") != run.get("command")
                or last.get("directory", "") != run.get("directory", "")
                or last.get("complete") is not True or last.get("ok") is not True
                or type(last.get("exit")) is not int or last["exit"] != 0
                or any(last.get(k) for k in ("unverified", "timed_out", "changed_during_run", "omitted",
                                             "checked_tail", "background", "error", "empty_suite", "suite_issue"))):
            return ""
    elif last or checks:
        return ""
    made = project.get("made")
    if not edited:
        if made or mem.get("files") or checks or (last and last["head"] != head):
            return ""
        return _REPRODUCE
    if not made or made[-1] != head or not mem.get("files"):
        return ""
    if not any(row["head"] == head for row in checks):
        return _CHECK
    if work_evidence.current_test(project, head) and test_gap() == "":
        return _REVIEW
    return ""
