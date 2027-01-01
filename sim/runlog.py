"""Run ledger helpers (append-only RUN_LOG.md). Every calibration, scale or evaluation run must be authorized by an
existing prereg amendment and is recorded with hashes of all code, parameter and result files. SYNTHETIC project."""
import os, re, hashlib, datetime, glob

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "RUN_LOG.md")
CODE_GLOBS = ["*.py", "tests/*.py"]
PARAM_FILES = ["calibrated_params.json", "scales_dev.json", "priors_dev.json", "parameters_fixed.md",
               "simulation_prereg_FROZEN_2026-12-16.md"]


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def code_hashes():
    fs = sorted(set(f for g in CODE_GLOBS for f in glob.glob(os.path.join(HERE, g))))
    return {os.path.relpath(f, HERE): sha(f) for f in fs}


def param_hashes():
    return {f: sha(os.path.join(HERE, f)) for f in PARAM_FILES if os.path.exists(os.path.join(HERE, f))}


def code_digest(hs=None):
    """One hash over all code files, so two runs can be compared at a glance."""
    hs = hs or code_hashes()
    return hashlib.sha256("\n".join(f"{k} {v}" for k, v in sorted(hs.items())).encode()).hexdigest()


def amendment_exists(n):
    txt = open(os.path.join(HERE, "simulation_prereg.md")).read()
    return re.search(rf"\*\*Amendment {int(n)}\b", txt) is not None


def next_run_id():
    if not os.path.exists(LOG):
        return "R001"
    ids = re.findall(r"^## (R\d{3})\b", open(LOG).read(), re.M)
    return f"R{(int(ids[-1][1:]) + 1) if ids else 1:03d}"


def previous_digest():
    if not os.path.exists(LOG):
        return None
    d = re.findall(r"code digest: `([0-9a-f]{64})`", open(LOG).read())
    return d[-1] if d else None


def authorize(amendment, reason, kind):
    """Refuse to proceed without an existing amendment and a stated reason."""
    if amendment is None or not amendment_exists(amendment):
        raise SystemExit(f"Refused: amendment {amendment} not found in simulation_prereg.md. Write it first.")
    if not reason or len(reason.strip()) < 15:
        raise SystemExit("Refused: give a reason of at least 15 characters (--reason).")
    return next_run_id()


def append_entry(run_id, kind, amendment, reason, seeds, status, outputs, notes="", exploratory=False, code=None):
    """Append-only. outputs: {relative path: sha256}. Records every changed code file versus the previous entry."""
    hs = code or code_hashes(); dg = code_digest(hs)
    prev = previous_digest()
    lines = [f"\n## {run_id} — {kind} — {datetime.date.today().isoformat()} {datetime.datetime.now().strftime('%H:%M')}",
             f"- authorized by: Amendment {amendment}" + ("  (EXPLORATORY: seeds already used)" if exploratory else ""),
             f"- reason: {reason}", f"- seeds: {seeds}", f"- status/outcome: {status}",
             f"- code digest: `{dg}`" + ("  (unchanged since previous entry)" if prev == dg else "  (CHANGED since previous entry)" if prev else ""),
             "- parameter and spec files:"]
    lines += [f"  - {k}: `{v}`" for k, v in param_hashes().items()]
    lines += ["- outputs:"] + [f"  - {k}: `{v}`" for k, v in outputs.items()]
    lines += ["- code files:"] + [f"  - {k}: `{v[:16]}…`" for k, v in sorted(hs.items())]
    if notes: lines += [f"- notes: {notes}"]
    with open(LOG, "a") as fh:
        if not os.path.exists(LOG) or os.path.getsize(LOG) == 0:
            fh.write("# P06 run ledger (append-only; never edit past entries — add a correction entry instead)\n")
        fh.write("\n".join(lines) + "\n")
