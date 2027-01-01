"""Amendment 17: Amendment 16 matched-budget diagnosis with the frozen reference E4 added. Development seeds only. SYNTHETIC.
Run: python -I sim/diagnose_e4.py --amendment 17 --reason "..."  -> runs/<id>/diagnosis_curves.json, e4_matched_budget.md"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import get_context
from config import SCENARIOS, SCENARIO_CLASS, DEV_SEEDS, make_config
import runlog
import diagnose_fa as F

HERE = os.path.dirname(os.path.abspath(__file__))
ESTS = F.ESTS + ["E4"]
BUDGETS = (0.05, 0.10, 0.15, 0.20, 0.25)


def task(a):
    scen, sd = a
    import registry as R, scoring as S
    from generator import generate
    assert sd in DEV_SEEDS
    sim = generate(make_config(scen), sd); flag = sim.illness_flag if sim.illness_flag.any() else None
    out = {}
    for e in ESTS:
        run = R.run_estimator(e, sim, flag); rows = []
        for L in F.GRID:
            tier = R.tiers_for(run, flag, F.H, L)
            n, nd, dl = S.detection(sim, tier, 3); tot, ne = F.mean_run_len(tier)
            rows.append([S.episodes_rate(tier, sim, 3), n, nd, float(np.median(dl)) if dl else float("nan"), tot, ne])
        out[e] = rows
    return scen, out


def summarize(res, rid):
    C, cls = res["curves"], res["classes"]
    grp = {k: [s for s in C if cls[s] == k] for k in ("benign", "event_no_decline", "decline")}
    pooled = lambda e, scs: np.mean([C[s][e]["rate_esc"] for s in scs], axis=0)
    det = lambda e, scs: np.sum([C[s][e]["n_det"] for s in scs], axis=0) / np.sum([C[s][e]["n_decl"] for s in scs], axis=0)
    delay = lambda e: np.nanmedian([C[s][e]["median_delay"] for s in grp["decline"]], axis=0)

    def at(e, b, y):
        x = pooled(e, grp["benign"])
        if not (x.min() <= b <= x.max()):
            return None
        o = np.argsort(x, kind="stable")
        return float(np.interp(b, x[o], np.asarray(y)[o]))

    L = ["# E4 at matched false-alarm budgets (Amendment 17) — EXPLORATORY, development seeds 1000-1049, SYNTHETIC\n",
         f"Run `runs/{rid}`. Values are interpolated at each pooled benign false-Escalate budget. v2.0 priors were fitted on these seeds.\n",
         "| Budget | Estimator | decline detected | median delay (d) | event-scenario false Esc | " + " | ".join(grp["decline"]) + " |",
         "|---|---|---|---|---|" + "---|" * len(grp["decline"])]
    for b in BUDGETS:
        for e in ("v1.1", "E4", "v2C"):
            d = at(e, b, det(e, grp["decline"]))
            if d is None:
                L.append(f"| {b:.2f} | {e} | budget not reached on the grid |"); continue
            L.append(f"| {b:.2f} | {e} | {100*d:.1f}% | {at(e,b,delay(e)):.1f} | {at(e,b,pooled(e,grp['event_no_decline'])):.3f} | "
                     + " | ".join(f"{100*at(e,b,det(e,[s])):.0f}%" for s in grp["decline"]) + " |")
    gaps = {b: (at("v2C", b, det("v2C", grp["decline"])), at("E4", b, det("E4", grp["decline"]))) for b in (0.05, 0.10)}
    if any(a is None or c is None for a, c in gaps.values()):
        verdict = "Reading rule cannot be applied: a budget was not reached on the grid."
    else:
        g = {b: 100 * (a - c) for b, (a, c) in gaps.items()}
        verdict = (f"v2C minus E4 detection: {g[0.05]:+.1f} points at 0.05, {g[0.10]:+.1f} at 0.10. "
                   + ("v2C is clearly ahead by the Amendment 17 rule." if min(g.values()) >= 10 else "Not clearly separable by the Amendment 17 rule."))
    L.append("\n## Reading rule\n\n" + verdict)
    return "\n".join(L) + "\n"


def main(a):
    rid = runlog.authorize(a.amendment, a.reason, "diagnose_e4")
    d = os.path.join(HERE, "runs", rid); os.makedirs(d, exist_ok=False); code0 = runlog.code_hashes()
    scen = [s for s in SCENARIOS if s != "a7_illness_flag"]
    tasks = [(s, sd) for s in scen for sd in DEV_SEEDS]; acc = {}
    with get_context("spawn").Pool(7) as p:
        for s, out in p.imap(task, tasks, chunksize=2):
            for e, rows in out.items(): acc.setdefault((s, e), []).append(rows)
    res = {"grid": F.GRID, "h_fixed": F.H, "seeds": [DEV_SEEDS[0], DEV_SEEDS[-1]], "classes": {s: SCENARIO_CLASS[s] for s in scen}, "curves": {}}
    for (s, e), lst in acc.items():
        A = np.array(lst, float)
        res["curves"].setdefault(s, {})[e] = {"rate_esc": A[:, :, 0].mean(0).tolist(), "n_decl": A[:, :, 1].sum(0).tolist(),
            "n_det": A[:, :, 2].sum(0).tolist(), "median_delay": np.nanmedian(A[:, :, 3], axis=0).tolist(),
            "sessions_in_esc": A[:, :, 4].sum(0).tolist(), "episodes": A[:, :, 5].sum(0).tolist()}
    out = os.path.join(d, "diagnosis_curves.json"); json.dump(res, open(out, "w"), sort_keys=True)
    rep = os.path.join(d, "e4_matched_budget.md"); open(rep, "w").write(summarize(res, rid))
    if runlog.code_hashes() != code0: raise SystemExit("Code changed during the run; entry not written.")
    runlog.append_entry(rid, "diagnose_e4", a.amendment, a.reason, "development 1000-1049", "diagnosis curves and E4 table written",
                        {f"runs/{rid}/diagnosis_curves.json": runlog.sha(out), f"runs/{rid}/e4_matched_budget.md": runlog.sha(rep)},
                        notes="Exploratory; no result changed.", exploratory=True, code=code0)
    print("ledger entry", rid)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--amendment", type=int, required=True); ap.add_argument("--reason", required=True)
    main(ap.parse_args())
