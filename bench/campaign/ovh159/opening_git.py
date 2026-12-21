"""Reproduce the *shape* of the first external Git request, before any model call.

Run separately with H159 or H160 on PYTHONPATH. A synthetic task on a
disposable repository uses the same pinned fallback as the FastAPI run.
Never import a task or an example solution. Never send or store a prompt.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


class Captured(Exception):
    """Stop the client at the first request before it reaches any provider."""


def probe():
    from birds.standalone import session

    counts = {}

    def capture(data, timeout):
        messages = data["messages"]
        if [m["role"] for m in messages] != ["system", "user"]:
            raise ValueError("unexpected roles")
        guide = messages[0]["content"]
        if "The requested branch name is absent from this offline copy" not in guide:
            raise ValueError("wrong branch settings")
        tools = [t["function"]["name"] for t in data["tools"]]
        counts.update(
            system_chars=len(guide),
            user_chars=len(messages[1]["content"]),
            tools=tools,
            schema_chars=len(json.dumps(data["tools"])),
            short="Keep the investigation short." in guide,
        )
        raise Captured

    with tempfile.TemporaryDirectory() as d:
        prefix = [
            "env",
            "-i",
            f"PATH={Path(sys.executable).parent}:/usr/bin:/bin",
            f"HOME={d}",
            "GIT_CONFIG_NOSYSTEM=1",
            "PYTHONDONTWRITEBYTECODE=1",
        ]
        root = Path(d) / "repo"
        root.mkdir()
        original = Path.cwd()

        def git(*args):
            return subprocess.check_output(
                [*prefix, "git", *args], cwd=root, timeout=10, text=True
            ).strip()

        git("init", "-q", "-b", "local-fixture")
        git(
            "-c",
            "user.name=Sample",
            "-c",
            "user.email=sample@example.invalid",
            "commit",
            "-qm",
            "init",
            "--allow-empty",
        )
        task = "Update the project on a new branch from main and commit your changes."
        try:
            os.chdir(root)
            session(
                task.ljust(3071, "x"),
                model="scripted",
                effort="high",
                prefix=prefix,
                transport=capture,
                external_limits=True,
                direct_git=True,
                record_decisions=True,
                context_window=1048576,
                max_output_tokens=393216,
                snapshot_default_oid=git("rev-parse", "HEAD"),
                snapshot_default_ref="local-fixture",
            )
        except Captured:
            return counts
        finally:
            os.chdir(original)
    raise RuntimeError("no request captured")


if __name__ == "__main__":
    print(json.dumps(probe(), sort_keys=True))
