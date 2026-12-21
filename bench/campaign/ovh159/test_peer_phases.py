"""Offline checks for the public trajectory aggregate. Inputs below are synthetic."""

import unittest
from pathlib import Path

if __package__:
    from . import peer_phases as phases
else:
    import peer_phases as phases


def turn(*calls):
    return {"tool_calls": list(calls)}


def shell(command):
    return {"function_name": "terminal", "arguments": {"command": command}}


EDIT = {"function_name": "text_editor", "arguments": {"command": "str_replace"}}


class PeerPhasesTest(unittest.TestCase):
    def test_scoped_commit(self):
        counts = phases.measure([
            turn(shell("echo git commit")),
            turn(shell("cd . && git -c user.name='A B' -c user.email=x@y commit -m a")),
            turn(shell("env A=B git --no-pager -C . commit -m b")),
        ])
        self.assertEqual(counts["first_commit"], 2)
        self.assertEqual(counts["shell_commits"], 2)
        self.assertEqual(counts["commit_with_cd"], 1)
        self.assertEqual(counts["commit_with_config"], 1)
        self.assertEqual(counts["commit_first_word"], 1)

    def test_count_turns_without_ordering_grouped_actions(self):
        counts = phases.measure([
            turn(), turn(shell("pwd")), turn(EDIT, shell("go test")),
            turn(shell("pytest")), turn(EDIT, shell("git commit")),
            turn(shell("pytest")), turn(shell("git commit")),
        ])
        self.assertEqual((counts["turns"], counts["actions"], counts["groups"]), (6, 8, 2))
        self.assertEqual((counts["before"], counts["between"], counts["after"]), (1, 3, 2))
        self.assertEqual((counts["suite_turns"], counts["first_suite"]), (2, 3))
        self.assertEqual((counts["checks_between"], counts["checks_after"]), (1, 1))
        self.assertEqual((counts["same_turn_commit_edit"], counts["commits_after"]), (1, 1))
        self.assertEqual((counts["repairs"], counts["check_then_commit"]), (1, 1))

    def test_early_cutoff(self):
        counts = phases.measure([turn(shell("pwd"))] * 19 + [turn(EDIT), turn(shell("go test"))])
        self.assertEqual((counts["early_edits"], counts["early_suites"]), (1, 0))

    def test_pinned_report(self):
        rows = phases.load()
        self.assertEqual(len(rows), 216)
        expected = Path(phases.__file__).with_suffix(".md").read_text(encoding="utf-8")
        self.assertEqual(phases.report(rows) + "\n", expected)
        with self.assertRaises(ValueError):
            phases.validate(rows[:-1])


if __name__ == "__main__":
    unittest.main()
