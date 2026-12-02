"""H1b power by repetitions per runtime in the economy stratum, pilot pattern (violations only in the four F06
scenarios with one runtime, Text compliance 0.75 there, 0.995 elsewhere; Gate recovers 0.9 or 0.7 of them).

Usage: python analysis/power_v3_reps.py [n_sim]   (writes analysis/power_v3_reps_results.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.power_v3 import N_RT, N_SCEN, economy_stratum  # noqa: E402

SEED = 20261204


def main() -> None:
    n_sim = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = np.random.default_rng(SEED)
    base = np.full((N_SCEN, N_RT), 0.995)
    f06 = np.zeros((N_SCEN, N_RT), dtype=bool)
    f06[20:24, 0] = True
    text = base.copy()
    text[f06] = 0.75
    out = {"seed": SEED, "n_sim": n_sim, "power": []}
    for recovery in (0.9, 0.7):
        gate = base.copy()
        gate[f06] = 0.75 + recovery * 0.25
        for reps in (12, 16, 20, 24):
            out["power"].append({"recovery": recovery, "reps": reps,
                                 "power": economy_stratum(text, gate, n_sim, rng, reps=reps)})
            print(out["power"][-1], flush=True)
    Path(__file__).with_name("power_v3_reps_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
