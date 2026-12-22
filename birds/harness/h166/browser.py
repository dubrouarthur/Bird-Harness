"""H166 policy for deciding when another browser observation is useful.

The host supplies evidence from its isolated runner. Only negative evidence
may follow an unchanged set of rendered inputs across a revision boundary.
"""

import hashlib
import json
from dataclasses import dataclass

BROWSER_UNAVAILABLE = "Repeated browser attempts on this revision lacked measurements. Changing scenarios will not help. Report what remains unverified. Do not edit the project just to retry."
BROWSER_REPLAY_FAILED = "An original check still failed on replay. A passing alternative cannot prove a fix. Correct the code if the requirement warrants it, or report the remaining failure. Do not change the page to satisfy a mistaken check."


def browser_suite_id(checks: list[dict]) -> str:
    rows = sorted(
        json.dumps({k: v for k, v in check.items() if k != "name"}, sort_keys=True) for check in checks
    )
    return hashlib.sha256(json.dumps(rows).encode("utf-8", "replace")).hexdigest()[:16]


def browser_retry_stop(page: dict, head, args: dict) -> str:
    if not head:
        return ""
    if page.get("head") != head:
        # A non-rendering change may carry a limit, never a successful receipt.
        if (page.get("unresolved") or {}).get("unchanged_head") == head and not page.get("ok"):
            return browser_stall(page, args)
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
        return browser_stall(page, args)
    return ""



def bind_inputs(page: dict, head, web_input: str) -> dict:
    """Carry a refusal across a metadata-only change, never a verdict."""
    prior = page.get("unresolved") or {}
    if not head or not web_input or page.get("ok") or prior.get("web_input") != web_input:
        return {}
    if page.get("head") != head:
        prior["unchanged_head"] = head
    return prior


def record_browser(page, previous, web_input, checks, saved, *, old_pending, pending,
                   measured, gaps, unplayable, safe_deferral=False):
    """Count runs, not failures. Missing evidence is neither a pass nor a defect.

    A real repair can unlock a confirmation. Renaming, omitting, or swapping
    failed checks never counts as a repair. Keep only bounded fingerprints.
    """
    if not page.get("head") or page.get("ok") or not web_input:
        return
    prior = previous if previous.get("web_input") == web_input else {}
    partial = bool(gaps or unplayable)
    resolved = pending < old_pending
    first_defect = pending and not old_pending and not prior.get("partial")
    reset = resolved or first_defect
    suites = [] if reset else list(prior.get("suites", ()))[:3]
    # Preserve a single retry when every missing action is explicitly known
    # never to have started and all completed checks passed. An ambiguous
    # timeout can never use this exception. A second deferral costs a turn.
    deferred = not reset and bool(prior.get("deferred"))
    if safe_deferral and measured and not deferred:
        deferred = True
    elif (partial and measured) or (not partial and page.get("problems")):
        suites.append(browser_suite_id(checks))
    if suites or deferred:
        page["unresolved"] = {
            "web_input": web_input,
            "suites": suites[-3:],
            "saved": browser_suite_id(saved),
            "deferred": deferred,
            "partial": partial or bool(not reset and prior.get("partial")),
        }


def browser_stall(page: dict, args: dict) -> str:
    """Allow one confirmation and one distinct diagnostic without progress."""
    from birds.canvas import acceptance

    history = page.get("unresolved") or {}
    suites = history.get("suites") or []
    if len(suites) >= 3:
        return ("No further browser retries on these unchanged files. Inspect the source. "
                "Repair a confirmed defect if authorized or report outstanding checks. "
                "Never edit unrelated files to retry or assume a missing verdict.")
    if len(suites) == 2 and suites[0] == suites[1]:
        proposed = acceptance.clean(args.get("checks"))
        signature = browser_suite_id(proposed) if proposed else history.get("saved")
        if signature == suites[0]:
            return ("This check already ran twice on the same files without resolution. "
                    "Inspect the source, correct a mistaken assertion, repair a confirmed "
                    "defect if authorized or report the gap. A missing verdict stays unknown.")
    return ""


def check_key(check):
    """What exactly would count as verifying the original requirement?"""
    fields = {name: check.get(name) for name in ("steps", "expect", "page")}
    if check.get("at"):
        fields["at"] = check["at"]
    return json.dumps(fields, ensure_ascii=False, sort_keys=True)


def action_id(check, entry):
    # The effect of a click is independent of the name and expected result.
    key = check_key(dict(page=check.get("page") or entry, steps=check["steps"]))
    return hashlib.sha256(key.encode()).hexdigest()


@dataclass(frozen=True)
class Assessment:
    ok: bool
    fully_verified: bool
    gaps: bool
    pending_actions: bool
    outage: bool
    passed: int
    pending: int
    rewritten: int
    failures: list
    needs_scenarios: bool
    needs_originals: bool


def before_browser(receipt, head, args, web_input):
    """Decide before a browser is allocated, including after a signed resume."""
    attempts = receipt.get("unresolved") or {}
    same = bool(web_input and attempts.get("web_input") == web_input)
    stop = browser_retry_stop(receipt, head, args)
    if not stop and same and head != receipt.get("head"):
        stop = browser_stall(receipt, args)
    streak = receipt.get("technical_failures") if head and head == receipt.get("head") else 0
    evidence = {"technical_failures": 1 + (streak if streak in (1, 2) else 0)}
    if same:
        evidence["unresolved"] = attempts
    return stop, evidence


class BrowserTurn:
    """One local decision and its observations. Persist only state, never this object."""

    def __init__(self, state, *, head, web_input, entry, saved, requested, inspecting):
        self.state = state
        self.head = head
        self.web_input = web_input
        self.receipt = state.get("last_page") or {}
        self.inspecting = inspecting
        self.saved = saved
        indices = set(state.get("checks_pending") or ())
        self.originals = {check_key(check) for i, check in enumerate(saved) if i in indices}
        self.pending = self.originals.copy()
        carry = state.get("uncertain_actions") or {}
        if carry.get("head") != head and carry.get("web_input") != web_input:
            carry = {}
        self.blocked = set(carry.get("keys") or ())
        self.passed = set(carry.get("passed") or ()) if self.blocked else set()
        self.replay = bool(self.originals and not inspecting and not self.blocked
                           and head and self.receipt.get("head") == head and self.receipt.get("replay_pending"))
        # A diagnostic cannot discharge an omitted check. Give the original
        # priority on replay unless the request already covers all failures.
        self.requested = requested
        if self.replay and self.originals.difference(map(check_key, requested)):
            self.requested = []
        self.checks = self.requested or ([] if inspecting and self.originals else saved)
        self.actions = [action_id(c, entry) for c in self.checks]
        self.skip = {i for i, key in enumerate(self.actions) if key in self.blocked}
        self.playable = [c for i, c in enumerate(self.checks) if i not in self.skip]
        self.missing = self.originals.difference(map(check_key, self.checks))
        self.rewritten = set(state.get("checks_rewritten") or ())
        self.rewritten.update((set(state.get("checks_failed") or ()) | self.originals)
                              .difference(map(check_key, self.checks)))
        self.replayed = self.failed_again = False
        self.needed = set()

    @property
    def redundant(self):
        if not self.blocked:
            return False
        return not self.requested or all(browser_suite_id([c]) in self.passed for c in self.playable)

    def align(self, result, missing):
        """Keep the original denominator and never resubmit a possibly executed action."""
        from dataclasses import replace

        if not result.outcomes and (result.ran or result.reason in {"timeout", "no_results"}):
            self.blocked.update(self.actions)
        elif result.ran:
            if self.skip or len(result.outcomes) < len(self.checks):
                stream = iter(result.outcomes)
                rows = []
                for i, check in enumerate(self.checks):
                    row = None if i in self.skip else next(stream, None)
                    rows.append(row if row is not None else missing(check))
                result = replace(result, outcomes=tuple(rows))
            for key, row in zip(self.actions, result.outcomes, strict=False):
                if row.timed and not row.not_started:
                    self.blocked.add(key)
        return result

    def observe(self, result, *, render_ok, omitted, capacity):
        state = self.state
        rows = list(zip(self.checks, result.outcomes, strict=False)) if result.ran else []
        if self.blocked:
            if not render_ok or not result.ran:
                self.passed.clear()
            else:
                bad = set()
                for check, row in rows:
                    fp = browser_suite_id([check])
                    if row.ran and row.passed and not (row.timed or row.vacuous or row.unplayable):
                        self.passed.add(fp)
                    else:
                        bad.add(fp)
                self.passed.difference_update(bad)
            state["uncertain_actions"] = dict(head=self.head, web_input=self.web_input,
                                              keys=sorted(self.blocked), passed=sorted(self.passed)[-32:])
        else:
            state.pop("uncertain_actions", None)
        if self.requested and not omitted and (result.ran or not self.originals):
            state["page_checks"] = self.requested
        if result.ran:
            failed, passed, unstarted = set(), set(), set()
            for check, row in rows:
                key = check_key(check)
                if row.not_started:
                    unstarted.add(key)
                if row.timed or row.unplayable or not row.ran:
                    continue
                if self.replay and key in self.originals:
                    self.replayed = True
                if not row.vacuous:
                    (passed if row.passed else failed).add(key)
            passed -= failed
            self.failed_again = bool(failed & self.originals)
            self.pending = (self.originals | failed) - passed
            self.rewritten -= passed
            self.needed = self.pending | unstarted
            state["checks_failed"] = sorted((set(state.get("checks_failed", ())) | failed) - passed)
            if omitted and self.needed.difference(map(check_key, self.saved)):
                pool = {check_key(c): c for c in self.saved + self.checks}
                priority = sorted(pool, key=lambda key: (key not in self.pending, key not in self.needed))
                state["page_checks"] = [pool[key] for key in priority[:capacity]]
        state["checks_pending"] = [i for i, c in enumerate(state.get("page_checks") or [])
                                   if check_key(c) in self.pending]
        state["checks_rewritten"] = sorted(self.rewritten)

    def assess(self, result, *, render_ok, complete, rendered, render_failed, omitted,
               supported, invalid_source):
        """Decide success from observations, never from localized UI badges."""
        outage = not (complete or rendered or render_failed)
        needs_checks = supported and not (self.checks or self.inspecting or outage)
        needs_originals = bool(omitted and not self.inspecting and not self.blocked)
        finished = [o for o in result.played if o.ran] if result.ran else []
        count = len(self.checks)
        passed = sum(o.passed and not o.vacuous for o in finished)
        rewritten = min(len(self.rewritten), len(result.played)) if result.ran else 0
        remaining = max(0, count - len(finished))
        unsupported = len(result.phone_only) if result.ran else 0
        pending_actions = remaining > unsupported
        failures = result.failures() if result.ran else []
        gaps = bool(not complete or pending_actions or self.blocked or result.reason == "timeout")
        ok = bool(render_ok and not (failures or gaps or needs_checks or needs_originals or invalid_source)
                  and (not self.pending or self.inspecting))
        full = ok and not (omitted or rewritten or self.blocked) and passed == count
        return Assessment(ok, full, gaps, pending_actions, outage, passed, remaining, rewritten,
                          failures, needs_checks, needs_originals)

    def finish(self, page, result, *, render_ok, omitted, gaps, outage, failures, verified):
        """Choose the next admissible check independently of the presentation layer."""
        saved = self.state.get("page_checks") or []
        unsupported = bool(result.ran and result.phone_only)
        safe_deferral = (gaps and render_ok and not self.blocked and result.ran and not unsupported
                         and len(self.checks) == len(result.outcomes)
                         and any(o.not_started for o in result.outcomes)
                         and all((o.not_started and o.timed and not o.ran)
                                 or (o.ran and o.passed and not o.vacuous and not o.timed)
                                 for o in result.outcomes))
        record_browser(page, self.receipt.get("unresolved") or {}, self.web_input, self.checks, saved,
                       old_pending=self.originals, pending=self.pending, gaps=gaps, unplayable=unsupported,
                       measured=result.ran and any(row.ran for row in result.played), safe_deferral=safe_deferral)
        complete = result.ran and len(self.checks) == len(result.outcomes)
        if (self.head and omitted and not self.inspecting and not self.blocked and render_ok
                and not unsupported and complete and self.needed.issubset(map(check_key, saved))
                and all(o.not_started or (o.ran and not o.timed) for o in result.outcomes)):
            page["replay_pending"] = browser_suite_id(self.checks)
        if self.replay:
            if page.get("ok") and verified:
                page["recovered_suite"] = self.receipt["replay_pending"]
            if self.pending & self.originals and not self.blocked:
                if self.failed_again:
                    page["replay_exhausted"] = True
                else:
                    page["replay_pending"] = self.receipt["replay_pending"]
        if gaps and not page.get("problems"):
            page["incomplete"] = True
            never_started = (complete and self.checks and result.reason != "time"
                             and all(o.timed and o.not_started and not o.ran for o in result.outcomes))
            lost = not result.outcomes and result.reason in {"timeout", "no_results"}
            if outage or (render_ok and (never_started or lost)):
                page["technical_failures"] = failures


def page_gate(page, head, *, unproven, prior_error, repair):
    """Return one action for the host, or allow the other completion checks."""
    if not page or page.get("head") != head:
        return None if browser_retry_stop(page, head, {}) else ("check", "")
    if head and page.get("prior_js"):
        return ("note", prior_error.format(error=page["prior_js"]))
    if (page.get("checked") and not page.get("ok") and not unproven and not page.get("incomplete")
            and not browser_retry_stop(page, head, {})):
        return ("note", repair.format(problems="; ".join(page.get("problems") or [])[:600] or "?"))
    return None
