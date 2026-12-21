"""Bound local development trials without throwing the submission away.

Use run_checked INSIDE the disposable workspace context. The provider receives
only admitted calls. The independent grader owns the submission and is invoked
once even after a local call quota. Do not use this for historical receipts.
"""


class _Exhausted(Exception):
    pass


def run_checked(run_session, transport, grade, *, call_limit):
    """Return anonymous metering and one strict verdict, or None on interruption.

    run_session accepts the wrapped transport. It must finish all worker
    activity before returning or raising. grade() must independently check
    the submitted snapshot. True and False are the only recognized verdicts.
    A refused/unknown model request or a failed checker remains ungraded.
    """
    if type(call_limit) is not int or call_limit < 1:
        raise ValueError("Choose a positive call limit")
    attempts = receipts = 0
    blocked = interrupted = False

    def send(*args, **kwargs):
        nonlocal attempts, receipts, blocked, interrupted
        if interrupted:
            raise _Exhausted()
        if attempts >= call_limit:
            blocked = True
            raise _Exhausted()
        attempts += 1
        try:
            result = transport(*args, **kwargs)
        except Exception:
            interrupted = True
            raise
        receipts += 1
        return result

    try:
        run_session(send)
    except _Exhausted:
        if not blocked:
            interrupted = True
    except Exception:  # noqa: BLE001 - any unknown session error voids grading
        interrupted = True

    result = {"attempts": attempts, "responses": receipts, "verdict": None}
    if interrupted or not receipts:
        return {**result, "stop": "interrupted"}
    stop = "local_call_limit" if blocked else "returned"
    try:
        passed = grade()
    except Exception:  # noqa: BLE001 - a checker crash must remain ungraded
        passed = None
    if type(passed) is not bool:
        return {**result, "stop": stop, "grader": "unavailable"}
    return {**result, "stop": stop, "grader": "complete", "verdict": passed}
