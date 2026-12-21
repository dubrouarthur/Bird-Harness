from unittest import TestCase

if __package__:
    from . import contrast147 as c
else:
    import contrast147 as c


class MatchedOpenHands(TestCase):
    def test_internal_mixed(self):
        rows = c.observations()
        self.assertEqual(len(rows), 6)
        by_task = c.pairs(rows)
        self.assertEqual(sorted(by_task), [4, 9, 10, 14, 17])
        s = c.summarize(by_task)
        self.assertEqual(s["reads"]["positive"], 5)
        self.assertEqual(s["without_bundle"]["positive"], 5)
        self.assertEqual(s["reads_post"]["loo_range"], [5.625, 23.25])
        self.assertEqual(s["reads_post"]["fail_minus_pass"], 18.2)
        self.assertEqual(s["reads"]["fail_minus_pass"], 23.3)
        self.assertEqual(s["edit_turns_per_100_from_first"]["positive"], 0)
        self.assertEqual(s["edit_turns_per_100_from_first"]["fail_minus_pass"], -10.029)
        self.assertEqual(s["suites"]["fail_minus_pass"], 0)

    def test_completeness(self):
        for mutation in (
            "duplicate",
            "attempt",
            "missing",
            "outcome",
            "boundary",
            "denominator",
        ):
            data = c.observations()
            if mutation == "duplicate":
                data[9][0] = data[9][1]
            if mutation == "attempt":
                data[9].pop()
            if mutation == "missing":
                del data[18]
            if mutation == "outcome":
                data[18][1]["passed"] = 0
            if mutation == "boundary":
                data[9][1]["last_edit"] = 1
            if mutation == "denominator":
                data[9][0]["reads_pre"] += 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                c.pairs(data)

    def test_grouping_is_two_distinct_counters(self):
        data = c.observations()
        for row in data[14]:
            stats = c.features(row)
            self.assertEqual(
                stats["bundled_reads"] + stats["without_bundle"], stats["reads"]
            )
            self.assertEqual(
                stats["before"] + stats["during"] + stats["after"], stats["turns"]
            )
            self.assertEqual(
                stats["extra_read_tools"]
                + stats["extra_edit_tools"]
                + row["grouped_other"]
                - row["other_groups"],
                stats["extra_tools"],
            )
