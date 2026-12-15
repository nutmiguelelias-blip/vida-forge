from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

from scripts.integer_cut import calculate, agrees, PROJECTION, CENTER, loss, FOUR


def test_all_observable_blocks():
    report = calculate()
    checked = {tuple(r["p"]) for r in report["feasible"]}
    independent = set()
    for total in (3,4,5):
        for top in range((total+1)//2):
            bottom = total-top
            for a,c in product(range(top+1),range(bottom+1)):
                independent.add((a,top-a,c,bottom-c))
    assert independent==checked
    assert report["min_sum"]==6 and report["min_worst"]==2
    assert report["least_fractional_gain"]==0.25
    assert [loss(CENTER,x) for x in FOUR]==[1]*4
    assert [loss(PROJECTION,x) for x in FOUR]==[F(3,4)]*4
    assert [loss(FOUR[0],x) for x in FOUR]==[0,2,2,2]
    assert agrees(PROJECTION) and not agrees(CENTER)
    saved=Path(__file__).resolve().parents[1]/"results/sequence/rounding/integer.json"
    assert json.loads(json.dumps(report))==json.loads(saved.read_text(encoding="utf8"))


def test_integer_cut_declarations():
    root = Path(__file__).resolve().parents[1]/"formal"
    s = (root/"IntegerCut.lean").read_text(encoding="utf8")
    axioms = (root/"integer-cut-axioms.txt").read_text(encoding="utf8")
    assert s.count("#print axioms")==7
    assert axioms.count("'Vida.IntegerCut.")==7 and "sorryAx" not in axioms
    assert axioms.count("does not depend on any axioms")==3
