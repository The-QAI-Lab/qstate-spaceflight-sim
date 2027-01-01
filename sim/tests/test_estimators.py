"""S2 gate: v1.0 implementation checked against hand-computed values from the preprint's equations.
Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_estimators.py   (all data SYNTHETIC)"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import estimators as E
import generator as g
from config import SCENARIOS, make_config, DEV_SEEDS

SQ2 = np.sqrt(2.0)


def sig(x):
    return 1 / (1 + np.exp(-x))


class TestEquations(unittest.TestCase):
    def setUp(self):
        # two features, n_init=2, alpha=0.5, eps=0, equal weights summing to 1
        self.f = np.array([[10, 0], [12, 2], [14, 5], [13, np.nan], [13.5, 4.0]], float)
        self.av = ~np.isnan(self.f)
        self.f = np.nan_to_num(self.f)
        self.kw = dict(alpha=0.5, eps=0.0, n_init=2)
        self.w = [0.5, 0.5]

    def test_init_then_first_score(self):
        r = E.score_stream(self.f, self.av, self.w, **self.kw)
        self.assertTrue(np.isnan(r["zbar"][:2]).all())               # warm-up: no score
        z0, z1 = (14 - 11) / SQ2, (5 - 1) / SQ2                      # mu=[11,1], var=[2,2]
        self.assertAlmostEqual(r["zbar"][2], 0.5 * z0 + 0.5 * z1, places=9)
        self.assertAlmostEqual(r["S"][2], 100 * sig(0.5 * z0 + 0.5 * z1), places=9)
        self.assertEqual(r["C"][2], 1.0)

    def test_ewma_update_and_missing_rules(self):
        mu0 = 0.5 * 14 + 0.5 * 11; var0 = 0.5 * 9 + 0.5 * 2           # after t=2 update
        z0 = (13 - mu0) / np.sqrt(var0)                               # t=3, feature 1 missing
        ra = E.score_stream(self.f, self.av, self.w, missing_rule="renorm", **self.kw)
        rb = E.score_stream(self.f, self.av, self.w, missing_rule="zero", **self.kw)
        self.assertAlmostEqual(ra["zbar"][3], z0, places=9)           # E0a: drop and renormalize
        self.assertAlmostEqual(rb["zbar"][3], 0.5 * z0, places=9)     # E0b: missing counts as z = 0
        self.assertEqual(ra["C"][3], 0.5); self.assertEqual(rb["C"][3], 0.5)
        np.testing.assert_allclose(ra["mu"][4, 0], 0.5 * 13 + 0.5 * mu0)   # feature 0 updated at t=3
        self.assertEqual(ra["mu"][4, 1], ra["mu"][3, 1] * 0 + (0.5 * 5 + 0.5 * 1))  # feature 1 NOT updated at t=3

    def test_missing_reads_toward_normal_under_zero_rule(self):
        # F4: a depressed feature that goes missing moves S toward 50 under E0b but not under E0a
        f = np.array([[10, 10], [10.5, 9.5], [9.5, 10.5], [10, 10], [4, 4], [4, np.nan]], float)
        av = ~np.isnan(f); f = np.nan_to_num(f)
        kw = dict(alpha=0.0, eps=1e-6, n_init=4)
        ra = E.score_stream(f, av, [0.5, 0.5], missing_rule="renorm", **kw)
        rb = E.score_stream(f, av, [0.5, 0.5], missing_rule="zero", **kw)
        self.assertGreater(rb["S"][5], ra["S"][5])                    # E0b is pulled up toward 50
        self.assertLess(ra["S"][5], 1.0)                              # E0a stays at the deep deficit

    def test_scores_in_0_100_and_confidence_bounds(self):
        s = g.generate(SCENARIOS["s4_sensor_loss"], DEV_SEEDS[0])
        for rule in ("renorm", "zero"):
            r = E.run_v1(s, missing_rule=rule)
            ok = ~np.isnan(r["S"])
            self.assertTrue(((r["S"][ok] >= 0) & (r["S"][ok] <= 100)).all())
            self.assertTrue(((r["C"] >= 0) & (r["C"] <= 1)).all())


class TestBaselinesOnGenerator(unittest.TestCase):
    def test_causality_no_future_leak(self):
        s = g.generate(SCENARIOS["s1_benign"], DEV_SEEDS[0])
        full = E.run_v1(s)
        s2 = g.generate(SCENARIOS["s1_benign"], DEV_SEEDS[0])
        s2.y[:, 60:, :] = 999.0                                       # corrupt the future
        part = E.run_v1(s2)
        np.testing.assert_allclose(full["S"][:, :60], part["S"][:, :60], equal_nan=True)
        for kind in ("persist", "phase_mean"):
            a = E.run_frozen(s, kind); b = E.run_frozen(s2, kind)
            t0 = int(np.flatnonzero(s.phase > 0)[0])                  # frozen ref uses preflight only
            np.testing.assert_allclose(a["zbar"][:, :60], b["zbar"][:, :60], equal_nan=True)

    def test_frozen_reference_preflight_is_nan(self):
        s = g.generate(SCENARIOS["s1_benign"], DEV_SEEDS[0])
        r = E.run_frozen(s, "persist")
        self.assertTrue(np.isnan(r["zbar"][:, s.phase == 0]).all())

    def test_delayed_readings_unavailable_same_session(self):
        s = g.generate(make_config("s4_sensor_loss", delay_mean=5.0, burst_rate=0.0, p_informative=0.0),
                       DEV_SEEDS[0])
        av = E.available(s)
        late = (s.arrival_day > s.session_day[None, :, None]) & ~s.missing
        self.assertTrue(late.any()); self.assertFalse(av[late].any())

    def test_proxy_alert(self):
        self.assertTrue(E.proxy_alert(np.nan, 1.0))
        self.assertTrue(E.proxy_alert(80.0, 0.3))                     # low confidence -> Retest
        self.assertTrue(E.proxy_alert(35.0, 1.0)); self.assertFalse(E.proxy_alert(60.0, 1.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
