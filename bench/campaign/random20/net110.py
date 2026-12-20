"""Network settings for the HF Sandbox evaluation host, never a project tool.

Apply the same loopback-only policy in fresh offline workspaces for both the
agent and the separate verifier. No fallback to a network-enabled sandbox.
Preflight results are scoped to this image, harness host and benchmark revision.
"""

from typing import NamedTuple


class InvalidEnvironment(RuntimeError):
    pass


def offline_policy():
    # HF 'none' blocks loopback TCP as well. Model input never sets an address.
    return {"allow": ["127.0.0.1"]}


class Grade(NamedTuple):
    reward: int
    f2p_passed: int
    f2p_total: int
    p2p_passed: int
    p2p_total: int


def validate_controls(empty, reference):
    def grade(data):
        if not isinstance(data, dict) or any(
            type(data.get(k)) is not int for k in Grade._fields
        ):
            raise InvalidEnvironment("Missing verifier measurements")
        if data.get("apply_failed"):
            raise InvalidEnvironment("Reference or base patch did not apply")
        return Grade(**{k: data[k] for k in Grade._fields})

    base, solution = grade(empty), grade(reference)
    fresh, existing = base.f2p_total, base.p2p_total
    if fresh < 1 or existing < 1 or base != Grade(0, 0, fresh, existing, existing):
        raise InvalidEnvironment("Invalid clean checkout")
    if solution != Grade(1, fresh, fresh, existing, existing):
        raise InvalidEnvironment("Reference was not accepted")
    return fresh, existing
