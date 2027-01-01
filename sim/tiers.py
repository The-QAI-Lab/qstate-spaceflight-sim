"""Shared tier rule (Note / Monitor / Escalate) applied to EVERY estimator (D15, Amendment 3). SYNTHETIC.

Input is a domain deviation index d[T] in own-spread units, higher = better, NaN where no score was
produced (missing, withheld, immature). Fixed values come from parameters_fixed.md (Amendment 7);
H and ESC_LEVEL are UNCALIBRATED PLACEHOLDERS until calibrated on development seeds (Amendment 6).

Tier codes: 0 none, 1 Note, 2 Monitor, 3 Escalate.
  Note     : abs(d) > K_NOTE at one session (either direction; logged, not an alert).
  Monitor  : adverse (d < -K_NOTE) in 2 of the last 3 sessions (D5), or one-sided CUSUM > H.
             CUSUM: c_t = max(0, c_{t-1} + (-d_t) - ALLOWANCE); a NaN session pauses accumulation.
  Escalate : adverse beyond ESC_LEVEL (d < -ESC_LEVEL) in 4 of the last 6 sessions (a NaN slot counts as
             not beyond), or a reported illness/injury flag (safety bypass, D12).
Monitor and Escalate are adverse-only: a persistent upward change is never escalated (scenario A4).
ASSUMPTIONS made at build time: the 2-of-3 rule uses the Note level; ALLOWANCE = 0.5; the rule is applied
to the domain composite index; the person tier is the maximum over domains.
"""
import numpy as np

K_NOTE = 2.0
MON_M, MON_N = 2, 3
ESC_M, ESC_N = 4, 6
ALLOWANCE = 0.5
H = 4.0            # UNCALIBRATED PLACEHOLDER (cumulative detector threshold)
ESC_LEVEL = 1.0    # UNCALIBRATED PLACEHOLDER (Escalate level)


def tiers_stream(d, *, k=K_NOTE, h=H, esc_level=ESC_LEVEL, flag=None):
    """Tier codes for one person and one domain. d: [T] with NaN for no score. flag: [T] bool or None."""
    T = len(d)
    tier = np.zeros(T, int); cus = np.zeros(T); c = 0.0
    for t in range(T):
        x = d[t]
        if not np.isnan(x):
            c = max(0.0, c + (-x) - ALLOWANCE)
        cus[t] = c
        lo = max(0, t - MON_N + 1)
        n_adv = int(np.sum(d[lo:t + 1] < -k))                 # NaN compares False
        lo6 = max(0, t - ESC_N + 1)
        n_esc = int(np.sum(d[lo6:t + 1] < -esc_level))
        lvl = 0
        if not np.isnan(x) and abs(x) > k:
            lvl = 1
        if n_adv >= MON_M or c > h:
            lvl = 2
        if n_esc >= ESC_M:
            lvl = 3
        if flag is not None and flag[t]:
            lvl = 3
        tier[t] = lvl
    return tier, cus


def tiers_person(index, flag=None, **kw):
    """index: [N,T,D]; flag: [N,T] bool or None. Returns tier [N,T] (max over domains) and retest [N,T]
    (no domain produced a score at that session)."""
    N, T, D = index.shape
    tier = np.zeros((N, T), int)
    for a in range(N):
        for dd in range(D):
            t_, _ = tiers_stream(index[a, :, dd], flag=None if flag is None else flag[a], **kw)
            tier[a] = np.maximum(tier[a], t_)
    return tier, np.isnan(index).all(axis=2)


def episodes(tier, level=3):
    """Number of episodes at or above `level` per person: rising edges of (tier >= level). [N,T] -> [N]."""
    on = tier >= level
    prev = np.concatenate([np.zeros((tier.shape[0], 1), bool), on[:, :-1]], axis=1)
    return (on & ~prev).sum(axis=1)


def per_person_month(tier, session_day, level=3, window=None):
    """Episodes per person-month (30 days). window: optional boolean mask [T] restricting sessions."""
    m = np.ones(len(session_day), bool) if window is None else window
    t = np.where(m[None, :], tier, 0)
    cadence = np.median(np.diff(session_day[m]))
    months = m.sum() * cadence / 30.0
    return float(episodes(t, level).sum() / (tier.shape[0] * months))


def tiers_dual_person(z_ref, z_phase, flag=None, cap=None, monitor_flag=None, **kw):
    """v2.0 tier rule (D4, D25). z_ref, z_phase: [N,T,D]. Note and Monitor fire on EITHER deviation; Escalate
    needs the persistence rule on BOTH. monitor_flag [N,T,D] (rung C drift flag) raises a tier to Monitor. cap [N,D] in {1,2,3}: highest tier the domain's maturity allows (D12:
    1 = Note only, 2 = up to Monitor, 3 = all). A reported illness/injury flag is a safety bypass (always 3).
    Returns tier [N,T] (max over domains) and retest [N,T] (neither deviation scored in any domain)."""
    N, T, D = z_ref.shape
    tier = np.zeros((N, T), int)
    for a in range(N):
        for d in range(D):
            t1, _ = tiers_stream(z_ref[a, :, d], **kw)
            t2, _ = tiers_stream(z_phase[a, :, d], **kw)
            both = (t1 == 3) & (t2 == 3)
            t = np.where(both, 3, np.minimum(np.maximum(t1, t2), 2))
            if monitor_flag is not None:
                t = np.where(monitor_flag[a, :, d] & (t < 2), 2, t)
            if cap is not None:
                t = np.minimum(t, cap[a, d])
            tier[a] = np.maximum(tier[a], t)
        if flag is not None:
            tier[a][flag[a]] = 3
    return tier, np.isnan(z_phase).all(axis=2)
