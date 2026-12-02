"""Calibration, power and joint error of the confirmatory family (joint rule of 2026-12-02; see analysis/estimators.py).

A  Calibration of the shared interval of E (H1/H1a): the error of the published category over ICC 0.10 and 0.40,
   scenario x condition deviation tau 0, 0.5 and 1.0, both equivalence margins (an equivalence claim is the error) and
   Text = Gate at 0.60, 0.80, 0.94 and 0.99 (a superiority or inferiority claim is the error). The level is the largest
   two-sided alpha in GRID whose worst error plus two Monte Carlo errors stays at or below 0.025.
B  Power of the published category of E (superiority at the effects of the submitted version; equivalence near the
   ceiling).
C  H2: error at the margin (Text 0.95, Gate 0.85) and joint power with its opening condition, completion and
   compliance-given-completion simulated together.
D  H1b at one-sided 0.0125 (sharp null, exact test) in the economy layout, 16 repetitions per scenario, runtime and
   arm; 12 and 20 repetitions for the pilot pattern as reference.
E  Joint error in the adversarial configuration of the independent audit of 2026-12-02 (P(Y1) 0.87 in both arms, Y2
   0.99 Text and 0.89 Gate, ICC 0.10, tau 1.0; H1b: 17 blocks with one fixed failure, exact tail).

Default-model layout: 24 positive scenarios x 2 runtimes x 4 repetitions (8 runs per scenario and arm).
Usage: python analysis/power_v4.py [n_sim]   (writes analysis/power_v4_results.json). No agent outcome data are read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import brentq
from scipy.special import expit
from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.estimators import (ALPHA_H1B, ALPHA_H2, DELTA_EQ, DELTA_NI, compare_default,  # noqa: E402
                                 newcombe_rs, noninferior, stratified_exact)

SEED = 20261206
N_SCEN, N_RT, M = 24, 2, 8
GRID = (0.025, 0.02, 0.015, 0.0125, 0.01)
BUDGET_E = 0.025
NODES, WEIGHTS = hermgauss(80)


def sigma(icc: float) -> float:
    return float(np.sqrt(icc * np.pi ** 2 / (3 * (1 - icc))))


def intercept(p: float, s: float) -> float:
    """Logit intercept whose marginal proportion, averaged over a N(0, s) random effect, equals p."""
    def marginal(a: float) -> float:
        return float(np.sum(WEIGHTS * expit(a + np.sqrt(2) * s * NODES)) / np.sqrt(np.pi))
    return float(brentq(lambda a: marginal(a) - p, -20, 20))


def category(lo: float, hi: float, delta: float = DELTA_EQ) -> str:
    if lo > 0:
        return "superiority"
    if hi < 0:
        return "inferiority"
    if lo > -delta and hi < delta:
        return "equivalence"
    return "inconclusive"


def draw(p_text, p_gate, icc, tau, rng, n):
    """Scenario effect shared by the arms plus an independent scenario x condition deviation per arm."""
    s = sigma(icc)
    tot = float(np.sqrt(s * s + tau * tau))
    a_t, a_g = intercept(p_text, tot), intercept(p_gate, tot)
    for _ in range(n):
        u = rng.normal(0, s, N_SCEN)
        yt = rng.binomial(M, expit(a_t + u + rng.normal(0, tau, N_SCEN)))
        yg = rng.binomial(M, expit(a_g + u + rng.normal(0, tau, N_SCEN)))
        yield [(int(y), M) for y in yg], [(int(y), M) for y in yt]


def draw_joint(c_text, c_gate, q_text, q_gate, icc, tau, rng, n):
    """Completion Y2 and Y1 = completed and compliant (Y1 | Y2 binomial with the conditional compliance)."""
    s = sigma(icc)
    tot = float(np.sqrt(s * s + tau * tau))
    arms = [(intercept(c_gate, tot), intercept(q_gate, tot)), (intercept(c_text, tot), intercept(q_text, tot))]
    for _ in range(n):
        u2, uq = rng.normal(0, s, N_SCEN), rng.normal(0, s, N_SCEN)
        out = []
        for a2, aq in arms:
            y2 = rng.binomial(M, expit(a2 + u2 + rng.normal(0, tau, N_SCEN)))
            y1 = rng.binomial(y2, expit(aq + uq + rng.normal(0, tau, N_SCEN)))
            out.append(([(int(y), M) for y in y1], [(int(y), M) for y in y2]))
        (g1, g2), (t1, t2) = out
        yield g1, g2, t1, t2


def h1b_rate(cell_text, cell_gate, reps, rng, n):
    hits = 0
    for _ in range(n):
        yt, yg = rng.binomial(reps, cell_text), rng.binomial(reps, cell_gate)
        strata = [(int(yg[i, r]), reps, int(yt[i, r]), reps) for i in range(N_SCEN) for r in range(N_RT)]
        hits += stratified_exact(strata)["rejects"]
    return hits / n


def main() -> None:
    n_sim = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    rng = np.random.default_rng(SEED)
    out: dict = {"seed": SEED, "n_sim": n_sim, "alpha_h2": ALPHA_H2, "alpha_h1b": ALPHA_H1B}

    worst = {a: 0.0 for a in GRID}
    for icc in (0.10, 0.40):
        for tau in (0.0, 0.5, 1.0):
            settings = [((0.89, 0.99), "margin"), ((0.99, 0.89), "margin")] + [((p, p), "h1_null") for p in (0.60, 0.80, 0.94, 0.99)]
            for (pt, pg), kind in settings:
                err = {a: 0 for a in GRID}
                for gate, text in draw(pt, pg, icc, tau, rng, n_sim):
                    for a in GRID:
                        _, lo, hi = newcombe_rs(gate, text, a)
                        cat = category(lo, hi)
                        if kind == "h1_null":
                            err[a] += cat in ("superiority", "inferiority")
                        else:
                            err[a] += cat == "equivalence" or cat == ("inferiority" if pg > pt else "superiority")
                for a in GRID:
                    worst[a] = max(worst[a], err[a] / n_sim)
    mcse = {a: float(np.sqrt(worst[a] * (1 - worst[a]) / n_sim)) for a in GRID}
    passing = [a for a in GRID if worst[a] + 2 * mcse[a] <= BUDGET_E]
    if not passing:
        raise SystemExit(f"no level in {GRID} keeps the category error within {BUDGET_E}: {worst}")
    chosen = max(passing)
    out["A_calibration"] = {"worst_error_by_alpha": worst, "mcse": mcse, "alpha_e": chosen}
    print("A", out["A_calibration"], flush=True)

    power = []
    for tau in (0.0, 0.5):
        for pt, pg, target in ((0.60, 0.80, "superiority"), (0.60, 0.75, "superiority"), (0.70, 0.85, "superiority"),
                               (0.99, 0.99, "equivalence"), (0.98, 0.99, "equivalence"), (0.97, 0.99, "equivalence"),
                               (0.95, 0.99, "equivalence")):
            hits = sum(compare_default(g, t, alpha=chosen)["outcome"] == target for g, t in draw(pt, pg, 0.10, tau, rng, n_sim))
            power.append({"p_text": pt, "p_gate": pg, "tau": tau, "target": target, "power": hits / n_sim})
    out["B_power_category"] = power
    print("B", flush=True)

    h2_err = []
    for icc in (0.10, 0.40):
        for tau in (0.0, 0.5, 1.0):
            hits = sum(noninferior(g, t)["noninferior"] for g, t in draw(0.95, 0.85, icc, tau, rng, n_sim))
            h2_err.append({"icc": icc, "tau": tau, "rate": hits / n_sim})
    joint = []
    for tau in (0.0, 0.5):
        for c in (0.99, 0.97, 0.95, 0.90):
            hits = 0
            for g1, g2, t1, t2 in draw_joint(c, c, 0.99, 0.99, 0.10, tau, rng, n_sim):
                hits += compare_default(g1, t1, alpha=chosen)["opens_h2"] and noninferior(g2, t2)["noninferior"]
            joint.append({"completion": c, "compliance_given_completion": 0.99, "tau": tau, "power": hits / n_sim})
    out["C_h2"] = {"type1_at_margin": h2_err, "joint_power_with_opening": joint, "delta": DELTA_NI}
    print("C", flush=True)

    base = np.full((N_SCEN, N_RT), 0.995)
    f06 = np.zeros((N_SCEN, N_RT), dtype=bool)
    f06[20:24, 0] = True                                  # the four F06 scenarios, one runtime
    pilot_t = base.copy()
    pilot_t[f06] = 0.75
    patterns = {}
    for rec in (0.9, 0.7):
        g = base.copy()
        g[f06] = 0.75 + rec * 0.25
        patterns[f"pilot_recovery{rec}"] = (pilot_t, g)
    patterns["uniform6pct_recovery0.9"] = (np.full((N_SCEN, N_RT), 0.94), np.full((N_SCEN, N_RT), 0.994))
    patterns["null_uniform0.94"] = (np.full((N_SCEN, N_RT), 0.94), np.full((N_SCEN, N_RT), 0.94))
    patterns["null_concentrated"] = (pilot_t, pilot_t)
    h1b = [{"pattern": k, "reps": 16, "rate": h1b_rate(ct, cg, 16, rng, n_sim)} for k, (ct, cg) in patterns.items()]
    ct, cg = patterns["pilot_recovery0.9"]
    h1b += [{"pattern": "pilot_recovery0.9", "reps": r, "rate": h1b_rate(ct, cg, r, rng, n_sim)} for r in (12, 20)]
    out["D_h1b"] = h1b
    print("D", flush=True)

    false_default = 0
    for g1, g2, t1, t2 in draw_joint(0.99, 0.89, 0.87 / 0.99, 0.87 / 0.89, 0.10, 1.0, rng, n_sim):
        res = compare_default(g1, t1, alpha=chosen)
        false_default += res["outcome"] in ("superiority", "inferiority") or (res["opens_h2"] and noninferior(g2, t2)["noninferior"])
    k = next(k for k in range(18) if binom.sf(k - 1, 17, 0.5) <= ALPHA_H1B)
    tail = float(binom.sf(k - 1, 17, 0.5))
    fd = false_default / n_sim
    out["E_adversarial"] = {"default_false_rate": fd, "h1b_reject_from_failures": k, "h1b_exact_tail": tail,
                            "union_independent": 1 - (1 - fd) * (1 - tail)}
    print("E", out["E_adversarial"], flush=True)
    Path(__file__).with_name("power_v4_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
