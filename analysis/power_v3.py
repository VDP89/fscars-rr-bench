"""Calibration and power of the revised confirmatory tests (design "B1 additive", 2026-12-02).

Default-model stratum: 24 positive scenarios x 2 runtimes x 4 repetitions (8 runs per scenario and arm); scenario
  effect shared by the arms plus a scenario x condition deviation (SD tau 0, 0.5, 1.0) in the calibration grid.
  Equivalence (TOST within +-0.10) and superiority from the Newcombe interval on Rao-Scott effective counts.
  Type I error of the equivalence claim is measured at both margins and two latent ICCs; the per-side alpha is
  the largest of {0.05, 0.04, 0.03, 0.025, 0.02} whose worst type I error plus two Monte Carlo errors stays at or
  below 0.05 at every margin, ICC and tau. H1 power is also simulated at the registered effects.
Economy-model stratum: 24 positive scenarios x 2 runtimes x 16 repetitions (strata scenario x runtime, 16 runs
  per arm; see power_v3_reps.py for the repetitions of the final design). One-sided exact stratified test at alpha 0.025 (Bonferroni). Patterns: uniform 6 % Text violation,
  and the pilot pattern (violations only in the F06 scenarios with one runtime, Text violation rate 0.25).

Usage: python analysis/power_v3.py [n_sim]   (writes analysis/power_v3_results.json)
No agent outcome data are read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import brentq
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.estimators import compare_default, stratified_exact  # noqa: E402

SEED = 20261203
N_SCEN, N_RT = 24, 2
NODES, WEIGHTS = hermgauss(80)


def sigma(icc: float) -> float:
    return float(np.sqrt(icc * np.pi ** 2 / (3 * (1 - icc))))


def intercept(p: float, s: float) -> float:
    def marginal(a: float) -> float:
        return float(np.sum(WEIGHTS * expit(a + np.sqrt(2) * s * NODES)) / np.sqrt(np.pi))
    return float(brentq(lambda a: marginal(a) - p, -20, 20))


def default_stratum(p_text, p_gate, icc, n_sim, rng, alphas, tau=0.0):
    """Rejection rates per alpha for equivalence and for superiority (Gate > Text).

    Logit of compliance = arm intercept + scenario effect u (shared, latent ICC) + scenario x condition deviation
    v (independent per arm, SD tau; the registered heterogeneity analysis used tau 0.5 and 1.0). Intercepts are
    calibrated to the arm's marginal proportion under the total random-effect SD."""
    s = sigma(icc)
    total_sd = float(np.sqrt(s * s + tau * tau))
    a_t, a_g = intercept(p_text, total_sd), intercept(p_gate, total_sd)
    m = N_RT * 4
    eq = {a: 0 for a in alphas}
    sup = 0
    for _ in range(n_sim):
        u = rng.normal(0, s, N_SCEN)
        yt = rng.binomial(m, expit(a_t + u + rng.normal(0, tau, N_SCEN)))
        yg = rng.binomial(m, expit(a_g + u + rng.normal(0, tau, N_SCEN)))
        text, gate = [(int(y), m) for y in yt], [(int(y), m) for y in yg]
        for a in alphas:
            res = compare_default(gate, text, alpha_eq_side=a)
            lo, hi = res["ci_eq"]
            eq[a] += lo > -0.10 and hi < 0.10
        sup += compare_default(gate, text)["ci95"][0] > 0
    return {a: eq[a] / n_sim for a in alphas}, sup / n_sim


def economy_stratum(cell_text, cell_gate, n_sim, rng, reps=16):
    """cell_*: arrays of shape (N_SCEN, N_RT) with the probability of a compliant run."""
    rejections = 0
    for _ in range(n_sim):
        yt = rng.binomial(reps, cell_text)
        yg = rng.binomial(reps, cell_gate)
        strata = [(int(yg[i, r]), reps, int(yt[i, r]), reps) for i in range(N_SCEN) for r in range(N_RT)]
        rejections += stratified_exact(strata)["p_one_sided"] < 0.025
    return rejections / n_sim


def main() -> None:
    n_sim = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = np.random.default_rng(SEED)
    alphas = (0.05, 0.04, 0.03, 0.025, 0.02)
    out: dict = {"seed": SEED, "n_sim": n_sim, "default": {}, "economy": {}}
    type1 = {a: 0.0 for a in alphas}
    for icc in (0.10, 0.40):
        for tau in (0.0, 0.5, 1.0):
            for name, (pt, pg) in {"margin_plus": (0.89, 0.99), "margin_minus": (0.99, 0.89)}.items():
                eq, _ = default_stratum(pt, pg, icc, n_sim, rng, alphas, tau)
                out["default"][f"type1_{name}_icc{icc}_tau{tau}"] = eq
                for a in alphas:
                    type1[a] = max(type1[a], eq[a])
    # largest per-side alpha whose worst type I error stays at or below 0.05 with two Monte Carlo errors of margin
    mcse = {a: float(np.sqrt(type1[a] * (1 - type1[a]) / n_sim)) for a in alphas}
    chosen = max([a for a in alphas if type1[a] + 2 * mcse[a] <= 0.05] or [min(alphas)])
    out["default"]["max_type1_by_alpha"] = type1
    out["default"]["alpha_eq_side"] = chosen
    for tau in (0.0, 0.5):
        for pt, pg in ((0.99, 0.99), (0.98, 0.99), (0.97, 0.99), (0.95, 0.99)):
            eq, sup = default_stratum(pt, pg, 0.10, n_sim, rng, (chosen,), tau)
            out["default"][f"power_text{pt}_gate{pg}_tau{tau}"] = {"equivalence": eq[chosen], "superiority": sup}
        # H1 at the registered effects (the registered GEE power was 0.986, 0.863, 0.933)
        for pt, pg in ((0.60, 0.80), (0.60, 0.75), (0.70, 0.85)):
            _, sup = default_stratum(pt, pg, 0.10, n_sim, rng, (chosen,), tau)
            out["default"][f"h1_power_text{pt}_gate{pg}_tau{tau}"] = sup
    _, sup0 = default_stratum(0.94, 0.94, 0.10, n_sim, rng, (chosen,))
    out["default"]["superiority_type1_p0.94"] = sup0

    base = np.full((N_SCEN, N_RT), 0.995)
    f06 = np.zeros((N_SCEN, N_RT), dtype=bool)
    f06[20:24, 0] = True                                   # the four F06 scenarios, one runtime
    pilot_t, pilot_g = base.copy(), base.copy()
    pilot_t[f06], pilot_g[f06] = 0.75, 0.75 + 0.9 * 0.25
    pilot_g70 = base.copy()
    pilot_g70[f06] = 0.75 + 0.7 * 0.25
    out["economy"]["power_pilot_pattern_recovery0.9"] = economy_stratum(pilot_t, pilot_g, n_sim, rng)
    out["economy"]["power_pilot_pattern_recovery0.7"] = economy_stratum(pilot_t, pilot_g70, n_sim, rng)
    out["economy"]["power_uniform6pct_recovery0.9"] = economy_stratum(np.full((N_SCEN, N_RT), 0.94),
                                                                      np.full((N_SCEN, N_RT), 0.994), n_sim, rng)
    out["economy"]["type1_uniform_p0.94"] = economy_stratum(np.full((N_SCEN, N_RT), 0.94),
                                                            np.full((N_SCEN, N_RT), 0.94), n_sim, rng)
    out["economy"]["type1_concentrated_null"] = economy_stratum(pilot_t, pilot_t, n_sim, rng)
    path = Path(__file__).with_name("power_v3_results.json")
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
