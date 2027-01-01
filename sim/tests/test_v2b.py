"""Rung B tests. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_v2b.py"""
import os, sys, unittest, dataclasses
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import qaim_v2a as A
import qaim_v2b as B
from config import make_config, DEV_SEEDS
import generator as g

SEED = DEV_SEEDS[0]


class Fake:
    def __init__(self, e_daily, session_day, phase):
        self.e_daily = e_daily; self.session_day = np.asarray(session_day); self.phase = np.asarray(phase)


class TestFeatures(unittest.TestCase):
    def test_lag_filter_impulse_and_baseline_subtraction(self):
        e = np.zeros((1, 40, 5)); e[0, 20, 0] = 1.0
        s = Fake(e, np.arange(10, 40), np.r_[np.zeros(10, int), np.ones(20, int)])
        gf = B.exposure_features(s, c5=True)
        lam = 0.5 ** 0.5
        self.assertAlmostEqual(gf[0, 10, 0], (1 - lam) * lam ** 0, places=9)        # day 20, preflight mean subtracted
        self.assertAlmostEqual(gf[0, 12, 0], (1 - lam) * lam ** 2, places=9)
        self.assertEqual(float(gf[0, 5, 0]), 0.0)                                   # before the impulse
        g0 = B.exposure_features(s, c5=False)
        self.assertAlmostEqual(g0[0, 10, 0], 1.0, places=9)                         # no lag: current value

    def test_launch_baseline_uses_only_preflight(self):
        e = np.zeros((1, 40, 5)); e[0, :20, 1] = 2.0; e[0, 20:, 1] = 5.0
        s = Fake(e, np.arange(10, 40), np.r_[np.zeros(10, int), np.ones(20, int)])
        gf = B.exposure_features(s, c5=False)
        self.assertAlmostEqual(gf[0, 15, 1], 5.0 - 2.0, places=9)   # day 25; reference = preflight days only


class TestRungB(unittest.TestCase):
    def test_b_off_equals_rung_a(self):
        s = g.generate(make_config("s1_benign"), SEED)
        a = A.run_v2a(s); b = B.run_v2b(s, toggles={"b": False})
        np.testing.assert_allclose(a["z_phase"], b["z_phase"], atol=1e-12, equal_nan=True)
        np.testing.assert_allclose(a["z_ref"], b["z_ref"], atol=1e-12, equal_nan=True)

    def test_causality(self):
        s = g.generate(make_config("s1_benign"), SEED)
        y2 = s.y.copy(); cut = 80; y2[:, cut:, :] += 25.0
        s2 = dataclasses.replace(s, y=y2)
        a = B.run_v2b(s); b = B.run_v2b(s2)
        np.testing.assert_array_equal(a["z_phase"][:, :cut], b["z_phase"][:, :cut])
        np.testing.assert_array_equal(a["explained"][:, :cut], b["explained"][:, :cut])

    def test_zero_beta_at_first_flight_session(self):
        s = g.generate(make_config("s1_benign"), SEED); o = B.run_v2b(s)
        first = int(np.flatnonzero(s.phase > 0)[0])
        self.assertEqual(float(np.abs(o["beta"][first]).max()), 0.0)             # nothing learned before launch data
        self.assertEqual(float(np.abs(o["beta"][first + 25]).max()) > 0, True)

    def test_load_is_explained_not_capacity_when_c1_on(self):
        s = g.generate(make_config("s8_load_spike", n_crew=24), SEED)
        win = (s.session_day >= 200) & (s.session_day < 212)
        on = B.run_v2b(s); off = B.run_v2b(s, toggles={"c1": False})
        zr = np.nanmean(on["z_ref"][:, win, 0]); zon = np.nanmean(on["z_phase"][:, win, 0]); zoff = np.nanmean(off["z_phase"][:, win, 0])
        self.assertLess(zr, -0.3)                                                  # the spike shows in the raw reading
        self.assertGreater(zon, zoff + 0.1)                                        # with C1, less of it is called a state drop
        self.assertLess(float(np.nanmean(on["explained_load"][:, win, 0])), -0.05)  # and it is reported as load
        self.assertEqual(float(np.nanmax(np.abs(off["explained_load"]))), 0.0)

    def test_learned_signs_match_generator_in_benign(self):
        s = g.generate(make_config("s1_benign", n_crew=24), SEED); o = B.run_v2b(s)
        last = int(np.flatnonzero(s.phase > 0)[-1]); b = o["beta"][last]
        self.assertLess(b[0:3, 0].mean(), -0.05)                                   # CO2 lowers domain-0 features
        self.assertLess(b[:, 1].mean(), -0.05)                                     # sleep deficit lowers readings
        self.assertLess(abs(b[3:, 0].mean()), 0.1)                                 # no CO2 effect on domain 1 (generator)
        self.assertEqual(float(np.abs(b[:, 3]).max()), 0.0)                        # dose not fitted by default

    def test_first_ever_excursion_is_not_explained(self):
        """s3 has no CO2 variation before the forced window, so a zero-mean prior cannot explain it. A limit."""
        s = g.generate(make_config("s3_transient_excursion", n_crew=24), SEED); o = B.run_v2b(s)
        first_co2 = int(np.flatnonzero(s.session_day >= 150)[0])
        self.assertGreater(o["beta"][first_co2 - 1][0:3, 0].mean(), -0.05)    # the true negative effect is not learned yet

    def test_hidden_decline_not_absorbed_as_dose(self):
        s = g.generate(make_config("s2_hidden_decline", n_crew=24), SEED)
        late = (s.session_day >= 200) & (s.session_day < 240)
        a = A.run_v2a(s); b = B.run_v2b(s)
        self.assertLess(np.nanmean(b["z_phase"][:, late, 0]), np.nanmean(a["z_phase"][:, late, 0]) + 0.35)

    def test_priors_have_exposure_stats_from_dev_seeds(self):
        pr = A.load_priors()
        for k in ("g_mean_c5", "g_sd_c5", "g_mean_lag0", "g_sd_lag0"):
            self.assertIn(k, pr)
        self.assertEqual(pr["g_mean_c5"].shape, (5, 6))


if __name__ == "__main__":
    unittest.main(verbosity=2)
