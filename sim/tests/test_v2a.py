"""Rung A tests with hand-computed values. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_v2a.py"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tiers as T
import qaim_v2a as V
from config import make_config, DEV_SEEDS
import generator as g

P = 6
FLAT = {"sigma0": np.full(6, 1.0), "delta": np.zeros((6, P))}


class Fake:
    """Minimal stand-in for SimData: one person, 6 features, given readings per session and phase."""
    def __init__(self, y, phase):
        y = np.asarray(y, float)[None]; self.y = y
        n, t, k = y.shape; self.phase = np.asarray(phase)
        self.session_day = np.arange(t) * 3
        self.missing = np.isnan(y)
        self.arrival_day = np.broadcast_to(self.session_day[None, :, None], y.shape).astype(float).copy()


def sim_from(pre_vals, post_vals, n_feat=6):
    rows = [[v] * n_feat for v in pre_vals] + [[v] * n_feat for v in post_vals]
    phase = [0] * len(pre_vals) + [1] * len(post_vals)
    return Fake(rows, phase)


class TestRungA(unittest.TestCase):
    def test_anchor_hierarchical_sigma_and_z(self):
        s = sim_from([9, 11, 9, 11], [13])
        o = V.run_v2a(s, priors=FLAT, person_offsets=False)
        sig = np.sqrt((4 * 1.0 + 3 * (4 / 3)) / (4 + 3))                      # = sqrt(8/7)
        self.assertAlmostEqual(o["z_ref"][0, 4, 0], 3 / sig, places=4)
        self.assertAlmostEqual(o["z_phase"][0, 4, 0], 3 / sig, places=4)       # zero prior offsets
        self.assertTrue(np.isnan(o["z_ref"][0, :4]).all())                     # preflight not scored

    def test_prior_offset_and_person_shrinkage(self):
        pr = {"sigma0": np.ones(6), "delta": np.zeros((6, P))}; pr["delta"][:, 1] = 0.5
        s = sim_from([9, 11, 9, 11], [13, 13])
        o = V.run_v2a(s, priors=pr, kappa=10.0)
        sig = np.sqrt(8 / 7); z = 3 / sig
        self.assertAlmostEqual(o["z_phase"][0, 4, 0], z - 0.5, places=4)       # first in-phase reading: prior only
        d2 = (10 * 0.5 + 1 * z) / 11                                            # after one reading of z_ref = z
        self.assertAlmostEqual(o["z_phase"][0, 5, 0], z - d2, places=4)
        off = V.run_v2a(s, priors=pr, person_offsets=False)
        self.assertAlmostEqual(off["z_phase"][0, 5, 0], z - 0.5, places=4)

    def test_withhold_when_less_than_half_weight(self):
        s = sim_from([9, 11, 9, 11], [13])
        s.y[0, 4, 1:3] = np.nan; s.missing[0, 4, 1:3] = True                    # domain 0: 1 of 3 features
        o = V.run_v2a(s, priors=FLAT, person_offsets=False)
        self.assertTrue(np.isnan(o["z_ref"][0, 4, 0]) and o["withheld"][0, 4, 0])
        self.assertAlmostEqual(o["completeness"][0, 4, 0], 1 / 3, places=6)
        self.assertFalse(np.isnan(o["z_ref"][0, 4, 1]))

    def test_late_reading_is_missing_for_its_session(self):
        s = sim_from([9, 11, 9, 11], [13])
        s.arrival_day[0, 4, :] = s.session_day[4] + 2
        o = V.run_v2a(s, priors=FLAT, person_offsets=False)
        self.assertTrue(np.isnan(o["z_ref"][0, 4]).all())

    def test_maturity_cap(self):
        s = sim_from([9, 11, 9, 11], [13])                                      # 4 preflight readings < 8
        self.assertTrue((V.run_v2a(s, priors=FLAT)["cap"] == 1).all())
        s2 = sim_from([9, 11] * 5, [13])
        self.assertTrue((V.run_v2a(s2, priors=FLAT)["cap"] == 3).all())
        self.assertTrue((V.run_v2a(s, priors=FLAT, cap=False)["cap"] == 3).all())

    def test_causality(self):
        rng = np.random.default_rng(1)
        pre = list(10 + rng.normal(0, 1, 10)); post = list(10 + rng.normal(0, 1, 20))
        a = V.run_v2a(sim_from(pre, post), priors=FLAT)
        post2 = post[:12] + [x + 40 for x in post[12:]]
        b = V.run_v2a(sim_from(pre, post2), priors=FLAT)
        np.testing.assert_array_equal(a["z_phase"][0, :22], b["z_phase"][0, :22])

    def test_flag_freezes_offset_update_up_to_max(self):
        pr = {"sigma0": np.ones(6), "delta": np.zeros((6, P))}
        s = sim_from([9, 11] * 5, [13] * 8)
        flag = np.zeros((1, 18), bool); flag[0, 10:18] = True                    # 8 flagged sessions
        o = V.run_v2a(s, priors=pr, flag=flag, kappa=10.0)
        for t in range(10, 15):                                                  # first 5 flagged: update frozen
            self.assertAlmostEqual(o["z_phase"][0, t, 0], o["z_ref"][0, t, 0], places=6)
        self.assertLess(o["z_phase"][0, 16, 0], o["z_ref"][0, 16, 0] - 1e-3)     # updates resume after 5


class TestDualTiers(unittest.TestCase):
    def test_escalate_needs_both(self):
        bad = np.full((1, 8, 1), -1.5); ok = np.zeros((1, 8, 1))
        t, _ = T.tiers_dual_person(bad, ok, h=99, esc_level=1.0)
        self.assertEqual(int(t.max()), 2)                                         # one deviation: Monitor only
        t, _ = T.tiers_dual_person(bad, bad, h=99, esc_level=1.0)
        self.assertEqual(int(t.max()), 3)

    def test_cap_and_flag_bypass(self):
        bad = np.full((1, 8, 1), -1.5)
        cap = np.array([[1]])
        t, _ = T.tiers_dual_person(bad, bad, cap=cap, h=99, esc_level=1.0)
        self.assertEqual(int(t.max()), 1)                                         # Note only while immature
        flag = np.zeros((1, 8), bool); flag[0, 3] = True
        t, _ = T.tiers_dual_person(bad * 0, bad * 0, flag=flag, cap=cap)
        self.assertEqual(int(t[0, 3]), 3)

    def test_monitor_fires_on_either(self):
        a = np.zeros((1, 6, 1)); a[0, [1, 2], 0] = -2.5
        t, _ = T.tiers_dual_person(np.zeros((1, 6, 1)), a, h=99, esc_level=99)
        self.assertEqual(int(t[0, 2]), 2)


class TestOnGenerator(unittest.TestCase):
    def test_priors_use_only_dev_seeds_and_shapes(self):
        pr = V.load_priors(); self.assertEqual(pr["delta"].shape, (6, 6))
        s = g.generate(make_config("s1_benign"), DEV_SEEDS[0]); o = V.run_v2a(s)
        self.assertEqual(o["z_phase"].shape, s.x.shape)
        self.assertTrue(np.isnan(o["z_ref"][:, s.phase == 0]).all())
        self.assertTrue((o["cap"] == 3).all())

    def test_short_preflight_is_capped(self):
        s = g.generate(make_config("s6_short_preflight"), DEV_SEEDS[0]); o = V.run_v2a(s)
        self.assertTrue((o["cap"] == 1).all())


if __name__ == "__main__":
    unittest.main(verbosity=2)
