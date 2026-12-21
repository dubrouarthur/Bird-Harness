"""Synthetic, offline tests. No credentials, real task files or provider calls."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import ovh161 as audit
else:
    import ovh161 as audit


def records(panel="git", arm="bird-on", name="private-a", passed=True, scale=1):
    header = {
        "arm": arm,
        "slot": name,
        "fixture": audit.digest(name.encode()),
        "model": audit.MODEL,
    }
    if panel == "python":
        header.update(panel="wide161", profile=audit.WIDE[arm])
    events = [header, {"tools": 2}]
    for index in (1, 2):
        sent = 12 if index > 1 and arm.endswith("-on") else 0
        events.append(
            {
                "call": index,
                "in_tokens": 11 * scale,
                "inputs": index * 11 * scale,
                "out_tokens": 4 * scale,
                "outputs": index * 4 * scale,
                "finish": "length" if index == 1 else "stop",
                "reasoning_sent": sent,
                "reasoning_messages": int(bool(sent)),
                "extra": "DO_NOT_EXPORT",
            }
        )
    end = {
        "calls": 2,
        "inputs": 22 * scale,
        "outputs": 8 * scale,
        "stop": "answer",
        "pass_oracle": passed,
    }
    if panel == "git":
        end.update(
            committed_ok=passed,
            delivered=True,
            branch=True,
            clean=True,
            nonempty=True,
            workspace_ok=passed,
        )
    events.append(end)
    return events


class Reduction(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.jobs = {}

    def add(self, rows, fragment=b""):
        header = rows[0]
        path = self.root / f"log-{len(self.jobs)}"
        suite = "python" if "panel" in header else "git"
        self.jobs[suite, header["arm"], header["slot"]] = path
        path.write_bytes(
            b"".join(json.dumps(row).encode() + b"\n" for row in rows) + fragment
        )

    def collect(self):
        with patch.object(audit, "plans", return_value=self.jobs):
            return audit.collect(self.root)

    def test_partial_pairing_no_imputation_or_content(self):
        # Deliberately reverse ordering, with disjoint high-volume trials.
        self.add(records(arm="mini-on", name="private-b", passed=False, scale=20))
        self.add(records(arm="bird-on", name="private-a", passed=False, scale=17))
        self.add(records(arm="bird-on", name="private-b", passed=True, scale=3))
        self.add(records(arm="mini-on", name="private-a", passed=True, scale=4))
        self.add(records(arm="mini-on", name="private-c", passed=False, scale=700))
        self.add(records(arm="bird-on", name="private-d", passed=True, scale=500))
        self.add(
            records(arm="mini-on", name="private-d")[:-1],
            b'{"pass_oracle":true,"x":"\xc3',
        )
        self.add(
            records(arm="bird-on", name="private-c")[:-1]
            + [{"infrastructure": "RuntimeError"}]
        )
        rows = self.collect()
        data = audit.encode(rows)
        self.assertEqual(audit.decode(data), rows)
        text = audit.report(rows)
        for word in ("private-", "DO_NOT_EXPORT", "RuntimeError", "pass_oracle"):
            self.assertNotIn(word, data.decode() + text)
        index = audit.validate(rows)
        a = index["git", "pair", "bird-on", "mini-on"]
        b = index["git", "pair", "mini-on", "bird-on"]
        self.assertEqual((a["graded"], a["only"], b["only"]), (2, 1, 1))
        self.assertEqual((a["calls"], a["inputs"], b["outputs"]), (4, 440, 192))
        self.assertEqual(
            (a["length_calls"], a["length_trials"], a["resent_chars"]), (2, 2, 24)
        )
        self.assertEqual(index["git", "common", "bird-on", ""]["graded"], 0)
        self.assertEqual(index["git", "all", "bird-on", ""]["infra"], 1)
        self.assertEqual(index["git", "all", "mini-on", ""]["infra"], 0)

    def test_python_no_git_and_direction(self):
        for arm in audit.ARMS["python"]:
            self.add(records("python", arm, "exercise", passed=arm == "mini-on"))
        index = audit.validate(self.collect())
        a = index["python", "pair", "bird-on", "mini-on"]
        b = index["python", "pair", "mini-on", "bird-on"]
        self.assertEqual((a["only"], b["only"]), (0, 1))
        self.assertEqual(index["python", "common", "159", ""]["graded"], 1)
        self.assertEqual(index["git", "common", "159", ""]["graded"], 0)

    def test_mismatch_and_duplicate_grade(self):
        for suite in ("git", "python"):
            self.jobs.clear()
            self.add(records(suite, "mini-on"))
            other = records(suite, "bird-on")
            other[0]["fixture"] = "a" * 64
            self.add(other)
            with self.assertRaises(ValueError):
                self.collect()
        rows = records()
        with self.assertRaises(ValueError):
            audit.project([*rows, rows[-1]], "git", "bird-on", "private-a")

    def test_bad_projection(self):
        for i, k, v in [
            (0, "model", "bad"),
            (0, "arm", "wrong"),
            (0, "fixture", "secret"),
            (0, "slot", "unknown"),
            (0, "panel", "wide161"),
            (1, "tools", 0),
            (2, "call", 2),
            (2, "inputs", 9),
            (2, "out_tokens", -2),
            (2, "reasoning_sent", 23),
            (3, "finish", "content"),
            (-1, "outputs", 9),
            (-1, "calls", True),
            (-1, "pass_oracle", 1),
            (-1, "delivered", False),
        ]:
            with self.subTest(field=k):
                rows = records()
                rows[i][k] = v
                with self.assertRaises(ValueError):
                    audit.project(rows, "git", "bird-on", "private-a")
        rows = records("python", "mini-on")
        rows[0]["profile"] = "bad"
        with self.assertRaises(ValueError):
            audit.project(rows, "python", "mini-on", "private-a")

    def test_off_does_not_send_continuation(self):
        rows = records(arm="mini-off")
        rows[3].update(reasoning_sent=2, reasoning_messages=1)
        with self.assertRaises(ValueError):
            audit.project(rows, "git", "mini-off", "private-a")

    def test_common_and_legacy_unknown(self):
        for arm in audit.ARMS["git"]:
            self.add(records(arm=arm))
        index = audit.validate(self.collect())
        self.assertEqual(index["git", "common", "159", ""]["graded"], 1)
        self.assertIsNone(index["git", "common", "159", ""]["resent_chars"])
        self.assertEqual(index["git", "common", "bird-off", ""]["resent_chars"], 0)

    def test_offline_roundtrip_and_reject_tampering(self):
        self.add(records())
        args = ["--output", str(self.root)]
        with patch.object(audit, "plans", return_value=self.jobs):
            audit.main(["--collect", str(self.root), *args])
        csv = self.root / "ovh161.csv"
        md = self.root / "ovh161.md"
        expected = md.read_bytes()
        md.unlink()
        audit.main(args)
        self.assertEqual(expected, md.read_bytes())
        raw = csv.read_bytes()
        with self.assertRaises(ValueError):
            audit.decode(raw.split(b"\n", 1)[1])
        with self.assertRaises(ValueError):
            audit.decode(raw.replace(b"bird-on", b"unknown", 1))
        with self.assertRaises(ValueError):
            audit.decode(raw.rsplit(b"\n", 2)[0])
        csv.write_bytes(
            audit.encode(
                audit.aggregate(
                    {s: {arm: {} for arm in arms} for s, arms in audit.ARMS.items()},
                    audit.Counter(),
                )
            )
        )
        with self.assertRaises(ValueError):
            audit.main(args)
        self.assertEqual(expected, md.read_bytes())


if __name__ == "__main__":
    unittest.main()
