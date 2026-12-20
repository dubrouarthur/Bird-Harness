"""Offline checks for the matched chart. No synthetic results are published."""
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree

if __package__:
    from . import chart119 as c
else:
    import chart119 as c

p = c.p


def labels(svg):
    return [t.text for t in ElementTree.fromstring(svg).findall(".//{*}text")]


class Chart(TestCase):
    def setUp(self):
        self.base = p.group(p.read())[0][86]

    def test_partial_panels_repeats_and_other_suite_never_add_a_zero(self):
        self.assertIsNone(c.render(True, {}))
        self.assertEqual(c.picture(False, "bench", {117: self.base}), [])
        pilots = {117: dict(self.base), 118: {i: self.base[i] for i in (1, 15, 19)}}
        for v in (117, 118):
            pilots[v][35] = dict(self.base[15], slot=35, attempt="2", calls=9999)
        self.assertEqual(c.paired(pilots)[0], [15, 19])
        for en in (True, False):
            values = labels(c.render(en, pilots))
            self.assertEqual(values.count("0/2"), 3)
            self.assertEqual(values.count(str(self.base[15]["calls"] + self.base[19]["calls"])), 3)
            self.assertNotIn("Koota", values)
            self.assertIn("FastAPI", values)
            self.assertFalse(any("9999" in s for s in values))

    def test_controls_ranks_task_scores_and_language(self):
        # Make one trial pass and the other fail, regardless of partial test counts.
        a = dict(self.base[15], reward=1, f2p_passed=137, p2p_passed=3134, patch=100)
        b = dict(a, reward=0, p2p_passed=3133)
        pilots = {117: {15: a}, 118: {15: b}}
        solved = sum(h[15] for h in p.REFERENCE.values())
        for en, code, disclaimer in ((True, "en", "no official rank"), (False, "fr", "aucun rang officiel")):
            values = labels(c.render(en, pilots))
            self.assertIn("=1/26", values)
            self.assertIn(f"={1+solved}/26", values)
            self.assertIn(f"{solved}/25", values)
            self.assertTrue(any(disclaimer in s for s in values))
            link = c.picture(en, "test", pilots)[-1]
            self.assertIn("H86 0/1 · H117 1/1 · H118 0/1", link)
            self.assertIn(f"(test/paired119-{code}.svg)", link)

    def test_different_verifier_population_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "test population"):
            c.render(True, {117: self.base, 118: {15: dict(self.base[15], p2p_total=3135)}})

    def test_full_draw_and_shared_baseline(self):
        pilots = {117: self.base, 118: self.base}
        self.assertEqual(len(c.paired(pilots)[0]), 11)
        values = labels(c.render(False, pilots))
        self.assertIn("ofetch", values)
        self.assertIn("eicrud", values)
        self.assertTrue(any("Rust 1.91.1" in s for s in values))
        with patch.object(p, "read", return_value=[
            r for r in p.read() if r["v"] != 86 or r["slot"] != 15
        ]):
            self.assertNotIn("FastAPI", labels(c.render(True, pilots)))

    def test_candidate_enters_only_with_a_common_first_attempt(self):
        pilots = {117: self.base, 118: {i: self.base[i] for i in (15, 19)}}
        unchanged = c.render(True, pilots)
        # No verdict, an unrelated slot, a different benchmark and a repeat are all excluded.
        pilots[119] = {}
        self.assertEqual(unchanged, c.render(True, pilots))
        pilots[119] = {4: self.base[4], 1: self.base[1], 35: dict(self.base[15], calls=9999)}
        self.assertEqual(unchanged, c.render(True, pilots))
        pilots[119][15] = dict(self.base[15], reward=1, calls=13)
        ids, arms = c.paired(pilots)
        self.assertEqual(ids, [15])
        self.assertEqual(list(arms), [86, 117, 118, 119])
        for en in (True, False):
            values = labels(c.render(en, pilots))
            self.assertIn("FastAPI", values)
            self.assertNotIn("Go · graph export", values)
            self.assertIn("13", values)
            self.assertEqual(values.count("H119"), 2)
            self.assertIn("H86 0/1 · H117 0/1 · H118 0/1 · H119 1/1", c.picture(en, ".", pilots)[-1])
        pilots[119][15]["p2p_total"] += 1
        with self.assertRaisesRegex(ValueError, "test population"):
            c.render(True, pilots)

    def test_h120_uses_only_shared_first_attempts_in_chronological_order(self):
        rev = "0d9c53b8ca40648e802adb2fe405e78b411ef922"
        self.assertEqual(p.PILOTS[120], rev)
        pilots = {119: {15: self.base[15], 19: self.base[19]}, 118: self.base, 117: self.base}
        prior = c.render(True, pilots)
        pilots[120] = {4: self.base[4], 1: self.base[1], 35: dict(self.base[15], calls=9999)}
        self.assertEqual(prior, c.render(True, pilots))
        pilots[120][15] = dict(self.base[15], reward=1, calls=25)
        ids, arms = c.paired(dict(reversed(list(pilots.items()))))
        self.assertEqual(ids, [15])
        self.assertEqual(list(arms), [86, 117, 118, 119, 120])
        for en in (True, False):
            values = labels(c.render(en, pilots))
            self.assertEqual(values.count("H120"), 2)
            self.assertNotIn("Go · graph export", values)
            self.assertNotIn("Koota", values)
            self.assertIn("H119 0/1 · H120 1/1", c.picture(en, ".", pilots)[-1])
        pilots[120][15]["f2p_total"] += 1
        with self.assertRaisesRegex(ValueError, "test population"):
            c.render(True, pilots)

    def test_three_to_seven_versions_keep_distinct_task_columns(self):
        for versions in ((117, 120), (117, 118, 120), (117, 118, 119, 120), (117, 118, 119, 120, 124), (117, 118, 119, 120, 124, 126)):
            pilots = {v: self.base for v in versions}
            ids, arms = c.paired(pilots)
            self.assertEqual(len(ids), 11)
            self.assertEqual(list(arms), [86, *versions])
            for en in (True, False):
                svg = ElementTree.fromstring(c.render(en, pilots))
                boxes = [r for r in svg.findall(".//{*}rect") if r.get("rx") == "6"]
                self.assertEqual(len(boxes), len(ids) * len(arms))
                row = [(int(r.get("x")), int(r.get("width"))) for r in boxes[:len(arms)]]
                self.assertTrue(all(x+w < right for (x,w), (right,_) in zip(row, row[1:])))
                self.assertTrue(all(220 <= x and w >= 84 and x+w <= (862 if len(arms) == 7 else 770 if len(arms) == 6 else 735) for x,w in row))

    def test_h124_keeps_prior_comparison_until_a_shared_verdict(self):
        pilots = {v: {i: self.base[i] for i in (15, 19)} for v in (117, 118, 119, 120)}
        for en in (True, False):
            unchanged = c.render(en, pilots)
            for extra in ({}, {7: self.base[7]}, {15: None}, {15: dict(self.base[15], reward=None)},
                          {15: dict(self.base[15], task="different-draw")},
                          {15: dict(self.base[15], attempt="2")}, {101: self.base[19]}):
                self.assertEqual(unchanged, c.render(en, {**pilots, 124: extra}))
            mixed = {124: {15: dict(self.base[15], reward=1, calls=25),
                           19: dict(self.base[19], task="different-draw")}, **pilots}
            ids, arms = c.paired(mixed)
            self.assertEqual(ids, [15])
            self.assertEqual(list(arms), [86, 117, 118, 119, 120, 124])
            values = labels(c.render(en, mixed))
            self.assertEqual(values.count("H124"), 2)
            self.assertIn("H120 0/1 · H124 1/1", c.picture(en, ".", mixed)[-1])
            self.assertNotIn("Go · graph export", values)
            mixed[124][15]["p2p_total"] += 1
            with self.assertRaisesRegex(ValueError, "test population"):
                c.render(en, mixed)
