"""Pruebas de una comprobación posterior al examen. No leen las imágenes."""
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path

import pytest

from review.credit_bounds import bracket
from review.cluster_sensitivity import run

ROOT = Path(__file__).resolve().parents[1]/"results"


@pytest.mark.parametrize("values", [(0,), (1,), (-41,8), (100,10,-3),
                                     (-35,0,3,16), (31,-11,4,-4,2),
                                     (4,4,-4,-4,8,0)])
@pytest.mark.parametrize("step", [1,2,4,13])
def test_sandwich(values,step):
    r = bracket(values,step,unit=1<<20)
    n = len(values)
    # Comparación directa de las n^n secuencias, incluidos empates y signos.
    reference = Fraction(sum(sum(draw)>0 for draw in product(values,repeat=n)),n**n)
    assert Fraction(r["lower"],r["unit"]) <= reference <= Fraction(r["upper"],r["unit"])


def test_invalid_sampling_ranges():
    for values, step, unit in (([],1,1),([1,2.5],1,1),([1,2],0,1),([1,2],1,1<<63)):
        with pytest.raises(ValueError):
            bracket(values,step,unit)


def test_credits_and_primary_point_estimate():
    r=run()
    assert r["credits"]==63 and r["images"]==80 and r["groups"]==8
    original=json.loads((ROOT/"wave"/"summary.json").read_text(encoding="utf8"))["main"]
    assert math.isclose(r["main"]["wave_vs_edge"],original["vs_edge"]["wave"]["pct"]["value"])
    assert r["by_credit"]["full_vs_gray"]==[0,0]
    assert r["drop_one_credit"]["full_vs_edge"]["minimum"]>20
