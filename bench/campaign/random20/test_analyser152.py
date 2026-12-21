import gzip
import hashlib
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from random20 import analyser152 as a
from random20 import frozen_hub as hub
from random20 import study121


class Bucket(unittest.TestCase):
    def test_archive_preserves_bytes_and_checks_cells(self):
        header = b"harness,model,effort,benchmark,task,amount\n"
        row = b'pi,Qwen/Qwen4-35B-A3B-FP8,high,deep-swe,"a,b",0.00010\n'
        path = "results/pi/Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv"
        archive = gzip.compress(header + row + row.replace(b"high", b"low"))
        digest = hashlib.sha256(header + row).hexdigest()
        hub._archive.cache_clear()
        self.addCleanup(hub._archive.cache_clear)
        with patch.object(hub, "read_public", return_value=archive) as read:
            with ThreadPoolExecutor(4) as pool:
                data = list(
                    pool.map(lambda _: hub.checked_read(path, digest, 500), range(7))
                )
            self.assertEqual(data, [header + row] * 7)
            read.assert_called_once_with(hub.ARCHIVE, hub.DIGEST, hub.SIZE)
            for name, sha, n in [
                (path, digest, 10),
                (path, "0" * 64, 500),
                (path.replace("/pi/", "/other/"), digest, 500),
            ]:
                with self.assertRaises(ValueError):
                    hub.checked_read(name, sha, n)

    def test_archive_corruption(self):
        with self.assertRaises(ValueError):
            hub.split_cells(gzip.compress(b"bad header\n"))
        with self.assertRaises(ValueError):
            hub.verify(b"wrong archive", hub.DIGEST, hub.SIZE)

    def test_copy_identity_and_meters(self):
        old = {
            "harness": "pi",
            "benchmark": "deep-swe",
            "task": "test",
            "trial": "id",
            "run_id": "full",
            "harness_version": "1",
            "reused_from": "smoke",
            "verdict": "pass",
            "calls": "2",
            "cost_usd": "0",
        }
        new = dict(old, cost_known="no", cost_usd="")
        public = {
            "board_harness": "pi",
            "benchmark": "deep-swe",
            "task": "test",
            "trial": "id",
            "run_id": "full",
            "harness_version": "1",
            "trial_run": "smoke",
            "reused_from": "smoke",
            "outcome": "pass",
            "n_calls": 2,
        }
        a.reconcile(old, new, public)
        for key, bad in {
            "run_id": "other",
            "trial": "other",
            "outcome": "fail",
            "n_calls": None,
            "trial_run": "full",
            "harness_version": "2",
            "reused_from": None,
            "task": "another",
        }.items():
            with self.assertRaises(ValueError):
                a.reconcile(old, new, {**public, key: bad})
        for change in ({"cost_known": "yes"}, {"cost_usd": "0"}, {"calls": "3"}):
            with self.assertRaises(ValueError):
                a.reconcile(old, {**new, **change}, public)
        with self.assertRaises(ValueError):
            a.index([public, public])

    def test_local_green_is_not_a_verdict(self):
        rows = study121.load()
        study121.enrich(rows)
        ds = [r for r in rows if "green_after_last" in r]
        self.assertEqual(len(ds), 396)
        self.assertEqual(a.describe(ds)[:3], (148, 64, 30))
        self.assertEqual(
            a.describe([r for r in ds if r["slot"] in a.GAP])[:3], (73, 33, 14)
        )
        self.assertEqual(
            a.describe([r for r in ds if r["slot"] not in a.GAP])[:3], (75, 31, 16)
        )
        self.assertEqual(a.describe([]), (0, 0, 0, None, None))
