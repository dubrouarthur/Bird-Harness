"""Build a derived SDK checkout without touching live installs."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UPSTREAM = "https://github.com/OpenHands/software-agent-sdk.git"
REV = "504a88cab0fb48ee5226238ad7b8f1d865fa84a8"
BASE = "openhands-sdk/openhands/sdk/agent"
FILES = (
    f"{BASE}/agent.py",
    f"{BASE}/response_dispatch.py",
    f"{BASE}/action_ledger.py",
    "tests/sdk/agent/test_bird_turn.py",
)


def git(work: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(work), *args],
        text=True,
    ).strip()


def build(destination: Path) -> None:
    target = destination.absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Choose an unused path: {target}")
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if set(manifest) != set(FILES):
        raise ValueError("Unexpected source list")
    files = {path: (ROOT / "overlay" / path).read_bytes() for path in FILES}
    for path, data in files.items():
        if hashlib.sha256(data).hexdigest() != manifest[path]:
            raise ValueError(f"Invalid source digest: {path}")

    # Reuse the pinned Git object when the submodule is initialized. Never
    # copy another checkout's working files, local config or local hooks.
    source = ROOT / "upstream"
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        work = Path(tmp) / "tree"
        work.mkdir()
        git(work, "init", "-q")
        git(work, "remote", "add", "upstream", UPSTREAM)
        remote = str(source) if (source / ".git").exists() else "upstream"
        git(work, "fetch", "--quiet", "--depth=1", "--no-tags", remote, REV)
        if git(work, "rev-parse", "FETCH_HEAD") != REV:
            raise RuntimeError("Unexpected SDK revision")
        git(work, "checkout", "-q", "-b", "bird-sdk", REV)
        if (work / "LICENSE").read_bytes() != (ROOT / "LICENSE.OpenHands").read_bytes():
            raise ValueError("License drift")
        for path, data in files.items():
            dest = work / path
            if dest.is_symlink() or not dest.resolve().is_relative_to(work.resolve()):
                raise ValueError("Unexpected path")
            dest.write_bytes(data)
        git(work, "add", "--", *FILES)
        git(work, "diff", "--cached", "--check")
        if set(git(work, "diff", "--cached", "--name-only").splitlines()) != set(FILES):
            raise RuntimeError("Incomplete fork")
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        work.rename(target)
    print(f"Bird SDK ready at {target}. Upstream {REV}. Review git diff --cached.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    build(cli.parse_args().destination)
