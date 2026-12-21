import unittest

from ovh159.flow import projection159


class Recorder(unittest.TestCase):
    def test_wire(self):
        def event(i, name, **kwargs):
            return dict(request=i, event=name, **kwargs)

        def act(i, name, outcome="returned", revision="same"):
            return event(i, "action", tool=name, outcome=outcome, revision=revision)

        record = {
            "requests": 6,
            "dropped": 0,
            "events": [
                event(1, "request"),
                act(1, "project_read"),
                act(1, "project_read"),
                event(2, "request"),
                event(2, "refused", reason="never_export"),
                event(3, "request"),
                act(3, "project_run", "nonzero"),
                event(4, "request"),
                act(4, "project_edit", revision="changed"),
                event(5, "request"),
                act(5, "untrusted_tool_name"),
                event(6, "request"),
            ],
        }
        self.assertEqual(projection159(record), "rr.d.e.A.o.-")
        self.assertFalse(projection159(dict(record, dropped=1)))
        self.assertFalse(projection159(dict(record, requests=7)))
        record["events"].append(act(2, "project_read"))
        self.assertFalse(projection159(record))
