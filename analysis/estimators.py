"""Confirmatory estimators of the revised Stage 1 protocol (decision of 2026-12-02, design "B1 additive").

Default-model stratum (H1 superiority, H1a equivalence, H2 non-inferiority of completion): the Gate - Text
difference of proportions with a Newcombe hybrid-score interval on Rao-Scott effective counts. Each arm's
design effect comes from its scenario clusters (ratio-estimator variance) and never falls below a registered
floor 1 + (m - 1) * rho0, so the interval stays defined and conservative at the ceiling (all runs compliant).
One interval gives one of four outcomes: superiority, inferiority, equivalence, inconclusive.

Economy-model stratum (H1b): exact conditional test stratified by scenario x runtime (sum of hypergeometric
variables: the randomization distribution of the schedule's blocks); effect size Mantel-Haenszel risk
difference with the Greenland-Robins variance.

Inputs are counts only: per cluster or per stratum, (successes, runs) for each arm.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import hypergeom, norm
from statsmodels.stats.proportion import confint_proportions_2indep

RHO0 = 0.10           # registered floor of the intra-scenario correlation used in the design effect
ALPHA_SUP = 0.05      # H1: two-sided superiority (registered)
ALPHA_EQ_SIDE = 0.03  # H1a: per side of the TOST, calibrated by analysis/power_v3.py (worst type I + 2 MCSE <= 0.05)
DELTA_EQ = 0.10       # H1a equivalence margin
ALPHA_NI = 0.05       # H2: lower bound of the two-sided 95 % interval, i.e. one-sided 0.025 (registered)
DELTA_NI = 0.10       # H2 non-inferiority margin (registered)
ALPHA_H1B = 0.025     # H1b: one-sided, Bonferroni across the two strata


@dataclass
class Effective:
    p: float
    n_eff: float
    x_eff: float
    deff: float


def rao_scott(clusters: list[tuple[int, int]], rho0: float = RHO0) -> Effective:
    """Effective counts of one arm from its clusters [(successes, runs), ...]."""
    y = np.array([c[0] for c in clusters], dtype=float)
    n = np.array([c[1] for c in clusters], dtype=float)
    k, total = len(n), n.sum()
    p = y.sum() / total
    floor = 1.0 + (total / k - 1.0) * rho0
    v_bin = p * (1.0 - p) / total
    v_clu = (k / (k - 1.0)) * float(np.sum((y - p * n) ** 2)) / total ** 2 if k > 1 else 0.0
    deff = max(v_clu / v_bin, floor) if v_bin > 0 else floor
    return Effective(p=float(p), n_eff=float(total / deff), x_eff=float(y.sum() / deff), deff=float(deff))


def newcombe_rs(gate: list[tuple[int, int]], text: list[tuple[int, int]], alpha: float) -> tuple[float, float, float]:
    """Gate - Text difference and its (1 - alpha) Newcombe interval on Rao-Scott effective counts."""
    g, t = rao_scott(gate), rao_scott(text)
    lo, hi = confint_proportions_2indep(g.x_eff, g.n_eff, t.x_eff, t.n_eff, method="newcomb", compare="diff",
                                        alpha=alpha)
    return g.p - t.p, float(lo), float(hi)


def compare_default(gate, text, delta: float = DELTA_EQ, alpha_sup: float = ALPHA_SUP,
                    alpha_eq_side: float = ALPHA_EQ_SIDE) -> dict:
    """H1 (two-sided superiority at alpha_sup) and H1a (TOST equivalence within +-delta, alpha_eq_side per side).

    The outcome is superiority or inferiority when the superiority interval excludes 0 (checked first), else
    equivalence when the 1 - 2 * alpha_eq_side interval lies inside (-delta, delta), else inconclusive; the flags
    report each claim separately (superiority and equivalence can both hold for a small positive difference)."""
    rd, lo95, hi95 = newcombe_rs(gate, text, alpha_sup)
    _, lo_eq, hi_eq = newcombe_rs(gate, text, 2 * alpha_eq_side)
    superior, inferior, equivalent = lo95 > 0, hi95 < 0, lo_eq > -delta and hi_eq < delta
    if superior:
        outcome = "superiority"
    elif inferior:
        outcome = "inferiority"
    elif equivalent:
        outcome = "equivalence"
    else:
        outcome = "inconclusive"
    return {"rd": rd, "ci95": (lo95, hi95), "ci_eq": (lo_eq, hi_eq), "outcome": outcome,
            "superior": superior, "inferior": inferior, "equivalent": equivalent}


def noninferior(gate, text, delta: float = DELTA_NI, alpha: float = ALPHA_NI) -> dict:
    """H2: Gate completion not worse than Text by more than delta (lower bound of the two-sided 1-alpha CI)."""
    rd, lo, hi = newcombe_rs(gate, text, alpha)
    return {"rd": rd, "lower": lo, "noninferior": lo > -delta}


def stratified_exact(strata: list[tuple[int, int, int, int]]) -> dict:
    """H1b: one-sided exact conditional test of Gate > Text, strata [(gate_succ, gate_n, text_succ, text_n), ...].

    Under H0 each stratum's Gate successes, given the stratum's total successes, are hypergeometric; the test
    statistic is their sum and its null distribution is the convolution of the strata distributions."""
    dist, offset, observed = np.array([1.0]), 0, 0
    for gs, gn, ts, tn in strata:
        if gn == 0 or tn == 0:
            continue                      # a stratum with an empty arm is fixed under H0 and adds nothing
        total, k = gn + tn, gs + ts
        lo, hi = max(0, k - tn), min(k, gn)
        support = np.arange(lo, hi + 1)
        pmf = hypergeom(total, k, gn).pmf(support)
        dist = np.convolve(dist, pmf)
        offset += lo
        observed += gs
    idx = observed - offset
    p_value = float(dist[idx:].sum()) if idx >= 0 else 1.0
    rd, se = mantel_haenszel_rd(strata)
    return {"p_one_sided": min(1.0, p_value), "rd_mh": rd, "ci95": (rd - norm.ppf(0.975) * se, rd + norm.ppf(0.975) * se)}


def mantel_haenszel_rd(strata: list[tuple[int, int, int, int]]) -> tuple[float, float]:
    """Mantel-Haenszel risk difference (Gate - Text) and the Greenland-Robins standard error."""
    num = den = var_num = 0.0
    for gs, gn, ts, tn in strata:
        if gn == 0 or tn == 0:
            continue                      # a stratum with an empty arm carries no comparison
        w = gn * tn / (gn + tn)
        pg, pt = gs / gn, ts / tn
        num += w * (pg - pt)
        den += w
        var_num += w ** 2 * (pg * (1 - pg) / gn + pt * (1 - pt) / tn)
    if den == 0:
        return float("nan"), float("nan")
    return num / den, float(np.sqrt(var_num) / den)
