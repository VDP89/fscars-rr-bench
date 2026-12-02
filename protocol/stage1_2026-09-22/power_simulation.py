"""Monte Carlo design check for the SANER 2027 Stage 1 protocol.

This script simulates the positive-scenario Text and Gate arms under a
logistic random-intercept data generator.  It does not read or generate
agent outcome data.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import brentq
from scipy.special import expit
from scipy.stats import t as t_distribution

SEED = 20260922
N_SIM = 20_000
N_SCENARIOS = 24
N_RUNTIMES = 2
N_REPETITIONS = 4
ICC = 0.10
P_TEXT = 0.60
P_GATE = 0.80
ALPHA = 0.05


def main() -> None:
    sigma2 = ICC * np.pi**2 / (3 * (1 - ICC))
    sigma = float(np.sqrt(sigma2))
    nodes, weights = hermgauss(80)

    def marginal(alpha: float) -> float:
        values = expit(alpha + np.sqrt(2) * sigma * nodes)
        return float(np.sum(weights * values) / np.sqrt(np.pi))

    def intercept(target: float) -> float:
        return float(brentq(lambda value: marginal(value) - target, -10, 10))

    alpha_text = intercept(P_TEXT)
    alpha_gate = intercept(P_GATE)
    rng = np.random.default_rng(SEED)
    significant = 0
    risk_differences: list[np.ndarray] = []

    for start in range(0, N_SIM, 1_000):
        batch = min(1_000, N_SIM - start)
        scenario_effect = rng.normal(0, sigma, size=(batch, N_SCENARIOS, 1, 1))
        text = rng.binomial(
            1,
            expit(alpha_text + scenario_effect),
            size=(batch, N_SCENARIOS, N_RUNTIMES, N_REPETITIONS),
        )
        gate = rng.binomial(
            1,
            expit(alpha_gate + scenario_effect),
            size=(batch, N_SCENARIOS, N_RUNTIMES, N_REPETITIONS),
        )
        paired = gate.mean(axis=(2, 3)) - text.mean(axis=(2, 3))
        mean_difference = paired.mean(axis=1)
        standard_error = paired.std(axis=1, ddof=1) / np.sqrt(N_SCENARIOS)
        statistic = np.divide(
            mean_difference,
            standard_error,
            out=np.zeros_like(mean_difference),
            where=standard_error > 0,
        )
        p_value = 2 * t_distribution.sf(np.abs(statistic), df=N_SCENARIOS - 1)
        significant += int(np.sum(p_value < ALPHA))
        risk_differences.append(mean_difference)

    power = significant / N_SIM
    mcse = float(np.sqrt(power * (1 - power) / N_SIM))
    simulated_differences = np.concatenate(risk_differences)
    result = {
        "seed": SEED,
        "simulations": N_SIM,
        "scenarios": N_SCENARIOS,
        "runtimes": N_RUNTIMES,
        "repetitions_per_runtime_condition": N_REPETITIONS,
        "latent_icc": ICC,
        "target_marginal_text": P_TEXT,
        "target_marginal_gate": P_GATE,
        "random_intercept_sd": sigma,
        "calibrated_text_intercept": alpha_text,
        "calibrated_gate_intercept": alpha_gate,
        "test": "two-sided paired t test on per-scenario mean risk differences",
        "alpha": ALPHA,
        "estimated_power": power,
        "monte_carlo_standard_error": mcse,
        "mean_simulated_risk_difference": float(simulated_differences.mean()),
        "sd_simulated_risk_difference": float(simulated_differences.std(ddof=1)),
        "zero_event_upper_95_bound_n96": float(1 - ALPHA ** (1 / 96)),
    }
    destination = Path(__file__).with_name("power_results.json")
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
