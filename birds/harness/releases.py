"""Deployment-scoped harness selection. Import no SDK or plugins on startup."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Release:
    key: str
    version: int
    engine: str
    extended: bool
    proof_review: bool = False
    sdk_step: bool = False

    def cycle(self):
        from .h166.cycle import Cycle
        return Cycle(self)

    def turn(self, counts):
        from .h166.host import ProjectTurn
        return ProjectTurn(counts, extended=self.extended)

    def batch(self, *args, **kwargs):
        from .h166.dispatch import ToolBatch
        return ToolBatch(*args, **kwargs, release=self)

    @property
    def state_key(self):
        return f"h{self.version}"


# Only reviewed, statically linked implementations. No name supplied by a
# client, a workspace, an agent or a checkpoint is ever imported or evaluated.
_BUILDS = (
    Release("166.0", 166, "openhands-sdk", False),
    Release("166.1", 166, "openhands-sdk", True),
    Release("166.2", 166, "openhands-sdk", True, proof_review=True),
    Release("166", 166, "openhands-sdk", True, proof_review=True, sdk_step=True),
)


def select(key):
    for release in _BUILDS:
        if release.key == key:
            return release
    raise ValueError("Unsupported Bird harness release")


ACTIVE = select(os.environ.get("BIRD_HARNESS_RELEASE", "166"))
