"""Crew-size family tests (Amendment 15). SYNTHETIC. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_crewsize.py"""
import os, sys, json, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config import (SCENARIOS, SENSITIVITY_SCENARIOS, CREW_SIZE_SCENARIOS, CREW_INFO, CREW_COUNTS, CREW_BASE_SCENARIOS,
                    CORPS_SUMMARY, CORPS_TARGET, NASA_STATURE_RANGE, DEV_SEEDS, make_config, scenario_class, crew_sex_tuple)
import generator as g

SEED = DEV_SEEDS[0]
HERE = os.path.dirname(os.path.abspath(__file__))


class TestComposition(unittest.TestCase):
    def test_twelve_crews_sizes_and_mix(self):
        sizes = sorted(sum(v) for v in CREW_COUNTS.values())
        self.assertEqual(sizes, [4] * 3 + [5] * 3 + [6] * 3 + [7] * 3)
        for k, (nf, nm) in CREW_COUNTS.items():
            self.assertGreaterEqual(nf, 1); self.assertGreaterEqual(nm, 1)
            t = crew_sex_tuple(k); self.assertEqual((sum(t), len(t) - sum(t)), (nf, nm))
        self.assertEqual(sum(sum(crew_sex_tuple(k)) for k in CREW_COUNTS), 31)

    def test_registered_scenarios(self):
        self.assertEqual(len(CREW_SIZE_SCENARIOS), 12 * (6 + 2))
        self.assertFalse(set(CREW_SIZE_SCENARIOS) & (set(SCENARIOS) | set(SENSITIVITY_SCENARIOS)))
        n = "C4b_s2_hidden_decline"; self.assertEqual(scenario_class(n), "decline")
        self.assertEqual(scenario_class("C7c_s1_benign"), "benign")
        c = CREW_SIZE_SCENARIOS["C6c_a7_illness_flag"]
        self.assertEqual(c.n_crew, 6); self.assertEqual(c.body_gamma, 0.0); self.assertEqual(c.stature_range, NASA_STATURE_RANGE)


class TestGenerator(unittest.TestCase):
    def test_sizes_and_sex_follow_config(self):
        for name in ("C4c_s1_benign", "C7a_s2_hidden_decline", "C5b_a8_immature_baseline"):
            s = g.generate(make_config(name), SEED); c = CREW_INFO[name]["crew"]
            self.assertEqual(s.x.shape[0], sum(CREW_COUNTS[c])); self.assertEqual(list(s.body["female"]), list(crew_sex_tuple(c)))

    def test_stature_within_nasa_range(self):
        cfg = make_config("C7c_s1_benign", n_crew=7)
        for sd in DEV_SEEDS[:30]:
            st = g.generate(cfg, sd).body["stature_m"]
            self.assertTrue(((st >= NASA_STATURE_RANGE[0]) & (st <= NASA_STATURE_RANGE[1])).all())

    def test_corps_means_with_truncation_effect(self):
        # many draws: mean near the corps mean, a little above/below because of truncation; far from ANSUR means
        import dataclasses
        cfg = dataclasses.replace(make_config("C6a_s1_benign"), n_crew=3000, crew_sex=tuple([1, 0] * 1500))
        b = g.generate(cfg, SEED).body
        for sex, key in ((0, "male"), (1, "female")):
            m = b["female"] == sex; ref = CORPS_TARGET[key]
            self.assertAlmostEqual(float(b["stature_m"][m].mean()), ref["stature"][0], delta=0.004)
            self.assertAlmostEqual(float(b["mass_kg"][m].mean()), ref["mass"][0], delta=0.8)

    def test_truncated_draws_hit_the_founder_targets_and_range(self):
        import dataclasses
        cfg = dataclasses.replace(make_config("C6a_s1_benign"), n_crew=6000, crew_sex=tuple([1, 0] * 3000))
        b = g.generate(cfg, DEV_SEEDS[1]).body
        self.assertTrue(((b["stature_m"] >= NASA_STATURE_RANGE[0]) & (b["stature_m"] <= NASA_STATURE_RANGE[1])).all())
        for sex, key in ((0, "male"), (1, "female")):
            m = b["female"] == sex; ref = CORPS_TARGET[key]
            r = float(np.corrcoef(b["stature_m"][m], b["mass_kg"][m])[0, 1])
            self.assertTrue(0.3 < r < ref["corr"] + 0.02)         # range restriction lowers the realized correlation
            self.assertLess(float(b["stature_m"][m].std(ddof=1)), ref["stature"][1] + 1e-9)    # truncation shrinks the spread

    def test_gamma_zero_changes_nothing_but_record(self):
        a = g.generate(make_config("C5a_s1_benign"), SEED)
        b = g.generate(make_config("C5a_s1_benign", body_size=False, crew_sex=None, stature_range=None), SEED)
        np.testing.assert_array_equal(a.x, b.x); self.assertIsNone(b.body); self.assertTrue(np.allclose(a.body["mult"], 1.0))

    def test_gamma_g05_scales_aftereffect_only(self):
        a = g.generate(make_config("C6b_s1_benign"), SEED); b = g.generate(make_config("C6b_s1_benign_g05"), SEED)
        land = int(np.flatnonzero(a.session_day >= 240)[0])
        np.testing.assert_array_equal(a.x[:, :land], b.x[:, :land]); self.assertFalse(np.allclose(a.x[:, land + 2:], b.x[:, land + 2:]))
        np.testing.assert_array_equal(a.body["stature_m"], b.body["stature_m"])

    def test_crew_sex_length_checked(self):
        with self.assertRaises(AssertionError):
            g.generate(make_config("C4a_s1_benign", n_crew=5), SEED)

    def test_original_scenarios_draw_no_body_record(self):
        # bit-identity of the original ten is asserted by the golden-hash test in test_generator.py
        for n in ("s1_benign", "a7_illness_flag", "s2_hidden_decline"):
            self.assertIsNone(g.generate(SCENARIOS[n], SEED).body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
