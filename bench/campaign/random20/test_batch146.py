from unittest import TestCase

if __package__:
    from . import batch146 as b
else:
    import batch146 as b


def shell(command):
    return {"function_name": "terminal", "arguments": {"command": command}}


def editor(command="view", file="a", span=None):
    return {
        "function_name": "file_editor",
        "arguments": {"command": command, "path": file, "view_range": span},
    }


def grouped(*tools):
    return {"tool_calls": list(tools)}


class TestBatches(TestCase):
    def test_pinned_actions(self):
        rows = b.load()
        self.assertEqual(len(rows), 18)
        first = [r for r in rows if r["attempt"] == 1]
        counts = [
            sum(r[key] for r in first)
            for key in (
                "calls",
                "turns",
                "actions",
                "groups",
                "read_groups",
                "edit_groups",
                "reads_pre",
                "reads_post",
                "reads_revisited",
                "reads_repeated",
            )
        ]
        self.assertEqual(counts, [814, 805, 915, 100, 39, 34, 177, 240, 0, 2])

    def test_within_task_contrast(self):
        rows = b.load()
        for slot in b.PICKS:
            attempts = [r for r in rows if r["slot"] == slot]
            passes = [r for r in attempts if r["passed"]]
            losses = [r for r in attempts if not r["passed"]]
            if slot == 18:
                self.assertEqual(len(passes), 3)
                self.assertEqual(min(r["groups"] for r in passes), 0)
                continue
            self.assertEqual(len(passes), 2)
            self.assertLess(max(r["reads"] for r in passes), losses[0]["reads"])
            if slot == 17:
                self.assertLess(losses[0]["calls"], min(r["calls"] for r in passes))

    def test_only_named_numeric_fields_and_expected_totals(self):
        rows = b.load()
        refs = b.refs()
        for field in (
            "sha256",
            "slot",
            "passed",
            "reads",
            "groups",
            "attempt",
            "extra",
        ):
            with self.subTest(field=field), self.assertRaises((ValueError, TypeError)):
                b.check([dict(rows[0], **{field: 99})] + rows[1:], refs)
        with self.assertRaises(ValueError):
            b.check(rows[:-1], refs)

    def test_native_ranges_and_ambiguous_mixed_batches(self):
        r = b.measure(
            [
                grouped(editor(), editor()),
                grouped(editor(span=[1, 3])),
                grouped(editor()),
                grouped(editor("create"), editor(file="other")),
                grouped(editor()),
                grouped(editor(file="other")),
            ]
        )
        self.assertEqual((r["reads_pre"], r["mixed_reads"], r["reads_post"]), (4, 1, 2))
        self.assertEqual((r["reads_repeated"], r["reads_revisited"]), (1, 1))
        self.assertEqual(
            (r["read_groups"], r["edit_groups"], r["other_groups"]), (1, 0, 1)
        )

    def test_order_and_no_identifiers(self):
        r = b.measure(
            [
                grouped(editor("insert"), editor("insert", "different")),
                grouped(editor("insert"), editor("insert")),
                grouped(shell("cd x && cat y | head"), shell("ls && cat y")),
                grouped(shell("pytest -q | tail")),
            ]
        )
        self.assertEqual((r["distinct_file_edit_groups"], r["edit_groups"]), (1, 2))
        self.assertEqual(
            (r["filtered_reads"], r["bundled_reads"], r["suite_only_filtered"]),
            (1, 1, 1),
        )
        self.assertTrue(all(type(v) is int for v in r.values()))

    def test_overlap_and_unidentified_paths(self):
        r = b.measure(
            [
                grouped(
                    editor("insert"), editor("insert", "different"), editor("insert")
                ),
                grouped(editor("insert"), shell("cat > tmp")),
                grouped(editor("insert"), editor("insert")),
            ]
        )
        self.assertEqual(
            (
                r["same_file_edit_groups"],
                r["overlap_file_edit_groups"],
                r["unknown_file_edit_groups"],
                r["distinct_file_edit_groups"],
            ),
            (1, 1, 1, 0),
        )
        self.assertEqual(
            (
                r["same_file_edits"],
                r["overlap_file_edits"],
                r["unknown_file_edits"],
                r["distinct_file_edits"],
            ),
            (2, 3, 2, 0),
        )
