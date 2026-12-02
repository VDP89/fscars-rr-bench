"""Estimators of the revised protocol: definitions at the ceiling, design-effect floor, decision outcomes,
exact stratified test against a brute-force enumeration, Mantel-Haenszel risk difference."""
import itertools
import math

import pytest

pytest.importorskip("statsmodels")

from analysis.estimators import (compare_default, mantel_haenszel_rd, noninferior, rao_scott,  # noqa: E402
                                 stratified_exact)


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
