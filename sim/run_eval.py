"""Scale calibration (dev seeds) and the single evaluation run (seeds 5000-5199). SYNTHETIC.
  python -I sim/run_eval.py scales --amendment N --reason "..."   -> runs/<id>/scales_dev.json   [dev seeds only]
  python -I sim/run_eval.py eval --amendment N --reason "..." [--seeds exploratory|confirm]  -> runs/<id>/eval_records.json
Refuses without an existing prereg amendment; default seeds are the fresh confirmatory block; appends to RUN_LOG.md.
Uses calibrated_params.json (Amendment 13) and the frozen scales; nothing is tuned here."""
import sys, os, json, hashlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import get_context
from config import SCENARIOS, SENSITIVITY_SCENARIOS, CREW_SIZE_SCENARIOS, DEV_SEEDS, EVAL_SEEDS, CONFIRM_SEEDS, make_config
import runlog

HERE = os.path.dirname(os.path.abspath(__file__))
ESTS = ["v1.0a", "v1.0b", "v1.1", "E4", "E5", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def scale_task(a):
    scen, sd = a
    import scoring as S, registry as R
    from generator import generate
    assert sd in DEV_SEEDS
    sim = generate(make_config(scen), sd)
    flag = sim.illness_flag if sim.illness_flag.any() else None
    truth = S.truths(sim); acc = {}
    for est in ESTS:
        run = R.run_estimator(est, sim, flag)
        for dev, idx in run["indices"].items():
            x, y, _ = S._pairs(idx, truth[dev])
            acc[f"{est}|{dev}"] = (float(x @ y), float(x @ x))
    return acc


def eval_task(a):
    scen, sd, params, scales = a
    import evaluate as E
    recs = E.evaluate([scen], [sd], ESTS, params=params, scales=scales)
    if scen in SCENARIOS or scen in CREW_SIZE_SCENARIOS:                                       # v1.1 at its uncalibrated placeholders (criterion 1 variant)
        for r in E.evaluate([scen], [sd], ["v1.1"], params={"v1.1": (4.0, 1.0)}, scales=scales):
            r["est"] = "v1.1@placeholder"; recs.append(r)
    return recs


def crew_task(a):
    scen, sd, p_frozen, p_size, scales = a
    import registry as R, scoring as S, evaluate as E
    from config import CREW_INFO
    from generator import generate
    sim = generate(make_config(scen), sd)
    flag = sim.illness_flag if sim.illness_flag.any() else None
    truth = S.truths(sim); info = CREW_INFO[scen]; out = []
    for est in ESTS:
        run = R.run_estimator(est, sim, flag)
        variants = [("frozen", est, p_frozen[est]), ("bysize", est, p_size[est])]
        if est == "v1.1": variants.append(("frozen", "v1.1@placeholder", (4.0, 1.0)))
        for tag, name, (h, Lv) in variants:
            tier = R.tiers_for(run, flag, h, Lv)
            rec = E.score_one(sim, scen, name, run, tier, truth, scales)
            rec.update(calib=tag, crew=info["crew"], size=info["size"], base=info["base"], gamma=info["gamma"]); out.append(rec)
    return out


def main(a):
    """a: parsed args. Every run is authorized by an existing amendment and written to runs/<id>/ and RUN_LOG.md."""
    mode = a.mode
    run_id = runlog.authorize(a.amendment, a.reason, mode)
    rdir = os.path.join(HERE, "runs", run_id); os.makedirs(rdir, exist_ok=True)
    code0 = runlog.code_hashes()
    ctx = get_context("spawn")
    if mode == "scales":
        seeds = list(DEV_SEEDS)
        tasks = [(s, sd) for s in SCENARIOS for sd in seeds]
        tot = {}
        with ctx.Pool(7) as p:
            for i, acc in enumerate(p.imap_unordered(scale_task, tasks, chunksize=2)):
                for k, (n, d) in acc.items():
                    t = tot.setdefault(k, [0.0, 0.0]); t[0] += n; t[1] += d
                if i % 75 == 0: print("scales", i, "/", len(tasks), flush=True)
        sc = {k: (n / d if d > 0 else None) for k, (n, d) in tot.items()}
        out = os.path.join(rdir, "scales_dev.json"); json.dump(sc, open(out, "w"), indent=1, sort_keys=True)
        outs = {f"runs/{run_id}/scales_dev.json": sha(out)}; sd_label = f"development {seeds[0]}-{seeds[-1]}"; status = "scales computed"
        expl = False
    else:
        cal = json.load(open(a.calib)); scp = a.scales
        params = {e: (cal["h_fixed"], v["L"]) for e, v in cal["est"].items()}
        sc = json.load(open(scp))
        scales = {tuple(k.split("|")): v for k, v in sc.items() if v is not None}
        if a.seeds == "confirm":
            os.environ["P06_CONFIRM_UNLOCK"] = "1"; seeds = list(CONFIRM_SEEDS); expl = False
        else:
            os.environ["P06_EVAL_UNLOCK"] = "1"; seeds = list(EVAL_SEEDS); expl = True      # seeds 5000-5199 were used by the first run
        names = list(CREW_SIZE_SCENARIOS) if a.family == "crew" else list(SCENARIOS) + list(SENSITIVITY_SCENARIOS)
        if a.family == "crew":
            bysz = json.load(open(a.calib_by_size))
            psize = {int(z): {e: (bysz["h_fixed"], v["L"]) for e, v in d.items()} for z, d in bysz["by_size"].items()}
            from config import CREW_INFO
            tasks = [(s, sd, params, psize[CREW_INFO[s]["size"]], scales) for s in names for sd in seeds]; fn = crew_task
        else:
            tasks = [(s, sd, params, scales) for s in names for sd in seeds]; fn = eval_task
        recs = []
        with ctx.Pool(7) as p:
            for i, r in enumerate(p.imap_unordered(fn, tasks, chunksize=4)):
                recs.extend(r)
                if i % 200 == 0: print("eval", i, "/", len(tasks), flush=True)
        out = os.path.join(rdir, "eval_records.json"); json.dump(recs, open(out, "w"))
        outs = {f"runs/{run_id}/eval_records.json": sha(out), os.path.relpath(a.calib, HERE): sha(a.calib), os.path.relpath(scp, HERE): sha(scp)}
        if a.family == "crew": outs[os.path.relpath(a.calib_by_size, HERE)] = sha(a.calib_by_size)
        sd_label = f"{'confirmatory' if a.seeds=='confirm' else 'evaluation (used)'} {seeds[0]}-{seeds[-1]}"; status = f"{len(recs)} records; score with analyze_eval.py runs/{run_id}"
    if runlog.code_hashes() != code0:
        raise SystemExit("Code changed while the run was in progress; entry not written.")
    runlog.append_entry(run_id, mode, a.amendment, a.reason, sd_label, status, outs, notes=a.notes or "", exploratory=expl, code=code0)
    print("ledger entry", run_id, outs)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["scales", "eval"])
    ap.add_argument("--amendment", type=int, required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--notes", default="")
    ap.add_argument("--seeds", choices=["exploratory", "confirm"], default="confirm")
    ap.add_argument("--family", choices=["main", "crew"], default="main")
    ap.add_argument("--calib-by-size", dest="calib_by_size", default=os.path.join(HERE, "runs", "R004", "calibrated_params_by_size.json"))
    ap.add_argument("--calib", default=os.path.join(HERE, "calibrated_params.json"))
    ap.add_argument("--scales", default=os.path.join(HERE, "scales_dev.json"))
    main(ap.parse_args())
