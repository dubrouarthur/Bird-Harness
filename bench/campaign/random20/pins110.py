"""Resolve manifest shorthand on the clean host before starting any model.

Require the exact benchmark image, project URL and pre-reviewed full revision.
Never infer the omitted hash from a workspace, prompt or branch name.
"""

import re

PINS = {
    # GitHub commit lookup and offline image inspection agreed on 2026-12-20.
    (
        "https://github.com/eicrud/eicrud",
        "68dafce",
        "public.ecr.aws/d3j8x8q7/swe-bench-202605:kh79vgnwnp3wfz0b63ft8zbs81822re8-v1.1",
    ): "68dafce500a85227b996d8fcab466d7a0c88809e",
}


def pinned_defaults(config, state):
    meta = config.get("metadata") or {}
    sha = meta.get("base_commit_hash")
    if len(state) != 2 or not isinstance(sha, str):
        return {}
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        key = (
            meta.get("repository_url"),
            sha,
            (config.get("environment") or {}).get("docker_image"),
        )
        full = PINS.get(key)
        if (
            not full
            or not full.startswith(sha)
            or not re.fullmatch(r"[a-f0-9]{40}", full)
        ):
            return {}
        sha = full
    if state[0] != sha or not re.fullmatch(
        r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,100}", state[1]
    ):
        return {}
    if ".." in state[1] or state[1].endswith((".", ".lock")):
        return {}
    # Bird separately verifies a clean tree, exactly one offline branch,
    # its identity and ancestry. This hint by itself grants no permission.
    return {"snapshot_default_oid": sha, "snapshot_default_ref": state[1]}
