from fractions import Fraction

import numpy as np
import pytest

from scripts.chroma_pairs import AXES, DETAIL, originals, decode, encode, exercise


def test_two_orders_and_reversals_are_compatible():
    x = originals(AXES[0])
    assert len(np.unique(x.reshape(6,-1),axis=0))==6
    assert np.all(x.sum(-1)==480)
    assert np.all((x[:3]+x[:2:-1])==240)
    assert not DETAIL.sum(axis=1).any()
    one = np.repeat(x[0:1],16,axis=0)
    other = 240-one
    assert int(encode(one)[0]^encode(other)[0]) == (1<<14)-1
    assert encode(one*0+120)[0]==16384


def test_protected_results_and_false_rotation():
    result = exercise()
    case = result["cases"]
    assert result["data_cases"] + result["abstention_cases"]==49155
    assert case["red_green"]["applied_sse"]==[34136]
    assert Fraction(case["red_green"]["mse_fraction"]) == Fraction(14*34136+2*51200,16*12)
    assert case["red_green"]["edge_mse"] == pytest.approx(51200/12*(1-1638/16384))
    assert case["gray"]["abstained"]==1024 and case["gray"]["reduction_pct"] is None
    for other in ("red_blue","green_blue"):
        assert case[other]["proposed_mse"]>case[other]["edge_mse"]


def test_invalid_word_or_observation():
    with pytest.raises(ValueError):
        decode(np.array([49155]),np.full((16,3),480))
    with pytest.raises(ValueError):
        decode(np.array([1234]),np.full((16,3),478))
