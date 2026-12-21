"""H160 preflight must not accept a hint from a user or an old tool list."""

import copy
import unittest

from ovh159.terminal160 import candidate, enabled160


class TerminalPreflight(unittest.TestCase):
    def test_profile(self):
        profile = {
            "reasoning_effort": "high",
            "messages": [
                {
                    "role": "system",
                    "content": "Use project_run for Git. Use up to three independent inspections together.",
                }
            ],
            "tools": [{"function": {"name": "project_run"}}],
        }
        self.assertTrue(enabled160(profile))
        for mode in ("role", "old", "missing", "both", "duplicate", "low"):
            payload = copy.deepcopy(profile)
            if mode == "role":
                payload["messages"][0]["role"] = "user"
            elif mode == "old":
                payload["messages"][0]["content"] += " Keep the investigation short."
            elif mode == "missing":
                payload["tools"] = []
            elif mode == "both":
                payload["tools"].append({"function": {"name": "project_commit"}})
            elif mode == "duplicate":
                payload["tools"] *= 2
            else:
                payload["reasoning_effort"] = "low"
            with self.subTest(mode=mode):
                self.assertFalse(enabled160(payload))

    def test_unknown_host(self):
        for alias in ("33d", "33f", "other"):
            with self.assertRaises(ValueError):
                candidate(alias, b"")
