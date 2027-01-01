"""Run ledger and seed-lock tests. Run: ~/.venvs/p06-sim/bin/python -I sim/tests/test_runlog.py"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import runlog as L
from config import SCENARIOS, CONFIRM_SEEDS, EVAL_SEEDS, DEV_SEEDS
import generator as g


class T(unittest.TestCase):
    def test_amendments_found(self):
        self.assertTrue(L.amendment_exists(13)); self.assertTrue(L.amendment_exists(5)); self.assertFalse(L.amendment_exists(999))

    def test_authorize_refuses(self):
        with self.assertRaises(SystemExit): L.authorize(999, "a perfectly long reason here", "eval")
        with self.assertRaises(SystemExit): L.authorize(13, "short", "eval")
        with self.assertRaises(SystemExit): L.authorize(None, "a perfectly long reason here", "eval")
        self.assertRegex(L.authorize(13, "a perfectly long reason here", "eval"), r"^R\d{3}$")

    def test_seed_blocks_disjoint_and_locked(self):
        self.assertFalse(set(DEV_SEEDS) & set(EVAL_SEEDS)); self.assertFalse(set(CONFIRM_SEEDS) & set(EVAL_SEEDS | set()) if False else set(CONFIRM_SEEDS) & set(EVAL_SEEDS))
        os.environ.pop("P06_CONFIRM_UNLOCK", None)
        with self.assertRaises(PermissionError): g.generate(SCENARIOS["s1_benign"], CONFIRM_SEEDS[0])

    def test_digest_is_stable_and_sensitive(self):
        h = L.code_hashes(); d = L.code_digest(h)
        self.assertEqual(d, L.code_digest(dict(h)))
        h2 = dict(h); k = next(iter(h2)); h2[k] = "0" * 64
        self.assertNotEqual(d, L.code_digest(h2))

    def test_ledger_has_backfilled_runs_in_order(self):
        import re
        ids = re.findall(r"^## (R\d{3})\b", open(L.LOG).read(), re.M)
        self.assertEqual(ids[:3], ["R001", "R002", "R003"])
        self.assertEqual(L.next_run_id(), f"R{len(ids)+1:03d}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
