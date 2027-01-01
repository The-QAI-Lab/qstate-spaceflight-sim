"""Scoring harness tests (hand-computed truths, correlations, detection, calibration guard). SYNTHETIC.
Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_scoring.py"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import scoring as S
import registry as R
import evaluate as E
import tiers as T
from config import make_config, DEV_SEEDS
import generator as g


class FakeSim:
    def __init__(self, x, parts, days, phase, flag=None):
        self.x = x; self.x_parts = parts; self.session_day = np.asarray(days); self.phase = np.asarray(phase)
        self.illness_flag = flag; self.seed = 0


def fake(T_=14):
    ar = np.array([1.0, -1.0] * (T_ // 2))[None, :, None]
    base = np.full((1, T_, 1), 10.0); adapt = np.full((1, T_, 1), -1.0); expl = np.full((1, T_, 1), 0.5)
    drift = np.zeros((1, T_, 1)); event = np.zeros((1, T_, 1))
    x = base + adapt + drift + event + expl + ar
    parts = {"base": base, "adapt": adapt, "drift": drift, "event": event, "expl": expl, "ar": ar}
    return FakeSim(x, parts, np.arange(T_) * 3, np.r_[np.zeros(4, int), np.ones(T_ - 4, int)]), ar


class TestTruths(unittest.TestCase):
    def test_hand_computed_truths(self):
        sim, ar = fake(); s = np.std(ar[0, :, 0], ddof=1)
        tr = S.truths(sim)
        np.testing.assert_allclose(tr["ref"][0, 5, 0], (sim.x[0, 5, 0] - 10.0) / s)
        np.testing.assert_allclose(tr["phase"][0, 5, 0], (ar[0, 5, 0] + 0.5 - 0.0 + (-1.0) - (-1.0)) / s)   # x-base-adapt = expl+ar
        np.testing.assert_allclose(tr["phase_adj"][0, 5, 0], ar[0, 5, 0] / s)
        lvl = sim.x[0, 2:12, 0].mean()                                                                        # t=12, W=10
        np.testing.assert_allclose(tr["adapt"][0, 12, 0], (sim.x[0, 12, 0] - lvl) / s)
        self.assertTrue(np.isnan(tr["adapt"][0, :3, 0]).all())

    def test_spread_is_sample_sd_of_ar(self):
        sim, ar = fake()
        self.assertAlmostEqual(float(S.spread(sim)[0, 0, 0]), float(np.std(ar, ddof=1)))


class TestMetrics(unittest.TestCase):
    def test_corr_and_scale(self):
        t = np.random.default_rng(0).normal(size=(2, 30, 2)); e = 2.0 * t
        self.assertAlmostEqual(S.pooled_corr(e, t), 1.0, places=9)
        self.assertAlmostEqual(S.within_person_corr(e, t), 1.0, places=9)
        b = S.scale_factor([e], [t]); self.assertAlmostEqual(b, 0.5, places=9)
        self.assertAlmostEqual(S.scaled_rmse(e, t, b), 0.0, places=9)
        self.assertTrue(np.isnan(S.pooled_corr(e[:, :4], t[:, :4])))                         # too few pairs

    def test_nan_pairs_dropped(self):
        t = np.arange(40.0).reshape(1, 40, 1); e = t.copy(); e[0, :10, 0] = np.nan
        self.assertAlmostEqual(S.pooled_corr(e, t), 1.0, places=9)

    def test_paired_summary(self):
        r = S.paired_summary([1.0, 1.0, 1.0, 1.0])
        self.assertEqual((r["mean"], r["lo"], r["hi"]), (1.0, 1.0, 1.0))
        r = S.paired_summary(np.r_[np.full(20, 2.0), np.full(20, -2.0)])
        self.assertLess(r["lo"], 0); self.assertGreater(r["hi"], 0)


class TestDetection(unittest.TestCase):
    def test_onset_delay_and_missed(self):
        sim, _ = fake(); drift = np.zeros((2, 14, 1)); drift[0, 6:, 0] = -4.0           # person 0 declines at session 6
        sim.x_parts = dict(sim.x_parts, drift=drift)
        np.testing.assert_array_equal(S.decline_onset(sim), [6, -1])
        tier = np.zeros((2, 14), int); tier[0, 9:] = 3; tier[0, 2] = 3                   # early false Escalate must not count
        n, nd, dl = S.detection(sim, tier, 3)
        self.assertEqual((n, nd), (1, 1)); self.assertEqual(dl, [9.0])                   # 3 sessions x 3 days
        tier[0, :] = 0; n, nd, dl = S.detection(sim, tier, 3)
        self.assertEqual((n, nd, dl), (1, 0, []))                                        # missed

    def test_episode_rate_counts_flight_only_and_masks_flag(self):
        sim, _ = fake(); sim.session_day = np.arange(14) * 3
        tier = np.zeros((1, 14), int); tier[0, 1:3] = 3; tier[0, 6:8] = 3; tier[0, 10:12] = 3
        r = S.episodes_rate(tier, sim, 3)                                                # preflight episode (0-3) excluded
        self.assertAlmostEqual(r, 2 / (10 * 3 / 30.0))
        mask = np.zeros((1, 14), bool); mask[0, 6:8] = True
        self.assertAlmostEqual(S.episodes_rate(tier, sim, 3, mask=mask), 1 / (10 * 3 / 30.0))


class TestPipeline(unittest.TestCase):
    def test_oracle_scores_perfectly_and_eval_seeds_locked(self):
        sim = g.generate(make_config("s1_benign"), DEV_SEEDS[0]); tr = S.truths(sim)
        self.assertAlmostEqual(S.pooled_corr(tr["phase"], tr["phase"]), 1.0, places=9)
        os.environ.pop("P06_EVAL_UNLOCK", None)
        with self.assertRaises(PermissionError):
            E.evaluate(["s1_benign"], [5000], ["v1.1"])
        with self.assertRaises(PermissionError):
            E.calibrate_scales(["s1_benign"], [5000], ["v1.1"])

    def test_registry_all_estimators_run_and_tier(self):
        sim = g.generate(make_config("s1_benign"), DEV_SEEDS[0]); tr = S.truths(sim)
        for est in R.EST:
            run = R.run_estimator(est, sim); tier = R.tiers_for(run, None, 4.0, 1.0)
            self.assertEqual(tier.shape, sim.x.shape[:2]); self.assertTrue(((tier >= 0) & (tier <= 3)).all(), est)
            for dev, idx in run["indices"].items():
                self.assertEqual(idx.shape, sim.x.shape)

    def test_evaluate_records_and_h_follows_parameters(self):
        rec = E.evaluate(["s2_hidden_decline"], [1000, 1001], ["v1.1", "v2C"])
        self.assertEqual(len(rec), 4)
        for r in rec:
            self.assertEqual(r["class"], "decline"); self.assertEqual(r["n_decline"], 8)
            self.assertIn("rate_esc", r)
        loose = E.evaluate(["s1_benign"], [1000], ["v2C"], params={"v2C": (50.0, 5.0)})[0]["rate_esc"]
        tight = E.evaluate(["s1_benign"], [1000], ["v2C"], params={"v2C": (0.5, 0.2)})[0]["rate_esc"]
        self.assertEqual(loose, 0.0); self.assertGreater(tight, loose)

    def test_a7_unflagged_rate_reported(self):
        rec = E.evaluate(["a7_illness_flag"], [1000], ["v1.1", "v2C"])
        for r in rec:
            self.assertIn("rate_esc_unflagged", r)
            self.assertLessEqual(r["rate_esc_unflagged"], r["rate_esc"] + 1e-12)

    def test_calibrate_scales_and_rmse(self):
        sc = E.calibrate_scales(["s1_benign"], [1000, 1001], ["v1.1", "v2B"])
        self.assertIn(("v2B", "phase"), sc); self.assertTrue(np.isfinite(list(sc.values())).all())
        rec = E.evaluate(["s1_benign"], [1002], ["v2B"], scales=sc)
        self.assertIn("rmse_phase", rec[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
