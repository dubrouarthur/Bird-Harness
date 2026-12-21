"""Offline-only local H162 reduction tests with synthetic counter records."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

from ovh159 import local162 as local


def receipt(suite="git", arm="162", passed=True, scale=1):
    wire = "mini-on" if arm == "mini" else "bird-on"
    header = {
        "model": local.previous.MODEL,
        "arm": wire,
        "slot": "private",
        "fixture": "a" * 64,
    }
    if arm == "162":
        header["revision"] = local.REVISION
    if suite == "python":
        header.update(panel="wide161", profile=local.previous.WIDE[wire])
    end = {
        "active": int(arm != "mini"),
        "stop": "answer",
        "pass_oracle": passed,
        "calls": 2,
        "inputs": 20000 * scale,
        "outputs": 2000 * scale,
        "usd_max": 0.0087 * scale,
        "counters": {"runs": 1, "nonzero": 0},
    }
    if suite == "git":
        end.update(
            committed_ok=passed,
            delivered=True,
            branch=True,
            clean=True,
            nonempty=True,
            workspace_ok=passed,
        )
    if arm == "162":
        holder = end if suite == "git" else end["counters"]
        holder["controls"] = {
            "calls": 2,
            "runs": 1,
            "nonzero": 0,
            "stop": "answer",
            "reduced_groups": 0,
            "dropped_groups": 0,
            "removed_extensions": 1,
            "cuts": 1,
        }
    calls = [
        {
            "call": i,
            "inputs": i * 10000 * scale,
            "outputs": i * 1000 * scale,
            "in_tokens": 10000 * scale,
            "out_tokens": 1000 * scale,
            "finish": "length" if i == 1 else "tool_calls",
            "reasoning_sent": 0,
            "reasoning_messages": 0,
            "other": "DO_NOT_EXPORT",
        }
        for i in (1, 2)
    ]
    return [header, {"tools": 1}, *calls, end]


def trial(suite, arm, **kw):
    return local.project(receipt(suite, arm, **kw), suite, arm, "private")[1]


def triple(suite):
    return {arm: trial(suite, arm, passed=arm != "mini") for arm in local.ARMS}


def sample():
    return {
        **local.BINDING,
        "panels": {
            "git": local.summarize([triple("git")]),
            "python": local.summarize([triple("python")]),
        },
    }


class LocalTest(unittest.TestCase):
    def test_controls_read_from_both_runners(self):
        for suite in local.PANELS:
            row = trial(suite, "162")
            self.assertEqual(row["controls"]["cuts"], 1)
            self.assertEqual(row["controls"]["reduced_groups"], 0)
            self.assertEqual(row["nano_est"], 8700000)
            self.assertEqual(local.amount(row["nano_est"], 1), "0,009 $")
        git = receipt()
        git[-1]["controls"].update(review=1, stop="unverified")
        git[-1]["stop"] = "other"
        self.assertEqual(
            local.project(git, "git", "162", "private")[1]["controls"]["review"], 1
        )

    def test_h162_rejects_profile_and_control_mismatch(self):
        for key, value in (
            ("calls", 3),
            ("repeated", True),
            ("unknown", 1),
            ("review", 2),
            ("runs", 3),
            ("oversized", 1),
            ("cuts", 0),
            ("nonzero", 1),
        ):
            with self.subTest(key=key):
                rows = receipt()
                rows[-1]["controls"][key] = value
                with self.assertRaises(ValueError):
                    local.project(rows, "git", "162", "private")
        for idx, key, value in (
            (0, "revision", "b" * 40),
            (0, "model", "bad"),
            (2, "inputs", 999),
            (-1, "usd_max", 0),
            (-1, "active", 0),
        ):
            rows = receipt()
            rows[idx][key] = value
            with self.assertRaises(ValueError):
                local.project(rows, "git", "162", "private")
        wide = receipt("python")
        wide[-1]["counters"]["controls"]["review"] = 1
        with self.assertRaises(ValueError):
            local.project(wide, "python", "162", "private")

    def test_only_complete_triples_affect_means_and_controls(self):
        shared = triple("git")
        other = triple("git")
        other["162"] = trial("git", "162", scale=3, passed=False)
        extra = triple("git")
        extra["162"] = trial("git", "162", scale=800)
        extra["mini"] = "infra"
        waiting = triple("git")
        waiting["162"] = None
        g = local.summarize([shared, other, extra, waiting])
        self.assertEqual(g["matched"], 2)
        self.assertEqual(g["coverage"]["mini"], {"graded": 3, "infra": 1})
        self.assertEqual(g["results"]["162"]["passed"], 1)
        self.assertEqual(g["results"]["162"]["calls"], 4)
        self.assertEqual(
            g["controls"]["removed_extensions"], {"events": 2, "trials": 2}
        )
        data = sample()
        data["panels"]["git"] = g
        self.assertIn("1/2 | 50,0 % | 4 | 0,017 $", local.report(data))

    def test_ungraded_pending_and_infra(self):
        rows = receipt()
        for bad in ([], rows[:1], rows[:-1]):
            self.assertIsNone(local.project(bad, "git", "162", "private")[1])
        self.assertEqual(
            local.project(
                rows[:-1] + [{"infrastructure": "RuntimeError"}],
                "git",
                "162",
                "private",
            )[1],
            "infra",
        )
        data = sample()
        data["panels"]["git"] = local.summarize([])
        self.assertIn("Git | 0/18 | Bird H162 | — | — | — | —", local.report(data))

    def test_pins_and_aggregate_only(self):
        pins = {
            s: local.previous.digest(json.dumps([("private", "a" * 64)]).encode())
            for s in local.PANELS
        }

        def fake(path):
            arm = (
                "162"
                if path.parent.name == "terminal162"
                else "mini"
                if path.name.startswith("mini")
                else "161"
            )
            return receipt("git", arm)

        # One synthetic panel supplies a fixture, the second is deliberately empty.
        pins["python"] = local.previous.digest(b"[]")
        with (
            patch.object(local, "plan", return_value=[("git", "private")]),
            patch.object(local.previous, "read_log", side_effect=fake),
            patch.object(local, "FIXTURES", pins),
        ):
            data = local.collect(Path("."))
            self.assertEqual(data["panels"]["git"]["matched"], 1)
            for item in ("private", "DO_NOT_EXPORT", "a" * 64):
                self.assertNotIn(item, json.dumps(data) + local.report(data))
            pins["git"] = "b" * 64
            with self.assertRaises(ValueError):
                local.collect(Path("."))
        with (
            patch.object(Path, "read_bytes", return_value=b"[]"),
            self.assertRaises(ValueError),
        ):
            local.plan(Path("."))

    def test_no_hidden_fields_and_invalid_aggregate(self):
        for field, value in (
            ("nano_est", 1),
            ("answer", "text"),
            ("calls", False),
            ("passed", 2),
        ):
            data = sample()
            data["panels"]["git"]["results"]["161"][field] = value
            with self.assertRaises(ValueError):
                local.validate(data)

    def test_cli_no_disk(self):
        data = sample()
        source = MagicMock()
        with (
            patch.object(local, "SOURCE", source),
            patch.object(local, "collect", return_value=data),
        ):
            local.main(["--collect", "unused"])
            projection = source.write_text.call_args.args[0]
            text = source.with_suffix.return_value.write_text.call_args.args[0]
            source.read_bytes.return_value = projection.encode()
            stream = io.StringIO()
            with redirect_stdout(stream):
                local.main([])
            self.assertEqual(text, stream.getvalue())
            self.assertIn("BIRD_TASK_COMPLETE", text)
            self.assertIn(local.REVISION, text)
            source.write_text.assert_called_once()


if __name__ == "__main__":
    unittest.main()
