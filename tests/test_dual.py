from itertools import product
import json
from pathlib import Path
import pytest

from scripts.dual_study import binary, one_error
from vida_forge.coded import Probe
from vida_forge.dual_reading import DualProbe, direct_collision

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("m", [1, 2, 3, 5])
@pytest.mark.parametrize("r,e", [(0,0), (0,1), (1,0), (1,1), (1,2), (2,1)])
def test_two_reading_noise_exhaustive(m,r,e):
    p = DualProbe(m,r,e)
    for x in product(range(m+1), repeat=4):
        total, weighted = p.observe(x)
        assert weighted == (2*e+1)*((2*r+1)*p.base.observe(x)[1]+total)
        for i, j in product(range(-r,r+1), range(-e,e+1)):
            assert p.recover(total+i, weighted+j) == x


def test_no_offset_normalization_for_two_errors():
    assert direct_collision((9,15,18,21),1,1,1) is None
    assert direct_collision((0,6,9,12),1,1,1)
    assert direct_collision((0,3,6,12),1,0,1) is None
    assert direct_collision((0,3,6,12),1,1,1)
    assert binary()["optimum"] == 21
    assert DualProbe(1).mask[-1] == 39


def test_widths_and_control():
    p = DualProbe()
    assert p.mask == (3,1146,2307,443523)
    assert p.widths == (10,27)
    for x in ((0,1,192,0),(192,0,0,1),(255,255,255,255),(0,0,0,0)):
        s,w = p.observe(x)
        for i,j in product(range(-1,2), repeat=2):
            assert p.recover(s+i,w+j) == x
    single = Probe()
    x = (0,1,192,0)
    s,w = single.observe(x)
    assert single.recover(s+1,w) != x


def test_small_search_matches_published():
    rows=json.loads((ROOT/"results/dual.json").read_text(encoding="utf8"))["search"]
    for r in rows:
        if r["M"]<=5:
            result=binary() if r["r"] else one_error(r["M"],r["e"])
            assert json.loads(json.dumps(result))==r


def test_range_failures():
    with pytest.raises(ValueError):
        DualProbe(2, -1, 1)
    with pytest.raises(ValueError):
        DualProbe().observe((256,0,0,0))
    with pytest.raises(ValueError):
        DualProbe().recover(7, None)
    with pytest.raises(ValueError):
        DualProbe().recover(99999999, -99999999)
