"""Fixed guidance for a budgeted recovery turn in an authorized Git task.

The caller owns evidence, permissions and retry limits. In particular, "failed"
means a confirmed assertion failure on the current revision. An incomplete run
or an arbitrary nonzero command is not such evidence.
"""


def hint(
    reason: str, *, prior_edit: bool, test_requested: bool, interrupted_twice: bool = False
) -> str:
    """Choose a bounded instruction, or abstain when the state is inconsistent."""
    if type(reason) is not str or any(
        type(flag) is not bool for flag in (prior_edit, test_requested, interrupted_twice)
    ):
        return ""

    if reason == "review" and prior_edit and test_requested:
        return (
            "Check one outstanding delivery requirement with a fresh permitted call. "
            "Do not replay work. If all requirements are met, answer briefly."
        )

    if reason == "failed":
        step = (
            "Keep the patch. Target only the observed failure. Do not rerun unchanged code."
            if prior_edit
            else "Use the failure already observed. Inspect its cause or make a minimal requested fix."
        )
    elif reason == "check" and prior_edit and test_requested:
        step = "Keep the patch. Run only the requested test still missing on this revision."
    elif reason in ("reproduce", "slice") and not prior_edit:
        if reason == "reproduce" and test_requested and not interrupted_twice:
            step = "Use any known failure to target its cause. Otherwise try one untried requested check."
        else:
            step = "If a fix is requested and clear, edit only the affected lines. Otherwise inspect one gap."
    else:
        return ""

    lead = "Cut off again." if interrupted_twice else "Output cut off."
    return f"{lead} Send one short, fresh, permitted tool call. {step}"
