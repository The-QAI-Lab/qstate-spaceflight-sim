"""Writes golden hashes of the ORIGINAL ten scenarios (run once, before A4-A8 were added)."""
import sys, os, json, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from config import make_config
from generator import generate
ORIG = ["s1_benign","s2_hidden_decline","s3_transient_excursion","s4_sensor_loss","s5_misspecified_effect",
        "s6_short_preflight","s7_practice_only","s8_load_spike","s9_delayed_exposure","s10_threshold_noise"]
FIELDS = ["x","y","y_clean","missing","se","arrival_day","e_daily","e_lagged_session"]
out = {}
for sc in ORIG:
    for seed in (1000, 1001):
        d = generate(make_config(sc), seed)
        h = hashlib.sha256()
        for f in FIELDS:
            a = np.ascontiguousarray(getattr(d, f)); h.update(f.encode()); h.update(a.tobytes())
        out[f"{sc}|{seed}"] = h.hexdigest()
json.dump(out, open(os.path.join(os.path.dirname(__file__), "golden_original10.json"), "w"), indent=1)
print(len(out), "hashes written")
