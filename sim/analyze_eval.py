"""Score the evaluation records against the Amendment 5 criteria (v2C vs v1.1). SYNTHETIC. Writes results_eval.md."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from config import SCENARIO_CLASS, SCENARIOS, SENSITIVITY_SCENARIOS
import scoring as S

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = sys.argv[1] if len(sys.argv) > 1 else HERE            # a runs/<id> folder, or sim/ for the first run
R = json.load(open(os.path.join(RUN, "eval_records.json")))
H, C = "v2C", "v1.1"


def by(scen, est, key):
    d = {r["seed"]: r.get(key, np.nan) for r in R if r["scenario"] == scen and r["est"] == est}
    return d


def paired(scen, a, b, key):
    da, db = by(scen, a, key), by(scen, b, key)
    seeds = sorted(set(da) & set(db))
    return [float(da[s]) - float(db[s]) for s in seeds], [da[s] for s in seeds], [db[s] for s in seeds]


def mean(x):
    x = np.asarray(x, float); return float(np.nanmean(x)) if np.isfinite(x).any() else np.nan


L = []
w = L.append
w("# Evaluation results (seeds 5000-5199) — SYNTHETIC simulation, not evidence about real people\n")
w("Headline v2C vs comparator v1.1 (both at calibrated Escalate levels, h = 4.0); criteria are those of Amendment 5. Paired intervals are 95% bootstrap over seeds.\n")

fa = [s for s, c in SCENARIO_CLASS.items() if c in ("benign", "event_no_decline")]
dec = [s for s, c in SCENARIO_CLASS.items() if c == "decline"]
allsc = list(SCENARIOS)

for comp, label in ((C, "calibrated v1.1"), ("v1.1@placeholder", "v1.1 at uncalibrated placeholders (h 4.0, L 1.0)")):
    w(f"\n## Criterion 1 — Escalate false alerts per person-month, v2C vs {label}\n")
    w("| Scenario | Class | v2C | comparator | reduction | paired diff (v2C - comp) [95% CI] |\n|---|---|---|---|---|---|")
    ok = 0
    for s in fa:
        d, a, b = paired(s, H, comp, "rate_esc"); ps = S.paired_summary(d)
        ma, mb = mean(a), mean(b); red = 1 - ma / mb if mb > 0 else np.nan
        hit = (red >= 0.25) if np.isfinite(red) else False; ok += hit
        w(f"| {s} | {SCENARIO_CLASS[s]} | {ma:.3f} | {mb:.3f} | {red*100:.0f}% {'PASS' if hit else 'no'} | {ps['mean']:.3f} [{ps['lo']:.3f}, {ps['hi']:.3f}] |")
    w(f"\nScenarios with at least 25% lower: **{ok} of {len(fa)}** ({ok/len(fa)*100:.0f}%; need >= 60%) -> **{'MET' if ok/len(fa) >= 0.6 else 'NOT MET'}**")

w("\n## Criterion 2 — detection non-inferiority (decline scenarios, Escalate)\n")
w("| Scenario | v2C detected | v1.1 detected | rate diff (pts) | v2C median delay (d) | v1.1 median delay (d) | delay diff (d) |\n|---|---|---|---|---|---|---|")
tot = {H: [0, 0], C: [0, 0]}; dl = {H: [], C: []}
for s in dec:
    row = {}
    for e in (H, C):
        n = sum(r["n_decline"] for r in R if r["scenario"] == s and r["est"] == e)
        k = sum(r["n_det_esc"] for r in R if r["scenario"] == s and r["est"] == e)
        d = [r["delay_esc"] for r in R if r["scenario"] == s and r["est"] == e and np.isfinite(r["delay_esc"])]
        row[e] = (k, n, float(np.median(d)) if d else np.nan); tot[e][0] += k; tot[e][1] += n; dl[e] += d
    rd = (row[H][0] / row[H][1] - row[C][0] / row[C][1]) * 100
    w(f"| {s} | {row[H][0]}/{row[H][1]} ({row[H][0]/row[H][1]*100:.1f}%) | {row[C][0]}/{row[C][1]} ({row[C][0]/row[C][1]*100:.1f}%) | {rd:+.1f} | {row[H][2]:.1f} | {row[C][2]:.1f} | {row[H][2]-row[C][2]:+.1f} |")
rH, rC = tot[H][0] / tot[H][1], tot[C][0] / tot[C][1]
mH, mC = float(np.median(dl[H])), float(np.median(dl[C]))
c2 = (rH >= rC - 0.05) and (mH <= mC + 7)
w(f"\nPooled over decline scenarios: v2C {rH*100:.1f}% vs v1.1 {rC*100:.1f}% (difference {(rH-rC)*100:+.1f} points; must be >= -5); median delay {mH:.1f} vs {mC:.1f} days (difference {mH-mC:+.1f}; must be <= +7) -> **{'MET' if c2 else 'NOT MET'}**")

w("\n## Criterion 3 — matched-truth correlation (primary: baseline-relative index, `corr_ref`), v2C vs v1.1\n")
w("| Scenario | v2C | v1.1 | paired diff [95% CI] | higher |\n|---|---|---|---|---|")
ok = 0
for s in allsc:
    d, a, b = paired(s, H, C, "corr_ref"); ps = S.paired_summary(d); hit = ps["mean"] > 0; ok += hit
    w(f"| {s} | {mean(a):.3f} | {mean(b):.3f} | {ps['mean']:+.3f} [{ps['lo']:+.3f}, {ps['hi']:+.3f}] | {'yes' if hit else 'no'} |")
w(f"\nScenarios where v2C is higher: **{ok} of {len(allsc)}** ({ok/len(allsc)*100:.0f}%; need >= 60%) -> **{'MET' if ok/len(allsc) >= 0.6 else 'NOT MET'}**")

w("\n## Criterion 4 — Monitor burden (episodes per person-month), v2C vs v1.1\n")
w("| Scenario | v2C | v1.1 | paired diff [95% CI] |\n|---|---|---|---|")
sa = []; sb = []
for s in allsc:
    d, a, b = paired(s, H, C, "rate_mon"); ps = S.paired_summary(d); sa.append(mean(a)); sb.append(mean(b))
    w(f"| {s} | {mean(a):.3f} | {mean(b):.3f} | {ps['mean']:+.3f} [{ps['lo']:+.3f}, {ps['hi']:+.3f}] |")
c4 = mean(sa) <= mean(sb)
w(f"\nMean over the 15 scenarios: v2C {mean(sa):.3f} vs v1.1 {mean(sb):.3f} -> **{'MET' if c4 else 'NOT MET'}** (also see per-scenario rows)")

w("\n## Secondary — standardized RMSE vs the matched truth (reported, not a gate)\n")
w("| Scenario | v2C ref | v1.1 ref | change |\n|---|---|---|---|")
for s in allsc:
    a = mean([r.get("rmse_ref", np.nan) for r in R if r["scenario"] == s and r["est"] == H]); b = mean([r.get("rmse_ref", np.nan) for r in R if r["scenario"] == s and r["est"] == C])
    w(f"| {s} | {a:.3f} | {b:.3f} | {(a/b-1)*100:+.0f}% |")

w("\n## Ladder at the calibrated operating points (mean over scenarios in each class)\n")
w("| Estimator | benign Esc rate | event Esc rate | decline detected (Esc) | corr_ref (15 scen) | Monitor rate |\n|---|---|---|---|---|---|")
for e in ["v1.0a", "v1.0b", "v1.1", "E4", "E5", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]:
    ben = mean([mean(list(by(s, e, "rate_esc").values())) for s, c in SCENARIO_CLASS.items() if c == "benign"])
    ev = mean([mean(list(by(s, e, "rate_esc").values())) for s, c in SCENARIO_CLASS.items() if c == "event_no_decline"])
    n = sum(r["n_decline"] for r in R if r["est"] == e and r["scenario"] in dec); k = sum(r["n_det_esc"] for r in R if r["est"] == e and r["scenario"] in dec)
    cr = mean([mean(list(by(s, e, "corr_ref").values())) for s in allsc]); mo = mean([mean(list(by(s, e, "rate_mon").values())) for s in allsc])
    w(f"| {e} | {ben:.3f} | {ev:.3f} | {k/n*100:.1f}% | {cr:.3f} | {mo:.3f} |")

w("\n## Robustness family (not part of the bar; Amendment 12): v2C vs v1.1\n")
w("| Scenario | Esc rate v2C | Esc rate v1.1 | corr_ref v2C | corr_ref v1.1 |\n|---|---|---|---|---|")
for s in SENSITIVITY_SCENARIOS:
    w(f"| {s} | {mean(list(by(s,H,'rate_esc').values())):.3f} | {mean(list(by(s,C,'rate_esc').values())):.3f} | {mean(list(by(s,H,'corr_ref').values())):.3f} | {mean(list(by(s,C,'corr_ref').values())):.3f} |")
open(os.path.join(RUN, "results_eval.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
