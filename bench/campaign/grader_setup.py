"""Offline verifier setup for the paired panel at d49e28f1. Grader sandbox only.

Keep the agent process and its snapshot separate from the verifier. Never
execute downloaded shell or Python on the host. Pinned test.sh scripts are
identified by their git blob ID. Unknown setup must be reviewed before grading.
"""
from hashlib import sha1
from pathlib import Path
import shutil

# Exact reviewed test.sh revisions, not task names. Network installation is
# replaced by a prepared environment. Only these file copies are needed.
SETUPS = {
    "cb4a41a45e4b23f4d1f1392fd68f6e47c5dbbf57": (),
    "7c4400304d3ffea7ac17f657ed6ca2a6a1aa8cc6": (),
    "19cfbd4695c5016e53bac3f989fc3daca259f315": (("test.py", "test.py"),),
}


def blob(data):
    return sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False).hexdigest()


def prepare(tests: Path, app: Path):
    """Run after verifying all file pins and extracting only regular files in an isolated container."""
    script = (tests / "test.sh").read_bytes()
    copies = SETUPS.get(blob(script))
    if copies is None:
        raise ValueError("unreviewed offline setup")
    target = tests / "test_outputs.py"
    if not target.is_file() or target.is_symlink():
        raise ValueError("missing verifier")
    if tests.resolve() == app.resolve() or app.is_symlink() or tests.is_symlink():
        raise ValueError("separate verifier and disposable app directory required")
    for src, dst in copies:
        fixture, out = tests / src, app / dst
        if fixture.is_symlink() or out.is_symlink() or not fixture.is_file():
            raise ValueError("missing or unsafe verifier fixture")
        shutil.copyfile(fixture, out)
        if fixture.read_bytes() != out.read_bytes():
            raise ValueError("verifier setup failed")
    return target
