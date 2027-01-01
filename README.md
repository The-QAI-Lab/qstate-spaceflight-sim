<div align="center">

# Q-STATE in Spaceflight

**A Simulation Study of Exposure-Conditioned Crew Monitoring**

[QAI Lab](https://qailab.org) · Quantum Athletic Intelligence Lab

![Data: synthetic](https://img.shields.io/badge/data-100%25%20synthetic-blue)
![Status: preprint draft](https://img.shields.io/badge/status-preprint%20draft-orange)
![License: QAI-NC-26](https://img.shields.io/badge/license-QAI--NC--26%20research%20only-red)
![Python 3.14](https://img.shields.io/badge/python-3.14-green)

**William McDonald**<br>
Founder & Chief Computational Bioastronautics & Human Performance Scientist & AI Systems Architect | QAI Lab | Creator of Q-STATE & Q-AIM<br>
University of North Carolina at Chapel Hill · Co-founder, Black Innovation Collective

</div>

---

> [!IMPORTANT]
> **All data here are synthetic.** Nothing is evidence about real astronauts, and nothing supports readiness prediction, clinical use, certification or diagnosis.

## The question

Can a monitoring method that accounts for exposures and mission phase catch a slow decline in a small crew, without raising more false alarms than a method that keeps adapting its baseline?

## Headline results

Pre-specified evaluation: new method (EC-C) against the repaired baseline method (v1.1).

| Criterion | EC-C | v1.1 | Verdict |
|---|---:|---:|---|
| Scenarios with at least 25% fewer false Escalates | 2 of 11 | | ❌ Not met |
| Declines detected | 99.5% | 89.0% | ✅ Met |
| Median delay to detection | 25.5 days | 45.8 days | ✅ Met |
| Tracking correlation (preflight baseline) | 0.781 | 0.643 | ✅ Met |
| Monitor flags per person-month | 0.196 | 0.281 | ✅ Met |

**The overall success bar was not met.** A simple frozen-baseline reference (E4) detected 97.2% of declines. In later exploratory analyses on development data, EC-C led E4 by 54 points at 0.05 false alarms per person-month (post hoc) and by 2 points at 0.25.

## The method family

| In the paper | In this code | Adds |
|---|---|---|
| Q-AIM v1.0 | `v1.0a`, `v1.0b` | Adaptive personal baseline |
| Repaired v1.0 | `v1.1` | Safeguards only |
| Frozen references | `E4`, `E5` | Baseline fixed at launch |
| Q-AIM-EC rung A | `v2A` | Preflight anchor, phase offsets |
| Q-AIM-EC rung B | `v2B` | Exposure conditioning |
| **Q-AIM-EC rung C (EC-C)** | `v2C` | State filter and uncertainty |

**Q-AIM Exposure-Conditioned (Q-AIM-EC)** is called `v2.0` in this code and in the dated records.

## Quick start

Python 3.14.7 and numpy 2.5.5 (`sim/env_lock.txt`).

```bash
python3 -m venv .venv && .venv/bin/pip install numpy==2.5.5
```

Run the 122 tests (no evaluation seeds are used):

```bash
for f in sim/tests/test_*.py; do .venv/bin/python -I -B "$f" || break; done
```

## Rebuild tables and figures

These use the saved records and overwrite the shipped files with the same content.

```bash
.venv/bin/python -I -B sim/analyze_eval.py
```

```bash
gunzip -k sim/runs/R005/eval_records.json.gz && .venv/bin/python -I -B sim/analyze_crew.py sim/runs/R005
```

```bash
.venv/bin/python -I -B figures/make_figures.py
```

The crew-size table records the folder path you pass in, so its third line differs (`sim/runs/R005` instead of `runs/R005`).

## Repository guide

| Path | Holds |
|---|---|
| `sim/generator.py`, `sim/config.py` | Synthetic crews, scenarios, seed ranges |
| `sim/estimators.py`, `sim/qaim_v11.py`, `sim/qaim_v2*.py` | Estimators |
| `sim/tiers.py`, `sim/scoring.py` | Alert rule and scoring |
| `sim/simulation_prereg_FROZEN_2026-12-16.md` (+ `.sha256`) | Frozen analysis plan |
| `sim/simulation_prereg.md` | Plan with its dated amendments |
| `sim/RUN_LOG.md` | Append-only run ledger with file hashes |
| `sim/results_eval.md`, `sim/eval_records.json` | Main evaluation (seeds 5000-5199) |
| `sim/runs/` | Crew-size family and exploratory diagnoses (`R007` and post-hoc `R008` add E4) |
| `figures/` | Paper figures and the script that draws them |

## Transparency notes

- The analysis plan was frozen before the evaluation and amended 18 times. It was not deposited in a public registry.
- Evaluation and confirmation seeds are locked behind `P06_EVAL_UNLOCK` and `P06_CONFIRM_UNLOCK`.
- `sim/README.md` is a development log, so its "not built" lines describe the state at that date.
- The plans cite an internal decision log (D-numbers) that is not included.
- `sim/runs/R005/eval_records.json` is compressed. Its uncompressed SHA-256 is the one in the run ledger.
- ANSUR II body-size data are not redistributed; the code uses summary values only.

## License

[**QAI-NC-26 v1.1**](LICENSE): QAI Lab Non-Commercial, No-AI-Extraction License, Research Edition.

| ✅ Allowed | ❌ Needs written permission |
|---|---|
| Research, study and teaching | Commercial use |
| Peer review and reproducing results | Training or fine-tuning AI systems |
| Sharing copies with the license, free of charge | AI reimplementation or cloning |

This is source-available, not open source.

## Cite

> McDonald, W. (2027). *Q-STATE in Spaceflight: A Simulation Study of Exposure-Conditioned Crew Monitoring.* QAI Lab. Preprint draft.

Built on the Q-STATE framework: [doi.org/10.2139/ssrn.6660760](https://doi.org/10.2139/ssrn.6660760)
