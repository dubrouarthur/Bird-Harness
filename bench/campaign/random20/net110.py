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


def task_network(benchmark, spec):
    """Select HF worker egress from the pinned host manifest only.

    Applies to agent and verifier, never to the model proxy or a dependency
    builder. None is the HF Sandbox SDK's unrestricted setting.
    """
    if not isinstance(spec, dict) or not all(
        isinstance(spec.get(k), dict)
        for k in ("task", "agent", "verifier", "environment")
    ):
        raise InvalidEnvironment("Incomplete task manifest")
    name = spec["task"].get("name")
    if not isinstance(name, str):
        raise InvalidEnvironment("Missing task name")
    agent, verifier, env = spec["agent"], spec["verifier"], spec["environment"]
    if (
        benchmark == "terminal-bench-2.1"
        and name.startswith("terminal-bench/")
        and env.get("allow_internet") is True
        and all("network_mode" not in p for p in (agent, verifier))
    ):
        return None
    if (
        benchmark == "deep-swe"
        and name.startswith("datacurve/")
        and env.get("allow_internet", False) is False
        and verifier.get("environment_mode") == "separate"
        and all(p.get("network_mode") == "no-network" for p in (agent, verifier))
    ):
        return offline_policy()
    raise InvalidEnvironment("Unexpected benchmark or network policy")


def audit_manifests(deep, terminal):
    """Check all manifests and the selected tasks before launching any workers."""
    import csv
    import tomllib
    from pathlib import Path

    with Path(__file__).with_name("schedule.csv").open(newline="") as stream:
        draw = list(csv.DictReader(stream))
    counts = {}
    for suite, root in (("deep-swe", deep), ("terminal-bench-2.1", terminal)):
        selected = {
            row["task"]
            for row in draw
            if row["benchmark"] == suite and row["attempt"] == "1"
        }
        checked = set()
        for p in (Path(root) / "tasks").glob("*/task.toml"):
            with p.open("rb") as f:
                spec = tomllib.load(f)
            task_network(suite, spec)
            checked.add(p.parent.name)
        if not selected or selected - checked:
            raise InvalidEnvironment("Some selected tasks are absent")
        counts[suite] = (len(selected), len(checked))
    return counts


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Check pinned DeepSWE and Terminal-Bench checkouts without running any task."
    )
    parser.add_argument("deep")
    parser.add_argument("terminal")
    args = parser.parse_args()
    print(audit_manifests(args.deep, args.terminal))
