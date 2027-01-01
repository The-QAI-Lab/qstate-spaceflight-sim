"""Summarize the Amendment 16 diagnosis (exploratory, development seeds). Usage: python -I sim/analyze_diagnosis.py runs/<id>"""
import sys, os, json
import numpy as np
RUN = sys.argv[1]; D = json.load(open(os.path.join(RUN, "diagnosis_curves.json")))
G = D["grid"]; C = D["curves"]; cls = D["classes"]
ESTS = ["v1.1", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]
BEN = [s for s in C if cls[s] == "benign"]; EVT = [s for s in C if cls[s] == "event_no_decline"]; DEC = [s for s in C if cls[s] == "decline"]
L = []; w = L.append
def pooled(e, scs, key="rate_esc"): return np.mean([C[s][e][key] for s in scs], axis=0)
def det(e):
    n = np.sum([C[s][e]["n_decl"] for s in DEC], axis=0); k = np.sum([C[s][e]["n_det"] for s in DEC], axis=0); return k / np.maximum(n, 1)
def delay(e): return np.nanmedian([C[s][e]["median_delay"] for s in DEC], axis=0)
def pick(e, b):
    r = pooled(e, BEN); ok = [i for i in range(len(G)) if r[i] <= b]; return ok[0] if ok else None
w("# Diagnosis of the false-Escalate result (Amendment 16) — EXPLORATORY, development seeds 1000-1049, SYNTHETIC\n")
w(f"Run `{RUN}`. Grid of Escalate levels L {G[0]}-{G[-1]} (extends below the 0.25 floor of Amendment 13); h = 4.0; a7 excluded. Benign scenarios: {', '.join(BEN)}. Decline: {', '.join(DEC)}. 50 seeds per scenario. Nothing here changes a reported result.\n")
w("## 1. Matched false-alarm budgets (pooled benign false Escalates per person-month): detection and delay at the smallest L that meets each budget\n")
w("| Budget | Estimator | L | achieved rate | decline detected | median delay (d) |\n|---|---|---|---|---|---|")
for b in (0.05, 0.10, 0.15, 0.20, 0.25):
    for e in ESTS:
        i = pick(e, b)
        w(f"| {b:.2f} | {e} | " + (f"{G[i]:.2f} | {pooled(e,BEN)[i]:.3f} | {det(e)[i]*100:.1f}% | {delay(e)[i]:.1f} |" if i is not None else "not reached on the grid | | | |"))
w("\n## 2. Behavior at fixed L (index units differ between estimators, so this is shown for orientation only)\n")
w("| L | v1.1 benign rate | v2C benign rate | v1.1 detection | v2C detection |\n|---|---|---|---|---|")
for Lv in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
    i = G.index(Lv); w(f"| {Lv} | {pooled('v1.1',BEN)[i]:.3f} | {pooled('v2C',BEN)[i]:.3f} | {det('v1.1')[i]*100:.1f}% | {det('v2C')[i]*100:.1f}% |")
w("\n## 3. Per-scenario false Escalates at the level that meets the 0.25 budget (v2C vs v1.1)\n")
i1, i2 = pick("v1.1", .25), pick("v2C", .25)
w(f"v1.1: L = {G[i1]:.2f}; v2C: L = {G[i2]:.2f} (pooled benign rates {pooled('v1.1',BEN)[i1]:.3f} and {pooled('v2C',BEN)[i2]:.3f}).\n")
w("| Scenario | class | v1.1 | v2C | v2C / v1.1 |\n|---|---|---|---|---|")
red = 0; nn = 0
for s in BEN + EVT:
    a, b = C[s]["v1.1"]["rate_esc"][i1], C[s]["v2C"]["rate_esc"][i2]; nn += 1; red += (b <= 0.75 * a)
    w(f"| {s} | {cls[s]} | {a:.3f} | {b:.3f} | {b/a if a>0 else float('nan'):.2f} |")
w(f"\nScenarios where v2C is at least 25% lower than v1.1: {red} of {nn} (development seeds, descriptive; criterion 1 needs at least 60% of the no-decline scenarios).\n")
w("Spread across benign scenarios (max/min of per-scenario rate): " + ", ".join(f"{e} {max(C[s][e]['rate_esc'][pick(e,.25)] for s in BEN)/max(1e-9,min(C[s][e]['rate_esc'][pick(e,.25)] for s in BEN)):.1f}x" for e in ("v1.1","v2C") if pick(e,.25) is not None) + "\n")
w("## 4. Persistence of false Escalate episodes at the 0.25 budget (benign scenarios)\n")
w("| Estimator | L | episodes | sessions in Escalate per episode |\n|---|---|---|---|")
for e in ESTS:
    i = pick(e, .25)
    if i is None: continue
    ep = sum(C[s][e]["episodes"][i] for s in BEN); se = sum(C[s][e]["sessions_in_esc"][i] for s in BEN)
    w(f"| {e} | {G[i]:.2f} | {int(ep)} | {se/max(ep,1):.2f} |")
w("\n## 5. Reading (filled in by the author after reading sections 1-4)\n")
open(os.path.join(RUN, "diagnosis.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
