from hashlib import sha256

import pytest
from birds.standalone import _named_base

@pytest.mark.parametrize("task,base", [
    ("Use a new branch from main.", "main"),
    ("Work in a new branch from main and commit.", "main"),
    ("Work in a new branch based on release/v1.0.", "release/v1.0"),
    ("Work in a new branch off of the branch My.Experiment", "My.Experiment"),
    ("Crée une nouvelle branche depuis 'dev'.", "dev"),
    ("Crée une nouvelle branche à partir de la", ""),
    ("Crée une nouvelle branche à partir de la branche base-2.", "base-2"),
    ("Nouvelle branche depuis branche feature/foo", "feature/foo"),
    ("Use a new branch from refs/heads/release/v1", "release/v1"),
    ("Use a new branch from the current HEAD", ""),
    ("Use a new branch from ''", ""),
    ("new branch from HEAD", ""),
    ("new branch from A or new branch from B", ""),
    ("new branch from origin/testing", ""),
    ("new branch from ../dev", ""),
    ("new branch from .config", ""),
    ("new branch from refs/tags/publish", ""),
    ("new branch from dev.lock", ""),
    ("new branch from files//dev", ""),
    ("new branch from foo$bar", ""),
    ("new branch from --help", ""),
    ("new branch from develop..upstream", ""),
    ("new branch from a^", ""),
    ("Create an unrelated new branch.", ""),
])
def test_base_is_opaque_and_literal(task,base):
    assert _named_base(task) == (sha256(base.encode()).hexdigest() if base else "")
