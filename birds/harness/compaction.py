from __future__ import annotations

from contextlib import contextmanager


@contextmanager
def progress(on_status):
    active = False

    def mark(running=True):
        nonlocal active
        if on_status and active != running:
            active = running
            on_status("compacting" if active else "compacted", {})

    try:
        yield mark
    finally:
        mark(False)
