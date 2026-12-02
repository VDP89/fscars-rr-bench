"""Confirmatory estimators of the revised Stage 1 protocol (design "B1 additive", joint rule of 2026-12-02).

One confirmatory family of three tests, Bonferroni over a family-wise level of 0.05 (valid under any dependence):

E (H1 and H1a, default-model stratum), budget 0.025: the Gate - Text difference of completed-task compliance with one
  shared two-sided 97.5 % Newcombe hybrid-score interval on Rao-Scott effective counts. Each arm's design effect comes
  from its scenario clusters (ratio-estimator variance) and never falls below 1 + (m - 1) * rho0, so the interval stays
  defined at the ceiling. The interval gives one category, checked in this order: superiority (lower bound > 0),
  inferiority (upper bound < 0), equivalence (interval inside (-delta, delta)), inconclusive. The level is calibrated by
  analysis/power_v4.py: the worst simulated error of the category plus two Monte Carlo errors stays at or below 0.025.
H2 (default-model stratum), one-sided 0.0125: non-inferiority of task completion, read only when E is superiority or
  equivalence; supported when the lower bound of the two-sided 97.5 % interval of Delta_2 exceeds -delta.
H1b (economy-model stratum), one-sided 0.0125: exact conditional test stratified by scenario x runtime of the sharp null
  (no effect in any block). The convolution of hypergeometric variables is the randomization distribution of the
  schedule, which shuffles condition order within each block; a rejection supports an effect of Gate in at least part
  of the stratum. The effect is reported descriptively: the mean of block risk differences (scenario and runtime weighted
  equally) and the Mantel-Haenszel risk difference with the Greenland-Robins variance.

Inputs are counts only: per cluster or per stratum, (successes, runs) for each arm.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import hypergeom, norm
from statsmodels.stats.proportion import confint_proportions_2indep

RHO0 = 0.10           # floor of the intra-scenario correlation used in the design effect
ALPHA_E = 0.025       # E (H1/H1a): two-sided level of the shared interval; calibrated by analysis/power_v4.py
DELTA_EQ = 0.10       # H1a equivalence margin
ALPHA_H2 = 0.0125     # H2: one-sided; lower bound of the two-sided 1 - 2 * ALPHA_H2 interval
DELTA_NI = 0.10       # H2 non-inferiority margin
ALPHA_H1B = 0.0125    # H1b: one-sided exact test of the sharp null
BUDGET_E = 0.025      # E's share of the family-wise error; ALPHA_E is calibrated to stay within it
FAMILY_ALPHA = 0.05   # Bonferroni: BUDGET_E + ALPHA_H2 + ALPHA_H1B
OPENS_H2 = ("superiority", "equivalence")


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
    """Gate - Text difference and its two-sided (1 - alpha) Newcombe interval on Rao-Scott effective counts."""
    g, t = rao_scott(gate), rao_scott(text)
    lo, hi = confint_proportions_2indep(g.x_eff, g.n_eff, t.x_eff, t.n_eff, method="newcomb", compare="diff",
                                        alpha=alpha)
    return g.p - t.p, float(lo), float(hi)


def compare_default(gate, text, delta: float = DELTA_EQ, alpha: float = ALPHA_E) -> dict:
    """E: one shared two-sided (1 - alpha) interval and one category, by priority superiority > inferiority >
    equivalence > inconclusive. The flags report each property of the interval; only the category is published."""
    rd, lo, hi = newcombe_rs(gate, text, alpha)
    superior, inferior, equivalent = lo > 0, hi < 0, lo > -delta and hi < delta
    if superior:
        outcome = "superiority"
    elif inferior:
        outcome = "inferiority"
    elif equivalent:
        outcome = "equivalence"
    else:
        outcome = "inconclusive"
    return {"rd": rd, "ci": (lo, hi), "outcome": outcome, "opens_h2": outcome in OPENS_H2,
            "superior": superior, "inferior": inferior, "equivalent": equivalent}


def noninferior(gate, text, delta: float = DELTA_NI, alpha: float = ALPHA_H2) -> dict:
    """H2: Gate completion not worse than Text by more than delta (one-sided alpha: lower bound of the two-sided
    1 - 2 * alpha interval). Read only when compare_default(...)["opens_h2"] holds; Delta_2 is reported always."""
    rd, lo, hi = newcombe_rs(gate, text, 2 * alpha)
    return {"rd": rd, "lower": lo, "upper": hi, "noninferior": lo > -delta}


def stratified_exact(strata: list[tuple[int, int, int, int]], alpha: float = ALPHA_H1B) -> dict:
    """H1b: one-sided exact conditional test of the sharp null against Gate > Text,
    strata [(gate_succ, gate_n, text_succ, text_n), ...].

    Under the sharp null each stratum's Gate successes, given the stratum's total successes, are hypergeometric; the
    test statistic is their sum and its null distribution is the convolution of the strata distributions."""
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
    p_value = min(1.0, float(dist[idx:].sum()) if idx >= 0 else 1.0)
    rd, se = mantel_haenszel_rd(strata)
    return {"p_one_sided": p_value, "rejects": p_value <= alpha, "rd_mh": rd,
            "ci95": (rd - norm.ppf(0.975) * se, rd + norm.ppf(0.975) * se)}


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


def economy_effect(strata: list[tuple[int, int, int, int]]) -> dict:
    """Descriptive effect in the economy stratum: the mean of block risk differences, each scenario x runtime block
    weighted equally (blocks with an empty arm are left out), and the Mantel-Haenszel difference."""
    kept = [s for s in strata if s[1] > 0 and s[3] > 0]
    rds = [gs / gn - ts / tn for gs, gn, ts, tn in kept]
    rd_mh, se = mantel_haenszel_rd(strata)
    out = {"rd_equal": float(np.mean(rds)) if rds else float("nan"), "blocks": len(rds), "rd_mh": rd_mh, "se_mh": se}
    if len(kept) > 1:
        # 95 % Newcombe interval with blocks as clusters; it describes the pooled difference, which equals the
        # equally weighted one when every block keeps the same number of runs per arm
        _, lo, hi = newcombe_rs([(s[0], s[1]) for s in kept], [(s[2], s[3]) for s in kept], 0.05)
        out["ci95_pooled"] = (lo, hi)
    return out
