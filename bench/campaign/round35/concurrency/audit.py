"""Offline assay of asynchronous checks. No external service or benchmark task."""
from __future__ import annotations

import asyncio
import csv
from dataclasses import dataclass, field, replace
import sys


class Checkpoint:
    """Pause only at a named business boundary, without a timing race."""

    def __init__(self, point=None, cooperative=False):
        self.point = point
        self.cooperative = cooperative
        self.arrived = asyncio.Event()
        self.blocked = asyncio.Event()

    async def __call__(self, point):
        if self.cooperative:
            await asyncio.sleep(0)  # additional scheduling opportunity, never a timer
        if point == self.point:
            self.arrived.set()
            await self.blocked.wait()


@dataclass
class Booking:
    held: bool = False
    booked: bool = False
    notices: int = 0

    def snapshot(self):
        return self.held, self.booked, self.notices


async def reserve(store, checkpoint, variant):
    """The provisional desk is released on interruption before confirmation."""
    if store.booked:
        if variant == "repeat_notice":
            store.notices += 1
        return "confirmed"
    store.held = True
    try:
        await checkpoint("before")
        store.held, store.booked = False, True
        if variant != "no_notice":
            store.notices += 1
        await checkpoint("after")
    except asyncio.CancelledError:
        if variant != "leaked_hold":
            store.held = False
        if variant == "undo_confirmation":
            store.booked = False
        if variant != "swallow_cancel":
            raise
    return "confirmed"


@dataclass
class Shipping:
    # Private retry key, separate from the business effects observed at the carrier.
    processed: bool = False
    carrier: list[str] = field(default_factory=list)
    local_seen: bool = False  # cache lost on a simulated process restart

    def snapshot(self):
        return tuple(self.carrier)


async def dispatch(store, checkpoint, variant):
    """One dispatch per order, even after losing its acknowledgement."""
    if (store.processed or store.local_seen) and variant != "ignore_key":
        return "accepted"
    if variant == "key_before_send":
        store.processed = True
    await checkpoint("before")
    store.carrier.append("west" if variant == "wrong_route" else "east")
    if variant == "volatile_key":
        store.local_seen = True
    elif variant != "late_key":
        store.processed = True
    try:
        await checkpoint("after")
    except asyncio.CancelledError:
        if variant == "revoke_on_disconnect":
            store.carrier.append("revoke")
        raise
    if variant != "volatile_key":
        store.processed = True
    return "accepted"


@dataclass
class Catalogue:
    visible: tuple[str, ...] = ("old",)
    updates: int = 0

    def snapshot(self):
        return self.visible, self.updates


async def publish(store, checkpoint, variant):
    """Readers see the full old edition until the new edition appears atomically."""
    target = ("spring", "summer")
    if store.visible == target:
        return "published"
    previous = store.visible
    if variant == "visible_partial":
        store.visible = target[:1]
    try:
        await checkpoint("before")
        store.visible = target
        store.updates += 1
        await checkpoint("after")
    except asyncio.CancelledError:
        if store.visible != target or variant == "retract_after":
            store.visible = () if variant == "lost_previous" else previous
        if variant != "ignore_cancel":
            raise
    return "pending" if variant == "wrong_reply" else "published"


@dataclass(frozen=True)
class Case:
    name: str
    factory: type
    perform: object
    reply: str
    paused_before: tuple
    cancelled_before: tuple
    committed: tuple
    mutations: tuple[str, ...]


# Expected business observables, expressed independently of the mutant flags.
CASES = (
    Case("desk", Booking, reserve, "confirmed", (True, False, 0), (False, False, 0), (False, True, 1),
         ("repeat_notice", "no_notice", "leaked_hold", "undo_confirmation", "swallow_cancel")),
    Case("shipping", Shipping, dispatch, "accepted", (), (), ("east",),
         ("ignore_key", "key_before_send", "wrong_route", "late_key", "revoke_on_disconnect", "volatile_key")),
    Case("catalogue", Catalogue, publish, "published", (("old",), 0), (("old",), 0),
         (("spring", "summer"), 1),
         ("visible_partial", "lost_previous", "retract_after", "ignore_cancel", "wrong_reply")),
)
CONTROLS = ("normal", "cooperative")
STRATEGIES = ("reply", "nominal", "simple_retry", "cancel_signals", "observed_effects", "restart_effects")


@dataclass(frozen=True)
class Observation:
    point: str
    pending: tuple
    cancellation: str
    stopped: tuple
    reply: str
    resumed: tuple


async def interrupt(case, variant, point, *, restart=False):
    """Issue a real Task.cancel() while waiting, then invoke a new coroutine."""
    store = case.factory()
    gate = Checkpoint(point, variant == "cooperative")
    job = asyncio.create_task(case.perform(store, gate, variant))
    try:
        # A guard for a broken fixture. A missing checkpoint is never counted
        # as an application failure or a successful cancellation.
        await asyncio.wait_for(gate.arrived.wait(), timeout=2)
        pending = store.snapshot()
        if job.done() or not job.cancel():
            raise RuntimeError("Checkpoint did not suspend the operation")
        try:
            await job
        except asyncio.CancelledError:
            cancellation = "cancelled"
        else:
            cancellation = "returned"
    finally:
        if not job.done():
            job.cancel()
            await asyncio.gather(job, return_exceptions=True)
    stopped = store.snapshot()
    if restart:
        # Simulate fresh application state, retaining external events and durable
        # records. This does not claim to model filesystem or process crashes.
        store = replace(store, local_seen=False) if isinstance(store, Shipping) else replace(store)
    reply = await case.perform(store, Checkpoint(cooperative=variant == "cooperative"), variant)
    return Observation(point, pending, cancellation, stopped, reply, store.snapshot())


async def audit(case, variant):
    """Nested test policies. A True result means a defect was detected."""
    store = case.factory()
    gate = Checkpoint(cooperative=variant == "cooperative")
    first = await case.perform(store, gate, variant)
    first_state = store.snapshot()
    second = await case.perform(store, gate, variant)
    retry_state = store.snapshot()
    interruptions = [await interrupt(case, variant, point) for point in ("before", "after")]
    reply = first != case.reply
    nominal = reply or first_state != case.committed
    retry = nominal or second != case.reply or retry_state != case.committed
    signals = retry or any(row.cancellation != "cancelled" or row.reply != case.reply for row in interruptions)
    findings = []
    for row in interruptions:
        before = row.point == "before"
        expected = (case.paused_before if before else case.committed,
                    case.cancelled_before if before else case.committed, case.committed)
        for label, got, want in zip(("paused", "stopped", "resumed"),
                                    (row.pending, row.stopped, row.resumed), expected):
            if got != want:
                findings.append(row.point + "." + label)
    effects = signals or bool(findings)
    for point in ("before", "after"):
        cold = await interrupt(case, variant, point, restart=True)
        if cold.cancellation != "cancelled" or cold.reply != case.reply or cold.resumed != case.committed:
            findings.append(point + ".cold_resume")
    restart = signals or bool(findings)
    return [int(x) for x in (reply, nominal, retry, signals, effects, restart)], findings


async def measurements():
    rows = []
    for case in CASES:
        for variant in (*CONTROLS, *case.mutations):
            detected, findings = await audit(case, variant)
            rows.append([case.name, variant, int(variant not in CONTROLS), *detected, " ".join(findings)])
    return rows


if __name__ == "__main__":
    rows = asyncio.run(measurements())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "version", "mutated", *STRATEGIES, "mismatched_observations"])
    writer.writerows(rows)
    for i, name in enumerate(STRATEGIES, 3):
        fractions = []
        for label in (1, 0):
            values = [row[i] for row in rows if row[2] == label]
            fractions.append(f"{sum(values)}/{len(values)}")
        print(name, "detected", fractions[0], "false positives", fractions[1], file=sys.stderr)
