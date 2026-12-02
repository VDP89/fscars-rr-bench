"""Estimators of the revised protocol: definitions at the ceiling, design-effect floor, decision outcomes,
exact stratified test against a brute-force enumeration, Mantel-Haenszel risk difference."""
import itertools
import json
import math
from pathlib import Path
from statistics import NormalDist

import pytest

pytest.importorskip("statsmodels")

from analysis.estimators import (ALPHA_EQ_SIDE, ALPHA_H1B, ALPHA_NI, ALPHA_SUP, DELTA_EQ, DELTA_NI,  # noqa: E402
                                 compare_default, mantel_haenszel_rd, newcombe_rs, noninferior, rao_scott,
                                 stratified_exact)

ROOT = Path(__file__).resolve().parent.parent


def test_design_effect_floor_holds_at_the_ceiling():
    e = rao_scott([(8, 8)] * 24)                 # every run compliant
    assert e.p == 1.0 and math.isclose(e.deff, 1 + (8 - 1) * 0.10)
    assert math.isclose(e.n_eff, 192 / e.deff)


def test_design_effect_grows_with_clustered_failures():
    flat = rao_scott([(7, 8)] * 24)                          # failures spread over every scenario
    lumped = rao_scott([(0, 8)] * 3 + [(8, 8)] * 21)          # the same number of failures in three scenarios
    assert lumped.deff > flat.deff


def test_equivalence_at_the_ceiling():
    res = compare_default([(8, 8)] * 24, [(8, 8)] * 24)
    assert res["rd"] == 0 and res["outcome"] == "equivalence"
    assert res["ci_eq"][0] > -0.10 and res["ci_eq"][1] < 0.10
    # the equivalence interval is the (1 - 2 alpha_side) one, narrower than the superiority interval
    assert res["ci_eq"][1] - res["ci_eq"][0] < res["ci95"][1] - res["ci95"][0]


def test_superiority_and_inferiority():
    better = compare_default([(8, 8)] * 24, [(5, 8)] * 24)
    worse = compare_default([(5, 8)] * 24, [(8, 8)] * 24)
    assert better["outcome"] == "superiority" and worse["outcome"] == "inferiority"


def test_inconclusive_with_few_runs():
    assert compare_default([(1, 1)] * 3, [(1, 1)] * 2 + [(0, 1)])["outcome"] == "inconclusive"


def test_noninferiority_of_completion():
    assert noninferior([(8, 8)] * 24, [(8, 8)] * 24)["noninferior"]
    assert not noninferior([(5, 8)] * 24, [(8, 8)] * 24)["noninferior"]


def _brute_force(strata):
    """P(sum of Gate successes >= observed) by enumerating every split of each stratum's successes."""
    from math import comb
    total_p, observed = 0.0, sum(s[0] for s in strata)
    supports = []
    for gs, gn, ts, tn in strata:
        k = gs + ts
        xs = range(max(0, k - tn), min(k, gn) + 1)
        supports.append([(x, comb(gn, x) * comb(tn, k - x) / comb(gn + tn, k)) for x in xs])
    for combo in itertools.product(*supports):
        if sum(x for x, _ in combo) >= observed:
            total_p += math.prod(p for _, p in combo)
    return total_p


def test_stratified_exact_matches_enumeration():
    strata = [(4, 4, 2, 4), (3, 3, 3, 3), (5, 5, 3, 5), (2, 3, 1, 3)]
    res = stratified_exact(strata)
    assert math.isclose(res["p_one_sided"], _brute_force(strata), rel_tol=1e-9)
    assert res["p_one_sided"] < 1.0 and res["rd_mh"] > 0


def test_stratified_exact_null_when_no_difference():
    res = stratified_exact([(3, 4, 3, 4)] * 6)
    assert res["p_one_sided"] > 0.5 and res["rd_mh"] == 0


def test_mantel_haenszel_is_weighted_mean():
    rd, se = mantel_haenszel_rd([(10, 10, 5, 10), (10, 10, 10, 10)])
    assert math.isclose(rd, 0.25) and se > 0


# ---- reference values computed by hand (ARGOS audit of 6efe517: no test pinned an alpha or a variance) ----

def _wilson(x, n, z):
    centre = (x + z * z / 2) / (n + z * z)
    half = z * math.sqrt(x * (n - x) / n + z * z / 4) / (n + z * z)
    return centre - half, centre + half


def _newcombe(x1, n1, x2, n2, alpha):
    z = NormalDist().inv_cdf(1 - alpha / 2)
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = _wilson(x1, n1, z)
    l2, u2 = _wilson(x2, n2, z)
    d = p1 - p2
    return d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def test_rao_scott_by_hand():
    # p = 8/12; sum of squared residuals 14/3; v_clu = 3/2 * (14/3) / 144; v_bin = (2/9) / 12; deff = 2.625
    e = rao_scott([(3, 4), (4, 4), (1, 4)])
    assert math.isclose(e.deff, 2.625) and math.isclose(e.n_eff, 12 / 2.625) and math.isclose(e.x_eff, 8 / 2.625)


def test_newcombe_interval_by_hand_and_alpha_levels():
    gate = [(7, 8)] * 12 + [(8, 8)] * 12
    text = [(6, 8)] * 12 + [(8, 8)] * 12
    g, t = rao_scott(gate), rao_scott(text)
    res = compare_default(gate, text)
    exp95 = _newcombe(g.x_eff, g.n_eff, t.x_eff, t.n_eff, ALPHA_SUP)
    exp_eq = _newcombe(g.x_eff, g.n_eff, t.x_eff, t.n_eff, 2 * ALPHA_EQ_SIDE)
    assert all(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12) for a, b in zip(res["ci95"], exp95))
    assert all(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12) for a, b in zip(res["ci_eq"], exp_eq))


def test_registered_alpha_matches_the_calibration():
    calib = json.loads((ROOT / "analysis" / "power_v3_results.json").read_text(encoding="utf-8"))
    assert math.isclose(ALPHA_EQ_SIDE, calib["default"]["alpha_eq_side"])
    assert ALPHA_SUP == 0.05 and ALPHA_NI == 0.05 and DELTA_EQ == 0.10 and DELTA_NI == 0.10 and ALPHA_H1B == 0.025


def test_h2_reads_the_two_sided_95_interval():
    gate = [(7, 8)] * 24
    text = [(8, 8)] * 24
    lower = noninferior(gate, text)["lower"]
    assert math.isclose(lower, newcombe_rs(gate, text, 0.05)[1])
    assert not math.isclose(lower, newcombe_rs(gate, text, 0.10)[1])


def test_mantel_haenszel_variance_and_interval_by_hand():
    strata = [(10, 10, 5, 10), (10, 10, 10, 10)]
    rd, se = mantel_haenszel_rd(strata)
    assert math.isclose(se, math.sqrt(25 * 0.25 / 10) / 10)                # w = 5; only stratum 1 varies
    lo, hi = stratified_exact(strata)["ci95"]
    z = NormalDist().inv_cdf(0.975)
    assert math.isclose(lo, rd - z * se) and math.isclose(hi, rd + z * se)


def test_superiority_is_checked_before_equivalence():
    res = compare_default([(100, 100)] * 24, [(95, 100)] * 24)
    assert res["superior"] and res["equivalent"] and res["outcome"] == "superiority"


def test_empty_arm_strata_are_skipped():
    res = stratified_exact([(3, 4, 2, 4), (0, 0, 2, 4)])
    assert 0 < res["p_one_sided"] <= 1 and math.isclose(res["rd_mh"], 0.25)
