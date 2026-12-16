"""Reglas R37 y R38. Se comprueban garantías por cuádrupla de un canal."""
from itertools import permutations
import json

import numpy as np
import pytest

from review.safe_finite import report
from review.band_finite import exhaustive
from scripts.rounding_decisions import ROOT
from vida_forge.safe_rounding import round_safe, alternatives, safe_rgb
from vida_forge.safe_band import inside_band, protect_rgb
from vida_forge.window_robust import max_damage
from vida_forge.windows import WindowSensor, blocks


def test_replay_cubes_and_known_counterexample():
    source = ROOT / "results"
    assert report() == json.loads((source / "rounding-safe/finite.json").read_bytes())
    expected = json.loads((source / "rounding-band/finite.json").read_bytes())
    assert exhaustive(5) == expected["rows"][4]


@pytest.mark.parametrize("m", [4, 5, 16, 64, 255])
def test_random_cases_include_edges_and_reflections(m):
    rng = np.random.default_rng(11419 + m)
    sensor = WindowSensor(m, 1, 1)
    p = rng.integers(0, m + 1, size=(4096, 4))
    y = rng.integers(-1, 4*m + 2, size=len(p))
    y[:4] = [-1, 0, 4*m, 4*m+1]
    p[4:20, 0] = m
    p[20:36, 1] = 0
    options = alternatives(p, y, sensor=sensor)
    result = inside_band(p, y, sensor=sensor)
    flipped = inside_band(m - p, 4*m-y, sensor=sensor)
    assert np.array_equal(result.prudent.values, m - flipped.prudent.values)
    assert np.array_equal(result.forced.values, m - flipped.forced.values)
    assert np.array_equal(result.feasible, flipped.feasible)
    common = options["common"]
    for item in [*options.values(), result.prudent, result.forced]:
        z = item.values
        worst = max_damage(p, z, y, sensor=sensor)
        assert np.array_equal(worst, item.worst_change)
        assert np.array_equal(np.abs(z.astype(int).sum(-1)-y) <= 1, item.compatible)
        assert np.all(common.worst_change <= worst)
        assert np.all(~item.compatible | (result.forced.worst_change <= worst))
    d = np.minimum(common.values.min(-1), m - common.values.max(-1)).astype(int)
    cost = np.where(common.compatible, 0, 1+2*d)
    assert np.array_equal(result.forced.worst_change, common.worst_change+cost)
    assert np.array_equal(result.feasible, result.prudent.compatible)
    assert np.all(~options["hybrid"].compatible | result.feasible)
    assert np.all(result.prudent.worst_change <= 0)
    assert result.forced.compatible.all()


def test_six_levels_reject_generalizing_the_three_small_checks():
    # Las cuádruplas se ordenan solo en el control exhaustivo. En la biblioteca
    # el índice de desempate se refiere a la orientación original.
    s = WindowSensor(5, 1, 1)
    prior = alternatives([2]*4, 14, sensor=s)
    both = inside_band([2]*4, 14, sensor=s)
    assert prior["hybrid"].values.tolist() == [3]*4
    assert not prior["hybrid"].compatible
    assert prior["balanced"].worst_change == 1
    assert both.forced.values.tolist() == [3,4,4,4]
    assert both.feasible and both.prudent.worst_change == -1


def test_paper_case_impossible_and_dark_scene():
    p = np.full((2, 2, 3), 4, dtype=np.uint8)
    y = np.array([[[18, 0, 19]]])
    z, cases = protect_rgb(p, y)
    assert cases.feasible.tolist() == [[[False, True, True]]]
    assert cases.forced.worst_change.tolist() == [[[9, -56, 0]]]
    assert cases.prudent.worst_change.tolist() == [[[0, -56, 0]]]
    assert np.all(z[:,:,0] == 4) and np.all(z[:,:,1] == 0) and np.all(z[:,:,2] == 5)
    assert np.all(p == 4)
    out, decision = safe_rgb(p, y)
    assert np.array_equal(blocks(out), decision.values)
    assert np.array_equal(out, z)


def test_permutation_preserves_cost_and_ties_preserve_first_bound():
    x = np.array(list(permutations([1, 17, 32, 180])))
    for s in (0, 38, 215, 227, 232, 234, 268, 712, 1021):
        y = np.repeat(s, len(x))
        decisions = inside_band(x, y)
        assert np.ptp(decisions.forced.worst_change) == 0
        assert np.ptp(decisions.prudent.worst_change) == 0
        assert np.array_equal(round_safe(x, y).worst_change, round_safe(x, y, ties="down").worst_change)


def test_invalid_data_does_not_silently_change_the_contract():
    for x,y in [([0]*3,1), ([],0), (np.zeros((0,4),int),np.array([],int)),
                ([0]*4,1022), ([1.,2.,3.,4.],1), ([-1]*4,0), ([256]*4,3),
                ([0]*4,1.5), ([1]*4, np.uint64(2**63))]:
        with pytest.raises(ValueError):
            inside_band(x, y)
    with pytest.raises(ValueError):
        inside_band([0]*4,1,sensor=WindowSensor(255,0,1))
    with pytest.raises(ValueError):
        round_safe([5]*4,23,ties="arbitrary")
