"""Non-billable readiness checks for a trusted local Bird checkout, Python >= 3.11.

Run from the standalone main checkout with the path to the candidate worktree.
A pass establishes mechanical properties only. This command has no provider,
no publication path, no hidden tests and no paid follow-up.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check(tree, fixture):
    # A script launched from main via python -m ordinarily imports main's
    # package first. Force the candidate and check the actual module paths.
    tree, fixture = tree.resolve(strict=True), fixture.resolve(strict=True)
    env = {
        k: os.environ[k]
        for k in ("PATH", "TMPDIR", "LANG", "SYSTEMROOT")
        if k in os.environ
    }
    env.update(
        PYTHONDONTWRITEBYTECODE="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        PYTHONPATH=os.pathsep.join(map(str, (HERE.parent, tree))),
    )
    with tempfile.TemporaryDirectory() as work:
        env["HOME"] = work

        def run(*cmd):
            return subprocess.run(
                [sys.executable, "-BP", *cmd],
                check=True,
                cwd=work,
                env=env,
                text=True,
                capture_output=True,
                timeout=180,
            ).stdout

        root = run(
            "-c",
            "from birds import standalone as s; from birds.canvas import work_evidence as e; "
            "from pathlib import Path; print(Path(s.__file__).resolve().parents[1]); "
            "print(Path(e.__file__).resolve().parents[2])",
        )
        if root.splitlines() != [str(tree), str(tree)]:
            raise RuntimeError("wrong checkout")
        run("-m", "random20.triage141", "--check")
        run("-m", "random20.receipt141", str(fixture), "--check")
        run("-m", "random20.profile140", "--gate")
    print(
        "Local checks passed for evidence routing, interrupted saves and native read history."
    )
    print("No task score. Generalization and model performance remain unverified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tree", type=Path)
    p.add_argument("--fixture", type=Path)
    args = p.parse_args()
    try:
        check(args.tree, args.fixture or args.tree / "tests/test_save_receipt141.py")
    except subprocess.CalledProcessError as e:
        raise SystemExit(
            f"Offline check failed in {e.cmd[3] if len(e.cmd) > 3 else 'import'}. "
            "Run the individual replay to inspect it."
        ) from None
