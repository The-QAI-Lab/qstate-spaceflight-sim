"""Estimator registry and tier construction for the comparison. ALL OUTPUT IS SYNTHETIC.
Every estimator is mapped through the same shared tier rule (tiers.py, D15, Amendment 3); h and the Escalate level are
the calibrated parameters (Amendment 6). A reported illness flag is the same safety bypass for every estimator."""
import numpy as np
import tiers as T
from estimators import run_v1, run_frozen
from qaim_v11 import run_v11
import qaim_v2a, qaim_v2b, qaim_v2c

EST = ["v1.0a", "v1.0b", "v1.1", "E4", "E5", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]
HEADLINE, COMPARATOR = "v2C", "v1.1"


def run_estimator(name, sim, flag=None):
    """Returns {'kind': 'single'|'dual'|'rungc', 'inputs': ..., 'indices': {deviation: [N,T,D]}}."""
    if name in ("v1.0a", "v1.0b"):
        z = run_v1(sim, missing_rule="renorm" if name == "v1.0a" else "zero")["zbar"]
        return {"kind": "single", "z": z, "indices": {"adapt": z, "ref": z}}
    if name == "v1.1":
        z = run_v11(sim)["zbar"]
        return {"kind": "single", "z": z, "indices": {"adapt": z, "ref": z}}
    if name in ("E4", "E5"):
        z = run_frozen(sim, "persist" if name == "E4" else "phase_mean")["zbar"]
        return {"kind": "single", "z": z, "indices": {"ref": z}}
    if name == "v2A":
        o = qaim_v2a.run_v2a(sim, flag=flag)
        return {"kind": "dual", "o": o, "indices": {"ref": o["z_ref"], "phase": o["z_phase"]}}
    if name == "v2B":
        o = qaim_v2b.run_v2b(sim, flag=flag)
        return {"kind": "dual", "o": o, "indices": {"ref": o["z_ref"], "phase": o["z_phase"]}}
    if name.startswith("v2C"):
        tg = {"v2C": None, "v2C-noC3": {"c3": False}, "v2C-noC7": {"c7": False}}[name]
        o = qaim_v2c.run_v2c(sim, flag=flag, toggles=tg)
        return {"kind": "rungc", "o": o, "indices": {"ref": o["z_ref"], "phase": o["z_phase"]}}
    raise ValueError(name)


def tiers_for(run, flag, h, esc_level):
    kw = {"h": h, "esc_level": esc_level}
    if run["kind"] == "single":
        return T.tiers_person(run["z"], flag=flag, **kw)[0]
    o = run["o"]
    if run["kind"] == "dual":
        return T.tiers_dual_person(o["z_ref"], o["z_phase"], flag=flag, cap=o["cap"], **kw)[0]
    return T.tiers_dual_person(o["d_ref"], o["d_phase"], flag=flag, cap=None, monitor_flag=o["drift_cusum"] > h, **kw)[0]
