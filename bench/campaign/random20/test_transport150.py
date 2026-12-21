"""Synthetic source fixtures only. No shell, external files or model calls."""

import ast
import copy
import hashlib
import itertools
import unittest

if __package__:
    from . import transport150 as adapter
else:
    import transport150 as adapter


def stub(network="loopback"):
    ds = network == "loopback"
    revision = "a" * 40
    params = ",defaults" if ds else ""
    kwargs = ",**defaults" if ds else ""
    return f"""
MODEL={adapter.WIRE_ROUTE!r}
CAP={1650000000 if ds else 1100000000}
RESERVE=170000000
log("profile999",json.dumps(dict(slot=int(sys.argv[1]),v=999,revision="{revision}",model=MODEL,effort="high",host=126,network="{network}",cap_nano=CAP)))
def evaluate(slot,v,worker,task,limit{params}):
 if worker:
  def ask(data,timeout):
   assert data["model"]==MODEL and data['reasoning_effort']=='high'
   d=fixture()
   if d.get('model','').lower()!='qwen/qwen4-35b-a3b':raise Incident('model')
   u=d.get('usage',{{}})
   if u.get('cost') is None:raise Incident('usage')
   settle(previous_charge,u['cost'])
   m['nano']+=round(Decimal(str(u['cost']))*1000000000)
{adapter.HISTORICAL}
  signal.signal(signal.SIGALRM,expired)
  signal.alarm(int(limit))
  try:
   with tempfile.TemporaryDirectory() as d:
    outcome=cli.session(task,model=MODEL,effort='high',transport=ask,prefix=['runner'],external_limits=True,
     trajectory=P(d)/'t.json',context_window=1048576,max_output_tokens=393216{kwargs})
  finally:signal.alarm(0)
  return outcome
"""


def digest(source):
    return hashlib.sha256(source.encode()).hexdigest()


def transform(source, counters=False, deadline=False):
    return adapter.install(
        source, expected_sha256=digest(source), counters=counters, deadline=deadline
    )


class Transport150(unittest.TestCase):
    def test_four_profiles_preserve_other_inputs(self):
        for network in ("loopback", "online"):
            src = stub(network)
            profiles = set()
            for counters, deadline in itertools.product((False, True), repeat=2):
                new = transform(src, counters, deadline)
                tree = ast.parse(new)
                label = next(
                    l for l in new.splitlines() if l.startswith('log("profile')
                )
                profiles.add(label)
                self.assertIn('log("profile150transport",', label)
                self.assertIn('v=999,revision="' + "a" * 40 + '"', label)
                self.assertIn(f'host=126,network="{network}",cap_nano=CAP,', label)
                self.assertTrue(
                    label.endswith(
                        f"transport=150,counters={counters},deadline={deadline})))"
                    )
                )
                self.assertEqual(adapter.HISTORICAL in new, not counters)
                self.assertEqual("return trial_reply(d, wired=True)" in new, counters)
                self.assertEqual("delivery_deadline=deadline150" in new, deadline)
                self.assertEqual("time.monotonic()" in new, deadline)
                if deadline:
                    self.assertIn(
                        "deadline150=time.monotonic()+int(limit)\n  signal.alarm(int(limit))",
                        new,
                    )
                # Compare the complete wrapper after undoing just the named
                # changes. This covers accounting, kwargs, caps and timers.
                original = next(
                    l for l in src.splitlines() if l.startswith('log("profile')
                )
                undo = new.replace(label, original)
                if counters:
                    start = undo.index("   WIRE_ROUTE=")
                    stop = undo.index("\n  signal.signal(", start)
                    undo = undo[:start] + adapter.HISTORICAL + undo[stop:]
                undo = undo.replace("  deadline150=time.monotonic()+int(limit)\n", "")
                undo = undo.replace("delivery_deadline=deadline150,", "")
                self.assertEqual(undo, src)
                self.assertEqual(
                    sum(
                        isinstance(n, ast.FunctionDef) and n.name == "trial_reply"
                        for n in ast.walk(tree)
                    ),
                    int(counters),
                )
                with self.assertRaises(ValueError):
                    transform(new, counters, deadline)
            self.assertEqual(len(profiles), 4)

    def test_approved_digest_and_boolean_switches_are_required(self):
        src = stub()
        for bad in (None, 0, 1, "false", [], 1.0):
            with self.assertRaises(ValueError):
                transform(src, bad, True)
            with self.assertRaises(ValueError):
                transform(src, False, bad)
        for sha in (None, digest(src)[:8], digest(src.upper()), " " + digest(src)):
            with self.assertRaises(ValueError):
                adapter.install(src, expected_sha256=sha, counters=True, deadline=True)
        with self.assertRaises(ValueError):
            adapter.install(
                src + "# drift",
                expected_sha256=digest(src),
                counters=False,
                deadline=False,
            )

    def test_unrecognized_host_rejected_even_with_matching_digest(self):
        src = stub()
        changes = (
            ("v=999", "v=998"),
            ("host=126", "host=125"),
            ("loopback", "online"),
            ("loopback", "offline"),
            ("CAP=1650000000", "CAP=1650000001"),
            ("RESERVE=170000000", "RESERVE=0"),
            ("high", "low"),
            ("pearl-research", "other"),
            ("settle(previous_charge", "skip(previous_charge"),
            ("m['nano']+=", "m['nano']="),
            ("int(limit)", "limit+1"),
            ("finally:signal.alarm(0)", "finally:pass"),
            ("'content','tool_calls'", "'content','other'"),
            ("context_window=1048576", "context_window=4096"),
            ("external_limits=True", "external_limits=False"),
            (",**defaults)", ")"),
            ("\n", "\r\n"),
        )
        for before, after in changes:
            with self.subTest(before=before), self.assertRaises(ValueError):
                transform(src.replace(before, after), True, True)
        for extra in (
            src,
            adapter.HISTORICAL,
            "delivery_deadline=1",
            "signal.alarm(1)",
            "   cli.session()",
            "def ask(data,timeout):",
            "host=126",
        ):
            with self.subTest(extra=extra[:10]), self.assertRaises(ValueError):
                transform(src + extra + "\n")

    def test_usage_only_no_legacy_marker_or_invented_cache(self):
        msg = {
            "role": "assistant",
            "content": None,
            "tool_calls": [],
            "function_call": {"name": "ignored"},
            "extra": "ignored",
        }
        raw = {
            "model": adapter.WIRE_ROUTE.split(":")[0],
            "choices": [{"message": msg, "finish_reason": "tool_calls"}],
            "usage": {"prompt_tokens": 40, "completion_tokens": 8, "cost": "ignored"},
        }
        original = copy.deepcopy(raw)
        expected = {
            "choices": [
                {
                    "finish_reason": "tool_calls",
                    "message": {"role": "assistant", "content": None, "tool_calls": []},
                }
            ]
        }
        result = adapter.trial_reply(raw, wired=True)
        self.assertEqual(
            result.pop("usage"), {"prompt_tokens": 40, "completion_tokens": 8}
        )
        self.assertEqual(result, expected)
        self.assertEqual(raw, original)
        raw["usage"]["prompt_tokens_details"] = {"cached_tokens": 0}
        self.assertEqual(
            adapter.trial_reply(raw, wired=True)["usage"]["cached_tokens"], 0
        )
        raw["usage"]["cached_tokens"] = 20
        self.assertNotIn("cached_tokens", adapter.trial_reply(raw, wired=True)["usage"])
        raw["usage"]["prompt_tokens"] = True
        with self.assertRaises(ValueError):
            adapter.trial_reply(raw, wired=True)
