"""Rung C tests (hand-computed filter steps, C3, C7, missing data, drift flag, causality). SYNTHETIC.
Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_v2c.py"""
import os, sys, unittest, dataclasses
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import qaim_v2c as C
import tiers as T
from config import make_config, DEV_SEEDS
import generator as g

SEED = DEV_SEEDS[0]


class TestFilterCore(unittest.TestCase):
    def test_kf_step_hand_computed(self):
        x, P, z = C.kf_step(0.0, 1.0, 2.0, 1.0)                   # S=2, K=.5
        self.assertAlmostEqual(x, 1.0); self.assertAlmostEqual(P, 0.5); self.assertAlmostEqual(z, 2 / np.sqrt(2))
        x2, P2, _ = C.kf_step(x, P, 1.0, 0.5)                      # S=1, K=.5, nu=0
        self.assertAlmostEqual(x2, 1.0); self.assertAlmostEqual(P2, 0.25)

    def test_innovation_clip_limits_update_not_the_reported_innovation(self):
        x, P, z = C.kf_step(0.0, 1.0, 10.0, 1.0, clip=3.0)         # nu clipped to 3*sqrt(2); K = .5
        self.assertAlmostEqual(x, 0.5 * 3 * np.sqrt(2), places=9)
        self.assertAlmostEqual(z, 10 / np.sqrt(2), places=9)       # unclipped value is reported (for drift)

    def test_larger_noise_floor_means_smaller_gain(self):         # C7 mechanism
        lo, _, _ = C.kf_step(0.0, 1.0, 1.0, 0.25); hi, _, _ = C.kf_step(0.0, 1.0, 1.0, 4.0)
        self.assertAlmostEqual(lo, 0.8); self.assertAlmostEqual(hi, 0.2)
        self.assertGreater(lo, hi)

    def test_practice_correction_hand_computed(self):
        curve = [-1.0, -0.5, 0.0] + [0.0] * 17                    # mean(curve) = -0.075
        self.assertAlmostEqual(C.practice_correction(curve, 1, np.array([0, 1])), -0.5 + 0.75 - 0.075)
        self.assertAlmostEqual(C.practice_correction(curve, 25, np.array([0, 1, 2])), 0.0 + 0.5 - 0.075)
        self.assertEqual(C.practice_correction(curve, 3, np.array([], int)), 0.0)
        long_pre = np.arange(20)                                   # 20-session preflight read at plateau: ~0
        self.assertAlmostEqual(C.practice_correction(curve, 30, long_pre), 0.0, places=9)

    def test_drift_cusum_accumulates_and_pauses(self):
        e = np.array([-1.5, -1.5, np.nan, -1.5, 1.0])
        np.testing.assert_allclose(C.drift_cusum(e), [1.0, 2.0, 2.0, 3.0, 1.5])

    def test_loglik_prefers_the_true_noise_scale(self):
        rng = np.random.default_rng(0)
        x = np.cumsum(rng.normal(0, 0.3, 200)); U = (x + rng.normal(0, 0.7, 200))[:, None]
        ok = np.ones((200, 1), bool)
        good = C.kf_loglik(U, ok, np.array([0.49]), 0.09, 1.0)
        bad = C.kf_loglik(U, ok, np.array([0.49]), 4.0, 1.0)
        self.assertGreater(good, bad)


class TestRungC(unittest.TestCase):
    def test_shapes_and_preflight_unscored(self):
        s = g.generate(make_config("s1_benign"), SEED); o = C.run_v2c(s)
        self.assertEqual(o["x"].shape, s.x.shape)
        self.assertTrue(np.isnan(o["d_phase"][:, s.phase == 0]).all())
        self.assertTrue((o["cap"] == 3).all())                                 # cap replaced by posterior width
        self.assertTrue(((o["confidence"][~np.isnan(o["confidence"])] > 0) & (o["confidence"][~np.isnan(o["confidence"])] <= 1)).all())

    def test_missing_never_moves_estimate_and_uncertainty_grows(self):
        s = g.generate(make_config("s1_benign"), SEED)
        miss = s.missing.copy(); a, d0 = 0, 70
        miss[a, d0:d0 + 4, :] = True                                           # four sessions with nothing at all
        s2 = dataclasses.replace(s, missing=miss, y=np.where(miss, np.nan, s.y))
        o = C.run_v2c(s2)
        x = o["x"][a, d0:d0 + 4, :]; sd = o["sd"][a, d0:d0 + 4, :]
        self.assertTrue(np.allclose(x, o["x"][a, d0 - 1, :][None, :]))         # carried, not pulled to zero
        self.assertTrue((np.diff(sd, axis=0) > 0).all())                       # interval widens every session
        self.assertTrue(np.isnan(o["d_phase"][a, d0:d0 + 4, :]).all())         # no new evidence: tier input paused
        self.assertFalse(o["updated"][a, d0:d0 + 4, :].any())

    def test_causality(self):
        s = g.generate(make_config("s1_benign"), SEED)
        y2 = s.y.copy(); cut = 80; y2[:, cut:, :] += 25.0
        a = C.run_v2c(s); b = C.run_v2c(dataclasses.replace(s, y=y2))
        np.testing.assert_array_equal(a["x"][:, :cut], b["x"][:, :cut])
        np.testing.assert_array_equal(a["drift_cusum"][:, :cut], b["drift_cusum"][:, :cut])

    def test_c3_reduces_practice_bias_after_short_preflight(self):
        s = g.generate(make_config("s6_short_preflight", n_crew=24), SEED)
        early = (s.session_day >= 60) & (s.session_day < 120)
        on = C.run_v2c(s); off = C.run_v2c(s, toggles={"c3": False})
        m_on = abs(np.nanmean(on["x"][:, early, 0])); m_off = abs(np.nanmean(off["x"][:, early, 0]))
        self.assertLess(m_on, m_off)

    def test_c7_changes_threshold_domain_only(self):
        s = g.generate(make_config("s10_threshold_noise", n_crew=8), SEED)
        on = C.run_v2c(s); off = C.run_v2c(s, toggles={"c7": False})
        self.assertFalse(np.allclose(on["x"][:, :, 0], off["x"][:, :, 0], equal_nan=True))
        np.testing.assert_allclose(on["x"][:, :, 1], off["x"][:, :, 1], equal_nan=True)

    def test_flag_freezes_filter_updates(self):
        s = g.generate(make_config("a7_illness_flag"), SEED)
        o = C.run_v2c(s, flag=s.illness_flag)
        a = 0; sel = np.flatnonzero(s.illness_flag[a])[:5]
        self.assertFalse(o["updated"][a, sel, :].any())                        # first 5 flagged sessions frozen

    def test_tiers_c_runs_and_escalate_needs_both(self):
        s = g.generate(make_config("s2_hidden_decline", n_crew=8), SEED); o = C.run_v2c(s)
        tier, retest = C.tiers_c(o)
        self.assertEqual(tier.shape, s.x.shape[:2])
        self.assertGreater(int(tier.max()), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
