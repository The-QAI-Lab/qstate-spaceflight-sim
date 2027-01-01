"""Draws the three preprint figures as SVG (standard library only) from saved results. SYNTHETIC data.
Run from the P06 folder: python3 figures/make_figures.py"""
import json, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INK, MUTED, GRID, BLUE, ORANGE, GREY = "#1a1a1a", "#666666", "#dddddd", "#2a78d6", "#d9581e", "#8a8a8a"

def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Helvetica, Arial, sans-serif">'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>{"".join(body)}</svg>')

def text(x, y, s, size=12, fill=INK, anchor="start", bold=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""}>{s}</text>'

def rect(x, y, w, h, fill, stroke="none"):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}"/>'

def line(x1, y1, x2, y2, stroke=GRID, width=1, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{width}" stroke-dasharray="{dash}"/>'

def save(name, s):
    open(os.path.join(P, "figures", name), "w").write(s)

# Figure 1: mission timeline and study pipeline
b = [text(20, 28, "Figure 1. Simulated mission and study design", 15, bold=True), text(20, 56, "Simulated mission phases (days; assumptions, not mission facts)", 12, MUTED)]
phases = [("pre-flight", 60), ("early", 30), ("mid", 90), ("late", 60), ("early post", 30), ("late post", 60)]
x, sc = 20, 760 / 330
for i, (n, d) in enumerate(phases):
    b += [rect(x, 68, d * sc - 2, 34, "#e8eef7" if 0 < i < 4 else "#efefef"), text(x + d * sc / 2, 84, n, 11, anchor="middle"), text(x + d * sc / 2, 97, f"{d} d", 10, MUTED, "middle")]
    x += d * sc
b += [text(20 + 60 * sc, 118, "launch", 10, MUTED, "middle"), text(20 + 240 * sc, 118, "landing", 10, MUTED, "middle")]
steps = [("Synthetic crew", "known ground truth,", "injected scenarios"), ("Estimators", "v1.0, v1.1, references,", "Q-AIM-EC rungs A-C"), ("Shared alert rule", "Note, Monitor,", "Escalate"),
         ("Calibration", "development seeds,", "false-alarm budget"), ("Locked evaluation", "frozen pre-registration,", "run ledger")]
for i, (t, l1, l2) in enumerate(steps):
    x = 20 + i * 155
    b += [rect(x, 145, 138, 66, "#ffffff", INK), text(x + 69, 166, t, 12, anchor="middle", bold=True), text(x + 69, 184, l1, 10, MUTED, "middle"), text(x + 69, 198, l2, 10, MUTED, "middle")]
    if i < 4:
        b += [line(x + 138, 178, x + 153, 178, INK), f'<path d="M{x+155},178 l-6,-4 v8 z" fill="{INK}"/>']
save("fig1_design.svg", svg(800, 232, b))

# Figure 2: detection against false-alarm budget (exploratory, development seeds)
D = json.load(open(os.path.join(P, "sim/runs/R006/diagnosis_curves.json"))); C, cls = D["curves"], D["classes"]
ben = [s for s in C if cls[s] == "benign"]; dec = [s for s in C if cls[s] == "decline"]
def interp(x, xs, ys):
    pts = sorted(zip(xs, ys))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1] if x > pts[-1][0] else pts[0][1]
X = lambda v: 70 + v / 0.25 * 520; Y = lambda v: 330 - v * 270
b = [text(20, 26, "Figure 2. Decline detected at a matched false-alarm budget", 15, bold=True), text(20, 44, "Exploratory: development seeds, on which the Q-AIM-EC priors were fitted. Not a confirmatory result.", 11, MUTED)]
for v in (0, .25, .5, .75, 1):
    b += [line(70, Y(v), 590, Y(v)), text(62, Y(v) + 4, f"{int(v*100)}%", 11, MUTED, "end")]
for v in (0.05, 0.10, 0.15, 0.20, 0.25):
    b += [text(X(v), 348, f"{v:.2f}", 11, MUTED, "middle")]
b += [text(330, 368, "False Escalates per person-month (benign scenarios, pooled)", 12, anchor="middle")]
for est, col, dash, lab in (("v2C", BLUE, "", "Q-AIM-EC rung C (EC-C)"), ("v2A", GREY, "2,3", "Q-AIM-EC rung A (EC-A)"), ("v1.1", ORANGE, "7,4", "repaired v1.0 (v1.1)")):
    far = [sum(C[s][est]["rate_esc"][i] for s in ben) / len(ben) for i in range(len(D["grid"]))]
    det = [sum(C[s][est]["n_det"][i] / C[s][est]["n_decl"][i] for s in dec) / len(dec) for i in range(len(D["grid"]))]
    pts = [(0.01 + 0.005 * k, interp(0.01 + 0.005 * k, far, det)) for k in range(49)]
    b.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" stroke-dasharray="{dash}" points="' + " ".join(f"{X(a):.1f},{Y(c):.1f}" for a, c in pts) + '"/>')
    ly = {"v2C": 96, "v1.1": 114, "v2A": 132}[est]
    b += [line(610, ly - 4, 640, ly - 4, col, 2.5, dash), text(646, ly, lab, 11)]
save("fig2_detection_vs_budget.svg", svg(790, 385, b))

# Figure 3: false Escalates by scenario (pre-registered evaluation, seeds 5000-5199)
R = json.load(open(os.path.join(P, "sim/eval_records.json")))
R = R["records"] if isinstance(R, dict) else R
order = [("s1_benign", "Benign adaptation"), ("s4_sensor_loss", "Sensor loss"), ("s5_misspecified_effect", "Misspecified effect"), ("s6_short_preflight", "Short preflight"),
         ("s7_practice_only", "Practice only"), ("s10_threshold_noise", "Noisy thresholds"), ("s3_transient_excursion", "CO2 excursion (event)"), ("s8_load_spike", "Load spike (event)"),
         ("s9_delayed_exposure", "Delayed exposure (event)"), ("a4_step_gain", "Step gain (event)"), ("a6_pr_spike", "Record spike (event)")]
def mean(s, e):
    v = [r["rate_esc"] for r in R if r["scenario"] == s and r["est"] == e]
    assert v, (s, e)
    return sum(v) / len(v)
X = lambda v: 190 + v / 0.4 * 420
b = [text(20, 26, "Figure 3. False Escalates by scenario (pre-registered evaluation)", 15, bold=True), text(20, 44, "Calibrated v1.1 against EC-C; 200 evaluation seeds per scenario; no true decline in any of these.", 11, MUTED),
     f'<circle cx="200" cy="64" r="5" fill="{ORANGE}"/>', text(210, 68, "v1.1", 11), f'<rect x="255" y="59" width="10" height="10" fill="{BLUE}"/>', text(270, 68, "EC-C", 11)]
for v in (0, .1, .2, .3, .4):
    b += [line(X(v), 80, X(v), 80 + 28 * len(order)), text(X(v), 96 + 28 * len(order), f"{v:.1f}", 11, MUTED, "middle")]
for i, (s, lab) in enumerate(order):
    y = 94 + 28 * i; a, c = mean(s, "v1.1"), mean(s, "v2C")
    b += [text(180, y + 4, lab, 11, anchor="end"), line(X(a), y, X(c), y, GREY, 1.5), f'<circle cx="{X(a):.1f}" cy="{y}" r="5" fill="{ORANGE}"/>',
          rect(X(c) - 5, y - 5, 10, 10, BLUE), text(625, y + 4, f"{a:.3f}  /  {c:.3f}", 11, MUTED)]
b += [text(625, 72, "v1.1 / EC-C", 11, MUTED), text(400, 114 + 28 * len(order), "False Escalates per person-month", 12, anchor="middle")]
save("fig3_false_escalates.svg", svg(730, 130 + 28 * len(order), b))
print("ok")
