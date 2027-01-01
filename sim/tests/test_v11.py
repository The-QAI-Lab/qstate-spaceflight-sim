"""v1.1 and tier-rule tests with hand-computed values. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_v11.py"""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from qaim_v11 import score_stream_v11, run_v11
import tiers as T
from config import make_config, DEV_SEEDS
import generator as g

NAN = np.nan


def stream(vals, w=(1.0,), av=None, rev=None, **kw):
    f = np.array(vals, float).reshape(len(vals), -1)
    av = np.ones_like(f, bool) if av is None else np.asarray(av, bool).reshape(f.shape)
    rev = av if rev is None else np.asarray(rev, bool).reshape(f.shape)
    return score_stream_v11(f, av, rev, np.array(w, float), **kw)


class TestV11(unittest.TestCase):
    INIT = [9, 11, 9, 11]            # mean 10, sample sd = sqrt(4/3)
    SD0 = np.sqrt(4 / 3)

    def test_f5_no_score_before_n_init_and_immature_flag(self):
        o = stream(self.INIT + [13])
        self.assertTrue(np.isnan(o["zbar"][:4]).all())
        self.assertTrue(o["immature"][:4].all()); self.assertFalse(o["immature"][4])
        self.assertAlmostEqual(o["zbar"][4], 3 / self.SD0, places=5)

    def test_f4_f3_hand_computed_update(self):
        o = stream(self.INIT + [13, 10])
        mu1 = 10 + 0.2 * 3                                    # n=5 -> alpha=max(.1,.2); d=3 not clipped (< 3*sd0=3.46)
        var1 = 0.8 * (4 / 3) + 0.2 * 9
        self.assertAlmostEqual(o["zbar"][5], (10 - mu1) / np.sqrt(var1), places=5)

    def test_f3_clips_update_but_scores_raw(self):
        o = stream(self.INIT + [20, 10])
        self.assertAlmostEqual(o["zbar"][4], 10 / self.SD0, places=3)           # raw z recorded (eps adds ~1e-5)
        d_c = 3 * self.SD0; mu1 = 10 + 0.2 * d_c; var1 = 0.8 * (4 / 3) + 0.2 * d_c ** 2
        self.assertAlmostEqual(o["zbar"][5], (10 - mu1) / np.sqrt(var1), places=5)
        o2 = stream(self.INIT + [20, 10], toggles={"f3": False})                 # unclipped moves further
        self.assertNotAlmostEqual(o2["zbar"][5], o["zbar"][5], places=3)

    def test_f2_spread_floor(self):
        vals = self.INIT + [10] * 40 + [12]
        o = stream(vals)
        fl = stream(vals, toggles={"f2": False})
        # variance collapses toward 0 after many identical readings; floor keeps sigma >= 0.5 sd0
        self.assertLessEqual(abs(o["zbar"][-1]), 2.0 / (0.5 * self.SD0) + 1e-9)
        self.assertGreater(abs(fl["zbar"][-1]), abs(o["zbar"][-1]))

    def test_f1_withhold_and_renormalize(self):
        init = [[9, 9, 9], [11, 11, 11], [9, 9, 9], [11, 11, 11]]
        rows = init + [[13, NAN, NAN], [13, 13, NAN], [13, 13, 13]]
        av = ~np.isnan(np.array(rows, float))
        o = stream(rows, w=(1 / 3, 1 / 3, 1 / 3), av=av)
        z = 3 / self.SD0
        self.assertTrue(np.isnan(o["zbar"][4]) and o["withheld"][4])             # weight 1/3 < 0.5
        self.assertAlmostEqual(o["completeness"][4], 1 / 3, places=6)
        self.assertAlmostEqual(o["zbar"][5], z, delta=0.6)                        # two features: mean of their z
        self.assertFalse(np.isnan(o["zbar"][6]))
        off = stream(rows, w=(1 / 3, 1 / 3, 1 / 3), av=av, toggles={"f1": False})
        self.assertFalse(np.isnan(off["zbar"][4]))

    def test_f6_late_reading_only_in_revision(self):
        vals = self.INIT + [13]
        av = np.array([1, 1, 1, 1, 0], bool); rev = np.ones(5, bool)
        o = stream(vals, av=av, rev=rev)
        self.assertTrue(np.isnan(o["zbar"][4]))
        self.assertAlmostEqual(o["zbar_rev"][4], 3 / self.SD0, places=5)

    def test_causality(self):
        rng = np.random.default_rng(0); v = rng.normal(10, 1, 30)
        a = stream(list(v)); v2 = v.copy(); v2[20:] += 50; b = stream(list(v2))
        np.testing.assert_array_equal(a["zbar"][:20], b["zbar"][:20])

    def test_run_v11_shapes_and_nan_rule(self):
        s = g.generate(make_config("s4_sensor_loss"), DEV_SEEDS[0])
        r = run_v11(s)
        self.assertEqual(r["zbar"].shape, s.x.shape)
        self.assertTrue(r["withheld"].any())
        self.assertTrue(np.isnan(r["zbar"][r["withheld"]]).all())


class TestTiers(unittest.TestCase):
    def tiers(self, d, **kw):
        return T.tiers_stream(np.array(d, float), **kw)[0]

    def test_note_single_session_two_sided(self):
        t = self.tiers([0, 0, -2.5, 0, 0, 0, 2.5, 0])
        self.assertEqual(list(t), [0, 0, 1, 0, 0, 0, 1, 0])

    def test_monitor_two_of_last_three_adverse(self):
        t = self.tiers([0, -2.5, 0, -2.5, 0, 0, 0], h=99, esc_level=99)
        self.assertEqual(list(t), [0, 1, 0, 2, 0, 0, 0])

    def test_upward_never_monitor_or_escalate(self):
        t = self.tiers([3, 3, 3, 3, 3, 3, 3], h=99, esc_level=0.5)
        self.assertEqual(int(t.max()), 1)

    def test_cusum_crosses_h_and_pauses_on_nan(self):
        d = [-1.5, -1.5, -1.5, NAN, NAN, NAN]
        t, c = T.tiers_stream(np.array(d), h=2.0, esc_level=99)
        np.testing.assert_allclose(c, [1.0, 2.0, 3.0, 3.0, 3.0, 3.0])         # allowance .5; paused while NaN
        self.assertEqual(t[2], 2)

    def test_escalate_four_of_six(self):
        t = self.tiers([-1.2, 0, -1.2, 0, -1.2, -1.2, 0, 0], h=99, esc_level=1.0)
        self.assertEqual(list(t), [0, 0, 0, 0, 0, 3, 0, 0])

    def test_flag_is_safety_bypass(self):
        flag = np.array([0, 0, 1, 0], bool)
        t, _ = T.tiers_stream(np.zeros(4), flag=flag)
        self.assertEqual(list(t), [0, 0, 3, 0])

    def test_episodes_and_rate(self):
        tier = np.array([[0, 3, 3, 0, 3, 0], [0, 0, 0, 0, 0, 0]])
        self.assertEqual(list(T.episodes(tier)), [2, 0])
        day = np.arange(6) * 3
        self.assertAlmostEqual(T.per_person_month(tier, day), 2 / (2 * 6 * 3 / 30.0), places=9)

    def test_person_tier_is_max_over_domains(self):
        idx = np.zeros((1, 4, 2)); idx[0, 1, 1] = -2.5
        tier, retest = T.tiers_person(idx)
        self.assertEqual(int(tier[0, 1]), 1); self.assertFalse(retest.any())


if __name__ == "__main__":
    unittest.main(verbosity=2)
