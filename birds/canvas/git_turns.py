"""One supervisor for external Git tasks, below the model and above dispatch.

The default next step belongs to the model. Only completed observations,
verified outstanding work and response interruptions justify advice. This
object owns no tools, messages, credentials, permissions or deadlines.
"""
from collections import Counter
from .short_repair import hint
from .turn_watch import TurnWatch

LOOP = ("This sequence produced the same observations. Use a different source of evidence "
        "or explain the blocker. Do not repeat the sequence.")
FIX = ("The same check is still failing. Compare the first unexpected value with the requested "
       "behavior. Check the assumption behind the fix before trying another change.")
SCOPE = ("Several commands failed without a saved change. Isolate one difference between the "
         "requested behavior and the result. Inspect the first cause instead of trying more variants.")
READY = ("Local tests cover only the cases exercised. Check one requirement they might miss, "
         "including a boundary or negative case. Review the intended diff. If complete, deliver "
         "the requested local commit now. Preserve unrelated work and verify HEAD and status.")
VERIFY = ("A local change still lacks a check on this revision. Test a concrete requested behavior "
          "that could distinguish the fix from the previous code, if permitted.")


class GitTurns:
    """Consume one model turn at a time. Never use a prediction as evidence."""

    def __init__(self):
        self.watch = TurnWatch()
        self.pending = ""
        self.counts = Counter(core159=1)
        self.head = None
        self.failures = 0
        self.since_edit = 0
        self.sent = set()
        self.backoff_used = False
        self.reviewed = False
        self.last_turn = None
        self.blocked = None

    def refusal_note(self, number, *, head, edited, pending, assertion):
        """Refusals are proposals, never observations. Do not retry on their behalf."""
        self.counts["turn_declined"] += 1
        previous, self.blocked = self.blocked, (number, head)
        if (not head or not previous or previous[1] != head
                or not 1 <= number - previous[0] <= 6 or "blocked" in self.sent):
            return ""
        if assertion:
            return self._once("blocked", FIX)
        if edited and callable(pending) and pending(head) is True:
            return self._once("blocked", (
                "The change is still outside a local commit. Stop requesting duplicate commands. "
                "Review the intended diff and the remaining acceptance criteria. If complete, "
                "commit only the requested paths now and verify HEAD. If blocked, state the gap."
            ))
        return self._once("blocked", (
            "Two repeated commands were declined. Neither produced evidence. Use the existing "
            "observations, inspect one unresolved question or state what is blocking progress."
        ))

    def barrier(self):
        self.watch.observe((), (), changed=True)
        self.pending = ""
        self.failures = self.since_edit = 0

    def observe(self, number, actions, results, *, head, changed, edited=False, failed=False):
        if self.last_turn is not None and number != self.last_turn + 1:
            self.barrier()
        self.last_turn = number
        if not head or not actions or len(actions) != len(results):
            self.barrier()
            return
        if head != self.head or changed or edited:
            self.sent.clear()
            self.blocked = None
            if self.head and self.head != head:
                changed = True
            self.head = head
            self.barrier()
        self.counts["turn_observed"] += 1
        self.since_edit = self.since_edit + 1 if not changed and not edited else 0
        self.failures = self.failures + 1 if not changed and failed else 0
        reason = self.watch.observe(actions, results, changed=changed or edited)
        if reason:
            self.counts["turn_" + reason] += 1
        self.pending = reason or ("stalled" if self.failures == 3 else "")

    def rejected(self):
        self.counts["turn_rejected"] += 1
        self.barrier()

    def advice(self, *, head, edited, failed, verified, need_test, fresh_run, pending):
        """One short suggestion per transition. The pending probe must be read-only."""
        reason, self.pending = self.pending, ""
        if head != self.head or not head:
            return ""
        if reason:
            if failed:
                return self._once("failure", FIX)
            if reason == "stalled":
                return self._once("stalled", SCOPE)
            return self._once("unchanged", LOOP)
        if not edited or failed:
            return ""
        # Do not poll Git throughout a run. Ask once after a proven green check,
        # and distinguish a clean tree, another commit or an unknown state.
        if (verified and fresh_run and "probe" not in self.sent
                and callable(pending)):
            self.sent.add("probe")
            if pending(head) is True:
                return self._once("delivery", READY)
        if need_test and not verified and self.since_edit >= 4:
            return self._once("verify", VERIFY)
        return ""

    def _once(self, label, text):
        if label in self.sent:
            return ""
        self.sent.add(label)
        self.counts["turn_" + label] += 1
        return text

    def interrupted(self, *, edited, assertion, verified, requested, second):
        """Only for empty length. Never use content or arguments from the cut turn."""
        self.counts["turn_cut"] += 1
        self.barrier()
        if second and (self.backoff_used or edited):
            return ""
        reason = ("failed" if assertion else
                  "review" if edited and verified else
                  "check" if edited else
                  "reproduce" if requested else "slice")
        text = hint(reason, prior_edit=edited, test_requested=requested, interrupted_twice=second)
        if text:
            self.backoff_used |= second
            self.counts["turn_repair"] += 1
        return text
