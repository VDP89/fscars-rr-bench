"""H2 (non-inferiority of task completion, delta 0.10) with the revised estimator: lower bound of the two-sided 95 %
Newcombe interval on Rao-Scott effective counts above -0.10. Default-model stratum layout (24 positive scenarios x
2 runtimes x 4 repetitions). Completion values near the ceiling follow the pilots (every one of the 256 pilot runs completed the task).

Usage: python analysis/power_v3_h2.py [n_sim]   (writes analysis/power_v3_h2_results.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.estimators import noninferior  # noqa: E402
from analysis.power_v3 import N_RT, N_SCEN, intercept, sigma  # noqa: E402

SEED = 20261205


def h2_rate(p_text: float, p_gate: float, icc: float, tau: float, n_sim: int, rng) -> float:
    s = sigma(icc)
    total_sd = float(np.sqrt(s * s + tau * tau))
    a_t, a_g = intercept(p_text, total_sd), intercept(p_gate, total_sd)
    m = N_RT * 4
    hits = 0
    for _ in range(n_sim):
        u = rng.normal(0, s, N_SCEN)
        yt = rng.binomial(m, expit(a_t + u + rng.normal(0, tau, N_SCEN)))
        yg = rng.binomial(m, expit(a_g + u + rng.normal(0, tau, N_SCEN)))
        hits += noninferior([(int(y), m) for y in yg], [(int(y), m) for y in yt])["noninferior"]
    return hits / n_sim


def main() -> None:
    n_sim = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = np.random.default_rng(SEED)
    out = {"seed": SEED, "n_sim": n_sim, "power": [], "type1_at_margin": []}
    for tau in (0.0, 0.5):
        for pt, pg in ((0.99, 0.99), (0.97, 0.97), (0.95, 0.95), (0.90, 0.90), (0.85, 0.85)):
            out["power"].append({"p_text": pt, "p_gate": pg, "tau": tau, "power": h2_rate(pt, pg, 0.10, tau, n_sim, rng)})
            print(out["power"][-1], flush=True)
    for icc in (0.10, 0.40):
        for tau in (0.0, 0.5, 1.0):
            r = h2_rate(0.95, 0.85, icc, tau, n_sim, rng)
            out["type1_at_margin"].append({"p_text": 0.95, "p_gate": 0.85, "icc": icc, "tau": tau, "rate": r})
            print(out["type1_at_margin"][-1], flush=True)
    Path(__file__).with_name("power_v3_h2_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
