"""Score the crew-size family (Amendment 15). SYNTHETIC. Usage: python -I sim/analyze_crew.py runs/<id>   -> runs/<id>/results_crew.md
No pass/fail bar; paired v2C minus v1.1 differences (paired by scenario name and seed), 95% bootstrap intervals over those pairs."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import scoring as S

RUN = sys.argv[1]
R = json.load(open(os.path.join(RUN, "eval_records.json")))
H, C = "v2C", "v1.1"
BENIGN = ["s1_benign", "s6_short_preflight"]; EVENT = ["s3_transient_excursion"]; DECL = ["s2_hidden_decline", "a8_immature_baseline"]; FLAG = ["a7_illness_flag"]
ALL = BENIGN + EVENT + FLAG + DECL
SIZES = [4, 5, 6, 7]
L = []; w = L.append


REP = {"C4a", "C5a", "C6a", "C7a"}   # at gamma 0 the three crews of a size are bit-identical replicates (sex does not enter; verified), so one is kept


def sel(calib, est, base=None, size=None, gamma=0.0, crew=None):
    return [r for r in R if (gamma != 0.0 or r["crew"] in REP) and r["calib"] == calib and r["est"] == est and r["gamma"] == gamma and (base is None or r["base"] in (base if isinstance(base, list) else [base]))
            and (size is None or r["size"] == size) and (crew is None or r["crew"] == crew)]


def pair(calib, key, base, size=None, a=H, b=C, gamma=0.0, crew=None):
    A = {(r["scenario"], r["seed"]): r.get(key, np.nan) for r in sel(calib, a, base, size, gamma, crew)}
    B = {(r["scenario"], r["seed"]): r.get(key, np.nan) for r in sel(calib, b, base, size, gamma, crew)}
    ks = sorted(set(A) & set(B)); return [float(A[k]) - float(B[k]) for k in ks], [A[k] for k in ks], [B[k] for k in ks]


def m(x): x = np.asarray(x, float); return float(np.nanmean(x)) if x.size and np.isfinite(x).any() else float("nan")
def fmt(ps): return f"{ps['mean']:+.3f} [{ps['lo']:+.3f}, {ps['hi']:+.3f}]"
def det(calib, est, base, size=None, crew=None):
    rs = sel(calib, est, base, size, 0.0, crew); n = sum(r["n_decline"] for r in rs); k = sum(r["n_det_esc"] for r in rs)
    d = [r["delay_esc"] for r in rs if np.isfinite(r.get("delay_esc", np.nan))]
    return (k / n if n else float("nan")), (float(np.median(d)) if d else float("nan")), n


w("# Crew-size family results (confirmatory seeds 6000-6199) — SYNTHETIC; descriptive, no pass/fail bar\n")
w(f"Run folder `{RUN}`. 12 fixed mixed-sex crews (three each of 4, 5, 6, 7; at gamma 0 the three of a size are identical replicates, so tables use one per size), estimators and priors unchanged. 'frozen' = Amendment 13 Escalate levels (set at n = 8; the primary analysis, a test of transfer); 'bysize' = levels recalibrated per crew size on development seeds (secondary). Pairs are matched by scenario and seed; compositions are fixed, so between-composition spread is shown but not generalized.\n")
for calib, title in (("frozen", "PRIMARY: frozen calibration"), ("bysize", "SECONDARY: per-size recalibration")):
    w(f"\n## {title}\n")
    w("### A. False Escalates per person-month, benign scenarios (s1, s6), by crew size (target at calibration: 0.25)\n")
    w("| Size | v1.1 | v2C | paired diff v2C - v1.1 [95% CI] | v2A | v2B | E5 |\n|---|---|---|---|---|---|---|")
    for z in SIZES:
        d, a, b = pair(calib, "rate_esc", BENIGN, z); ps = S.paired_summary(d)
        w(f"| {z} | {m(b):.3f} | {m(a):.3f} | {fmt(ps)} | {m([r['rate_esc'] for r in sel(calib,'v2A',BENIGN,z)]):.3f} | {m([r['rate_esc'] for r in sel(calib,'v2B',BENIGN,z)]):.3f} | {m([r['rate_esc'] for r in sel(calib,'E5',BENIGN,z)]):.3f} |")
    w("\n### B. False Escalates, event and flagged scenarios (s3 excursion; a7 illness, flagged sessions excluded)\n")
    w("| Size | s3 v1.1 | s3 v2C | a7 v1.1 | a7 v2C |\n|---|---|---|---|---|")
    for z in SIZES:
        w(f"| {z} | {m([r['rate_esc'] for r in sel(calib,C,EVENT,z)]):.3f} | {m([r['rate_esc'] for r in sel(calib,H,EVENT,z)]):.3f} | {m([r.get('rate_esc_unflagged',np.nan) for r in sel(calib,C,FLAG,z)]):.3f} | {m([r.get('rate_esc_unflagged',np.nan) for r in sel(calib,H,FLAG,z)]):.3f} |")
    w("\n### C. Detection of true decline (Escalate; s2 and a8 pooled), by crew size\n")
    w("| Size | v1.1 detected | v2C detected | difference (points) | v1.1 median delay (d) | v2C median delay (d) | decliners |\n|---|---|---|---|---|---|---|")
    for z in SIZES:
        a = det(calib, H, DECL, z); b = det(calib, C, DECL, z)
        w(f"| {z} | {b[0]*100:.1f}% | {a[0]*100:.1f}% | {(a[0]-b[0])*100:+.1f} | {b[1]:.1f} | {a[1]:.1f} | {a[2]} |")
    w("\n### D. Tracking of the true baseline-relative deviation (corr_ref, all six scenarios), v2C vs v1.1\n")
    w("| Size | v1.1 | v2C | paired diff [95% CI] |\n|---|---|---|---|")
    for z in SIZES:
        d, a, b = pair(calib, "corr_ref", ALL, z); w(f"| {z} | {m(b):.3f} | {m(a):.3f} | {fmt(S.paired_summary(d))} |")
    w("\n### E. Monitor burden (episodes per person-month, all six scenarios)\n")
    w("| Size | v1.1 | v2C | paired diff [95% CI] |\n|---|---|---|---|")
    for z in SIZES:
        d, a, b = pair(calib, "rate_mon", ALL, z); w(f"| {z} | {m(b):.3f} | {m(a):.3f} | {fmt(S.paired_summary(d))} |")
    w("\n### F. Pre-stated expectation: is the v2C advantage smaller at 4-5 members than at 6-7?\n")
    w("| Measure (v2C minus v1.1) | sizes 4-5 | sizes 6-7 | smaller at 4-5? |\n|---|---|---|---|")
    for key, lab, higher_better in (("corr_ref", "tracking correlation", True), ("rate_esc", "false Escalates, benign (lower is better)", False)):
        base = ALL if key == "corr_ref" else BENIGN
        small = [x for z in (4, 5) for x in pair(calib, key, base, z)[0]]; big = [x for z in (6, 7) for x in pair(calib, key, base, z)[0]]
        s_, b_ = m(small), m(big); adv_small, adv_big = (s_, b_) if higher_better else (-s_, -b_)
        w(f"| {lab} | {s_:+.3f} | {b_:+.3f} | {'yes' if adv_small < adv_big else 'no'} |")
    a4 = [det(calib, H, DECL, z)[0] - det(calib, C, DECL, z)[0] for z in (4, 5)]; a6 = [det(calib, H, DECL, z)[0] - det(calib, C, DECL, z)[0] for z in (6, 7)]
    w(f"| detection rate | {m(a4)*100:+.1f} points | {m(a6)*100:+.1f} points | {'yes' if m(a4) < m(a6) else 'no'} |")

w("\n## G. Between-composition spread\n")
w("Not estimable in this design. At body-size sensitivity 0 the generator uses sex only to draw body size, which then has no effect, so the three crews of each size gave bit-identical simulations (checked on all 100,800 matched record groups). The 12 crews are therefore 4 distinct configurations, and tables A-F use one crew per size (200 seeds x scenarios each) rather than counting replicates three times. Composition can matter only through the gamma 0.5 variant (section H), where body draws differ by crew.\n")
w("\n## H. Body-size sensitivity (gamma 0.5 vs 0), frozen calibration, s1 and s2 (paired by crew and seed)\n")
w("| Estimator | measure | gamma 0.5 minus 0 [95% CI] |\n|---|---|---|")
for est in (C, H):
    for sc, key in (("s1_benign", "rate_esc"), ("s2_hidden_decline", "corr_ref")):
        a = {(r["crew"], r["seed"]): r.get(key, np.nan) for r in sel("frozen", est, sc, None, 0.5)}
        b = {(r["crew"], r["seed"]): r.get(key, np.nan) for r in sel("frozen", est, sc, None, 0.0)}
        ks = sorted(set(a) & set(b)); w(f"| {est} | {sc} {key} | {fmt(S.paired_summary([float(a[k]) - float(b[k]) for k in ks]))} |")
open(os.path.join(RUN, "results_crew.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
