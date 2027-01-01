"""Data-informed robustness family tests (D1, D3, D4, D5). SYNTHETIC. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_sensitivity.py"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config import make_config, SCENARIOS, SENSITIVITY_SCENARIOS, ROBUSTNESS_CLASS, DEV_SEEDS, scenario_class, ANSUR_SUMMARY
import generator as g

SEED = DEV_SEEDS[0]


def at(sim, day):
    return int(np.flatnonzero(sim.session_day == day)[0])


class TestFamily(unittest.TestCase):
    def test_family_is_separate_and_classified(self):
        self.assertEqual(set(ROBUSTNESS_CLASS), set(SENSITIVITY_SCENARIOS))
        self.assertFalse(set(SENSITIVITY_SCENARIOS) & set(SCENARIOS))
        self.assertEqual(len(SCENARIOS), 15)
        self.assertEqual(scenario_class("d3_null_co2"), "robustness")
        self.assertEqual(scenario_class("s2_hidden_decline"), "decline")

    def test_d1_plateau_rises_holds_and_recovers(self):
        s = g.generate(make_config("d1_plateau_adaptation"), SEED)
        a = s.x_parts["adapt"][:, :, 0]
        self.assertLess(float(np.abs(a[:, at(s, 60)]).max()), 1e-9)                      # nothing before launch
        ratio_hold = a[:, at(s, 210)] / a[:, at(s, 150)]
        self.assertTrue(np.allclose(ratio_hold, 1.0, atol=1e-6))                         # flat plateau
        ps = a[:, at(s, 210)] / -3.0                                                     # person scale
        self.assertTrue((ps > 0).all())
        rec = a[:, at(s, 246)] / a[:, at(s, 240)]
        self.assertTrue(np.allclose(rec, np.exp(-6.0 / 7.0), atol=1e-9))                 # recovery time constant 7 d

    def test_d4_only_changes_recovery(self):
        s0 = g.generate(SCENARIOS["s1_benign"], SEED); s4 = g.generate(make_config("d4_fast_recovery"), SEED)
        np.testing.assert_array_equal(s0.x_parts["adapt"][:, :at(s0, 240), :], s4.x_parts["adapt"][:, :at(s4, 240), :])
        a = s4.x_parts["adapt"][:, :, 0]
        self.assertTrue(np.allclose(a[:, at(s4, 246)] / a[:, at(s4, 240)], np.exp(-6.0 / 7.0), atol=1e-9))
        b = s0.x_parts["adapt"][:, :, 0]
        self.assertTrue(np.allclose(b[:, at(s0, 246)] / b[:, at(s0, 240)], np.exp(-6.0 / 20.0), atol=1e-9))

    def test_d3_null_co2_removes_only_the_co2_component(self):
        s1 = g.generate(SCENARIOS["s1_benign"], SEED); s3 = g.generate(make_config("d3_null_co2"), SEED)
        self.assertEqual(float(np.abs(s3.expl_by_exposure[:, :, :, 0]).max()), 0.0)
        self.assertGreater(float(np.abs(s1.expl_by_exposure[:, :, :, 0]).max()), 0.1)
        np.testing.assert_array_equal(s1.expl_by_exposure[:, :, :, 1:], s3.expl_by_exposure[:, :, :, 1:])
        np.testing.assert_array_equal(s1.x_parts["base"], s3.x_parts["base"])


class TestBodySize(unittest.TestCase):
    def test_draws_match_ansur_summaries(self):
        s = g.generate(make_config("d5_body_g05", n_crew=3000), SEED); b = s.body
        self.assertAlmostEqual(float(b["female"].mean()), 0.5, delta=0.03)
        for sex, key in ((0, "male"), (1, "female")):
            m = b["female"] == sex
            ref = ANSUR_SUMMARY[key]
            self.assertAlmostEqual(float(b["stature_m"][m].mean()), ref["stature"][0], delta=0.006)
            self.assertAlmostEqual(float(b["stature_m"][m].std(ddof=1)), ref["stature"][1], delta=0.005)
            self.assertAlmostEqual(float(b["mass_kg"][m].mean()), ref["mass"][0], delta=1.0)
            self.assertAlmostEqual(float(b["mass_kg"][m].std(ddof=1)), ref["mass"][1], delta=0.8)
            self.assertAlmostEqual(float(np.corrcoef(b["stature_m"][m], b["mass_kg"][m])[0, 1]), ref["corr"], delta=0.05)

    def test_gamma_zero_changes_nothing_but_adds_body_record(self):
        s1 = g.generate(SCENARIOS["s1_benign"], SEED); s5 = g.generate(make_config("d5_body_g0"), SEED)
        np.testing.assert_array_equal(s1.x, s5.x)
        np.testing.assert_array_equal(np.nan_to_num(s1.y), np.nan_to_num(s5.y))
        self.assertIsNone(s1.body); self.assertIsNotNone(s5.body)
        self.assertTrue(np.allclose(s5.body["mult"], 1.0))

    def test_gamma_scales_only_the_aftereffect(self):
        s0 = g.generate(make_config("d5_body_g0"), SEED); s1 = g.generate(make_config("d5_body_g10"), SEED)
        land = at(s0, 240)
        np.testing.assert_array_equal(s0.x[:, :land], s1.x[:, :land])                    # identical until landing
        m = s1.body["mult"]
        d = (s1.x - s0.x)[:, at(s0, 246), 0] / s0.x_parts["adapt"][:, at(s0, 246), 0]    # delta / baseline adapt
        np.testing.assert_allclose(d, m - 1.0, atol=1e-9)
        np.testing.assert_array_equal(s0.x_parts["base"], s1.x_parts["base"])             # same crews, paired
        np.testing.assert_array_equal(s0.body["stature_m"], s1.body["stature_m"])

    def test_original_scenarios_do_not_draw_body_stream(self):
        for sc in ("s1_benign", "a7_illness_flag", "s8_load_spike"):
            self.assertIsNone(g.generate(SCENARIOS[sc], SEED).body)

    def test_load_effect_scales_with_multiplier(self):
        c = make_config("d5_body_g10", load_spike=(200, 7, 3.0), load_on_meas=1.0)
        s = g.generate(c, SEED); c0 = make_config("d5_body_g0", load_spike=(200, 7, 3.0), load_on_meas=1.0)
        s0 = g.generate(c0, SEED)
        k = 1; t = at(s, 204)
        r = s.load_meas_shift[:, t, k] / s0.load_meas_shift[:, t, k]
        np.testing.assert_allclose(r, s.body["mult"], atol=1e-9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
