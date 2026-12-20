"""Observations are post-execution facts, never authorizations."""
import pytest

from birds.canvas import work_evidence as evidence

BODY = "exit 0\nclass Account:\n    def renew(self, date):\n        return self.credits\n"


def probe(command="cat src/account.py", body=BODY, mem=None, **extra):
    last = dict(head="r", complete=True, ok=True, exit=0, command=command)
    last.update(extra)
    return evidence.fresh_source({"head": "r", "last_run": last}, mem if mem is not None else {},
                                 "r", {"command": command}, body)


def test_deduplicate_by_content_and_keep_only_digest():
    mem = {}
    assert probe(mem=mem)
    assert not probe("head src/account.py", mem=mem)
    assert probe("rg -n credits src", BODY+"next file", mem=mem)
    assert len(mem["source_observations"]) == 2
    assert "credits" not in repr(mem)


@pytest.mark.parametrize("command", ["echo test", "cat f; echo ok", "git add -- file", "git commit -m x",
                                    "git diff", "rg x | tail", "sed -i expr f", "pytest", "cat $(echo f)",
                                    "ls -lah", "cat 'a", "cat"])
def test_no_probe_for_other_commands(command):
    assert not probe(command)


@pytest.mark.parametrize("args", [{"head": "old"}, {"complete": False}, {"ok": False}, {"background": True},
                                 {"changed_during_run": True}, {"unverified": True}, {"timed_out": True},
                                 {"exit": 1}, {"exit": False}])
def test_require_matching_complete_receipt(args):
    assert not probe(**args)


def test_short_output_not_counted():
    assert not probe(body="exit 0\n")
    assert not probe(body="exit 0\n"+"x"*500)
