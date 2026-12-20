import unittest

try:
    from . import wire115 as w
except ImportError:
    import wire115 as w


class Transport(unittest.TestCase):
    def reply(self, **usage):
        result = {"model": w.WIRE_ROUTE.split(":")[0],
                  "usage": {"prompt_tokens": 50, "completion_tokens": 7, "ignored": "extra", **usage},
                  "choices": [{"finish_reason": "tool_calls",
                               "message": {"role": "assistant", "tool_calls": [], "extra": "never"}}]}
        old = w.trial_reply(result, wired=False)
        new = w.trial_reply(result, wired=True)
        self.assertEqual(list(old), ["choices"])
        self.assertEqual(old["choices"], new["choices"])
        self.assertEqual(set(new["choices"][0]["message"]), {"role", "tool_calls"})
        self.assertNotIn("ignored", new["usage"])
        return new["usage"]

    def test_numeric_only(self):
        self.assertEqual(self.reply(), {"prompt_tokens": 50, "completion_tokens": 7})
        self.assertEqual(self.reply(prompt_tokens_details={"cached_tokens": 0})["cached_tokens"], 0)
        self.assertNotIn("cached_tokens", self.reply(cached_tokens=4, prompt_tokens_details={"cached_tokens": 8}))
        for invalid in (-5, True, 0.0, "0", 51):
            self.assertNotIn("cached_tokens", self.reply(cached_tokens=invalid))
        for invalid in (-1, False, "5", 1.1):
            with self.assertRaises(ValueError):
                self.reply(completion_tokens=invalid)

    def test_deadline_is_for_guidance_only(self):
        self.assertEqual(w.trial_options(3.2, 3600, wired=False), {})
        self.assertEqual(w.trial_options(3.2, 3600, wired=True), {"delivery_deadline": 3603.2})
        for now, limit in [(float("nan"), 10), (100, 0), (False, 50), (100, True)]:
            with self.assertRaises(ValueError):
                w.trial_options(now, limit, wired=True)
