"""S1 generator tests. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_generator.py
Known inputs must give known outputs; seeds must reproduce. All data are SYNTHETIC."""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config import SCENARIOS, make_config, DEV_SEEDS, EVAL_SEEDS, PHASE_DAYS
import generator as g

SEED = DEV_SEEDS[0]


class TestKernel(unittest.TestCase):
    def test_kernel_sums_to_one_and_identity(self):
        self.assertAlmostEqual(g.gamma_kernel(1.5).sum(), 1.0)
        k = g.gamma_kernel(0.0)
        self.assertEqual(k[0], 1.0)

    def test_impulse_response_equals_kernel(self):
        k = g.gamma_kernel(2.0, length=30)
        imp = np.zeros(60); imp[10] = 1.0
        out = g.lag(imp, k)
        np.testing.assert_allclose(out[10:40], k, atol=1e-12)
        self.assertEqual(out[:10].sum(), 0.0)           # causal: nothing before the impulse


class TestBasics(unittest.TestCase):
    def test_reproducible_and_seed_sensitive(self):
        c = SCENARIOS["s1_benign"]
        a, b, d = g.generate(c, SEED), g.generate(c, SEED), g.generate(c, SEED + 1)
        np.testing.assert_array_equal(a.x, b.x)
        np.testing.assert_array_equal(np.nan_to_num(a.y), np.nan_to_num(b.y))
        self.assertFalse(np.allclose(a.x, d.x))

    def test_shapes_and_flags(self):
        c = SCENARIOS["s1_benign"]; s = g.generate(c, SEED)
        N, T = c.n_crew, len(s.session_day)
        self.assertEqual(s.x.shape, (N, T, 2)); self.assertEqual(s.y.shape, (N, T, 6))
        self.assertTrue(s.truth["SYNTHETIC"])
        self.assertEqual(s.session_day[0], PHASE_DAYS[0] - c.n_pre_sessions * c.cadence_days)

    def test_exact_decomposition(self):
        s = g.generate(SCENARIOS["s2_hidden_decline"], SEED)
        tot = sum(s.x_parts[k] for k in ("base", "adapt", "drift", "event", "expl", "ar"))
        np.testing.assert_allclose(tot, s.x, atol=1e-9)
        np.testing.assert_allclose(s.expl_by_exposure.sum(-1), s.x_parts["expl"], atol=1e-9)

    def test_eval_seeds_locked(self):
        os.environ.pop("P06_EVAL_UNLOCK", None)
        with self.assertRaises(PermissionError):
            g.generate(SCENARIOS["s1_benign"], EVAL_SEEDS[0])

    def test_save_roundtrip(self):
        import tempfile, json
        s = g.generate(SCENARIOS["s1_benign"], SEED)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.npz"); s.save(p)
            z = np.load(p); np.testing.assert_array_equal(z["x"], s.x)
            with open(p + ".meta.json") as f:
                self.assertTrue(json.load(f)["SYNTHETIC"])


class TestPairing(unittest.TestCase):
    def test_same_seed_same_crew_across_scenarios(self):
        a = g.generate(SCENARIOS["s1_benign"], SEED); b = g.generate(SCENARIOS["s7_practice_only"], SEED)
        np.testing.assert_array_equal(a.x_parts["base"], b.x_parts["base"])
        np.testing.assert_array_equal(a.x_parts["ar"], b.x_parts["ar"])


class TestScenarios(unittest.TestCase):
    def test_s7_practice_only_no_true_change(self):
        s = g.generate(make_config("s7_practice_only", n_crew=40), SEED)
        for part in ("adapt", "drift", "expl"):
            self.assertEqual(float(np.abs(s.x_parts[part]).max()), 0.0)
        # readings of a practiced feature rise from first to last third; latent state does not
        a, b = slice(0, 5), slice(20, 30)       # practice saturates within ~25 sessions (tau=8)
        gain_y = np.nanmean(s.y[:, b, 1]) - np.nanmean(s.y[:, a, 1])
        gain_x = s.x[:, b, 0].mean() - s.x[:, a, 0].mean()
        self.assertGreater(gain_y, 3.0); self.assertLess(abs(gain_x), 1.5)

    def test_s8_load_changes_readings_not_state(self):
        on = g.generate(make_config("s8_load_spike", n_crew=6), SEED)
        off = g.generate(make_config("s8_load_spike", n_crew=6, load_on_meas=0.0), SEED)
        np.testing.assert_allclose(on.x, off.x)             # latent state identical (same seed)
        sel = (on.session_day >= 200) & (on.session_day < 210)
        diff = (on.y_clean - off.y_clean)[:, sel, 1].mean()
        self.assertLess(diff, -0.5)                         # readings drop during the spike
        self.assertEqual(float(np.abs((on.y_clean - off.y_clean)[:, :, 0]).max()), 0.0)  # threshold feature untouched

    def test_s3_excursion_explains_dip(self):
        s = g.generate(make_config("s3_transient_excursion", n_crew=10), SEED)
        sd = s.session_day; win = (sd >= 150) & (sd < 160); out = (sd < 140) | (sd > 175)
        co2 = s.expl_by_exposure[:, :, 0, 0]          # CO2 -> decision-capacity component only
        self.assertLess(co2[:, win].mean(), -0.5)
        self.assertLess(abs(co2[:, out].mean()), 0.2)

    def test_s9_longer_lag_delays_and_flattens(self):
        a = g.generate(make_config("s9_delayed_exposure", lag_scale=1.0, n_crew=6), SEED)
        b = g.generate(make_config("s9_delayed_exposure", lag_scale=3.0, n_crew=6), SEED)
        # same exposure series, so the lagged exposure peak should occur later with the longer lag
        pa = a.e_lagged_session[:, :, 0].mean(0).argmax(); pb = b.e_lagged_session[:, :, 0].mean(0).argmax()
        self.assertGreaterEqual(pb, pa)
        np.testing.assert_array_equal(a.e_daily, b.e_daily)

    def test_s2_decline_in_truth(self):
        s = g.generate(SCENARIOS["s2_hidden_decline"], SEED)
        self.assertEqual(s.truth["decline_start"], 110)
        late = (s.session_day > 200) & (s.session_day < g.LANDING)
        self.assertLess(s.x_parts["drift"][:, late, 0].mean(), -5.0)
        self.assertEqual(float(np.abs(s.x_parts["drift"][:, :, 1]).max()), 0.0)

    def test_s4_missingness_and_delay(self):
        s = g.generate(make_config("s4_sensor_loss", n_crew=30), SEED)
        base = g.generate(make_config("s1_benign", n_crew=30), SEED)
        self.assertGreater(s.missing[:, :, 3:].mean(), base.missing[:, :, 3:].mean() + 0.02)
        self.assertTrue((s.arrival_day[:, :, 3:] >= s.session_day[None, :, None]).all())
        self.assertGreater((s.arrival_day[:, :, 3:] - s.session_day[None, :, None]).mean(), 0.5)
        self.assertTrue((s.arrival_day[:, :, :3] == s.session_day[None, :, None]).all())

    def test_s4_informative_missingness_tracks_state(self):
        s = g.generate(make_config("s4_sensor_loss", n_crew=60, burst_rate=0.0, p_random=0.0,
                                   delay_mean=0.0, p_informative=0.15, informative_k=1.5), SEED)
        z = (s.x - s.x.mean(1, keepdims=True)) / s.x.std(1, keepdims=True)
        low = z[:, :, 0] < -0.5; high = z[:, :, 0] > 0.5
        self.assertGreater(s.missing[:, :, 0][low].mean(), s.missing[:, :, 0][high].mean() + 0.05)

    def test_s6_short_preflight(self):
        s = g.generate(SCENARIOS["s6_short_preflight"], SEED)
        self.assertEqual(int((s.session_day < g.LAUNCH).sum()), 4)

    def test_s10_noise_scales_with_se(self):
        s = g.generate(make_config("s10_threshold_noise", n_crew=60, p_random=0.0), SEED)
        se = s.se[:, :, 0].ravel()
        res = np.abs((s.y - s.y_clean)[:, :, 0].ravel())
        self.assertGreater(np.corrcoef(se, res)[0, 1], 0.2)
        self.assertTrue(np.isnan(s.se[:, :, 1]).all())       # only the threshold feature has an SE

    def test_missing_nan_matches_mask(self):
        s = g.generate(make_config("s4_sensor_loss"), SEED)
        np.testing.assert_array_equal(np.isnan(s.y), s.missing)


class TestAmendment1Scenarios(unittest.TestCase):
    """A4-A8 (approved 2026-12-16). Original ten must stay bit-identical."""

    def test_original_ten_bit_identical(self):
        import json, hashlib
        gold = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "golden_original10.json")))
        fields = ["x", "y", "y_clean", "missing", "se", "arrival_day", "e_daily", "e_lagged_session"]
        for key, want in gold.items():
            sc, seed = key.split("|")
            d = g.generate(make_config(sc), int(seed)); h = hashlib.sha256()
            for f in fields:
                h.update(f.encode()); h.update(np.ascontiguousarray(getattr(d, f)).tobytes())
            self.assertEqual(h.hexdigest(), want, key)

    def test_all_fifteen_classified_and_decomposition_exact(self):
        from config import SCENARIO_CLASS
        self.assertEqual(set(SCENARIO_CLASS), set(SCENARIOS))
        self.assertEqual(len(SCENARIOS), 15)
        for sc in SCENARIOS:
            s = g.generate(SCENARIOS[sc], SEED)
            tot = sum(s.x_parts[k] for k in ("base", "adapt", "drift", "event", "expl", "ar"))
            np.testing.assert_allclose(tot, s.x, atol=1e-9, err_msg=sc)

    def test_paired_crews_with_new_scenarios(self):
        a = g.generate(SCENARIOS["s1_benign"], SEED); b = g.generate(SCENARIOS["a7_illness_flag"], SEED)
        np.testing.assert_array_equal(a.x_parts["base"], b.x_parts["base"])
        np.testing.assert_array_equal(a.e_daily[:, :, 0], b.e_daily[:, :, 0])

    def test_a4_step_gain_persistent_and_positive(self):
        s = g.generate(SCENARIOS["a4_step_gain"], SEED)
        ev = s.x_parts["event"][:, :, 0]
        self.assertEqual(float(np.abs(ev[:, s.session_day < 130]).max()), 0.0)
        self.assertTrue(np.allclose(ev[:, s.session_day >= 130], 4.0))
        self.assertEqual(float(np.abs(s.x_parts["event"][:, :, 1]).max()), 0.0)
        self.assertEqual(float(np.abs(s.x_parts["drift"]).max()), 0.0)

    def test_a5_decline_then_plateau_held(self):
        s = g.generate(SCENARIOS["a5_decline_plateau"], SEED)
        d = s.x_parts["drift"][0, :, 0]; days = s.session_day
        at_end = d[days >= 170]
        self.assertTrue(np.allclose(at_end, at_end[0]))              # held flat through landing and after
        self.assertAlmostEqual(float(at_end[0]), -0.07 * (170 - 110), delta=0.07 * 3)
        self.assertEqual(float(np.abs(s.x_parts["drift"][:, :, 1]).max()), 0.0)

    def test_a6_spike_is_short_and_returns(self):
        s = g.generate(SCENARIOS["a6_pr_spike"], SEED)
        ev = s.x_parts["event"][0, :, 0]; days = s.session_day
        self.assertGreater(float(ev[(days >= 150) & (days < 153)].max()), 11.9)
        self.assertEqual(float(np.abs(ev[(days < 150) | (days >= 153)]).max()), 0.0)

    def test_a7_illness_hits_half_crew_and_sets_flag(self):
        c = SCENARIOS["a7_illness_flag"]; s = g.generate(c, SEED)
        ill = np.arange(c.n_crew) < c.n_crew // 2
        in_win = (s.session_day >= 140) & (s.session_day < 154)
        self.assertTrue(s.illness_flag[ill][:, in_win].all())
        self.assertFalse(s.illness_flag[~ill].any())
        self.assertFalse(s.illness_flag[:, ~in_win].any())
        ev = s.x_parts["event"]
        self.assertLess(float(ev[ill][:, in_win, :].mean()), -3.0)
        self.assertEqual(float(np.abs(ev[~ill]).max()), 0.0)
        late = s.session_day > 200
        self.assertLess(float(np.abs(ev[ill][:, late, :]).max()), 0.5)    # recovered

    def test_a8_short_onboarding_early_decline(self):
        s = g.generate(SCENARIOS["a8_immature_baseline"], SEED)
        self.assertEqual(int((s.session_day < g.LAUNCH).sum()), 3)
        self.assertEqual(s.truth["decline_start"], 75)
        self.assertLess(float(s.x_parts["drift"][:, s.session_day > 150, 0].mean()), -5.0)

    def test_flag_is_all_false_for_other_scenarios(self):
        for sc in ("s1_benign", "a4_step_gain", "a8_immature_baseline"):
            self.assertFalse(g.generate(SCENARIOS[sc], SEED).illness_flag.any())


if __name__ == "__main__":
    unittest.main(verbosity=2)
