from unittest import TestCase

if __package__:
    from . import flow147 as f
else:
    import flow147 as f


def turn(*commands):
    return {
        "tool_calls": [
            {"function_name": "terminal", "arguments": {"command": cmd}}
            for cmd in commands
        ]
    }


class Flow(TestCase):
    def test_fixed(self):
        stats = f.analyze(f.load())
        self.assertEqual(stats["adjacent_edit_pct"]["fail_minus_pass"], -16.796)
        self.assertEqual(stats["unfolded_reads"]["positive"], 5)
        self.assertEqual(stats["unfolded_reads"]["fail_minus_pass"], 31.8)
        self.assertEqual(stats["mid_read_pct"]["positive"], 5)
        self.assertEqual(stats["read_runs3"]["positive"], 5)

    def test_group_ambiguity_and_overlapping_transitions(self):
        edit = "sed -i 's/a/b/' source.txt"
        row = f.measure(
            [
                turn("ls && cat a; cat b | head"),
                turn(edit, "cat a"),
                turn(edit),
                turn(edit),
                turn("pytest", "cat b"),
                turn("ls"),
                turn(edit),
            ]
        )
        self.assertEqual((row["edit_turns"], row["edit_then_edit"]), (4, 2))
        self.assertEqual((row["interior_probes"], row["interior_reads"]), (1, 1))
        self.assertEqual(row["extra_read_markers"], 2)
        self.assertTrue(all(type(v) is int for v in row.values()))

    def test_incomplete_or_impossible(self):
        for key in (
            "first_edit",
            "attempt",
            "extra_read_markers",
            "edit_then_edit",
            "interior_reads",
        ):
            data = f.load()
            data[0][key] = 0 if key == "extra_read_markers" else 999
            with self.subTest(key=key), self.assertRaises(ValueError):
                f.analyze(data)
