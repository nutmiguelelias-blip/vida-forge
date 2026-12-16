"""Pruebas del replicador de R39 y las garantías complementarias."""
from itertools import product
import hashlib
import json
from pathlib import Path
import numpy as np
import pytest

from scripts.fresh39.cotas import extreme_pair, min_ratio
from vida_forge.safe_band import inside_band
from vida_forge.window_policy import constrain
from vida_forge.window_robust import certify, max_damage
from vida_forge.windows import blocks

ROOT=Path(__file__).resolve().parents[1]


def test_frozen_selection_and_readers():
    d=ROOT/"results/fresh39"
    src=ROOT/"scripts/fresh39"
    def digest(f):
        return hashlib.sha256(f.read_bytes()).hexdigest()
    sample=json.loads((d/"sample.json").read_bytes())
    commitment=json.loads((d/"commitment.json").read_bytes())
    dec=json.loads((d/"decisions.json").read_bytes())
    obs=json.loads((d/"readers.json").read_bytes())
    assert obs["decision_rules"]==digest(d/"decisions.json")
    assert dec["preparation"]==digest(d/"commitment.json")
    assert obs["sample"]==dec["data_sha256"]==digest(d/"sample.json")
    assert sum(sample["by_group"].values())==sample["n"]==sample["authors"]==144
    assert sample["prior_pairs"]==184*144 and sample["within_pairs"]==144*143//2
    assert min(sample["minimum_prior"],sample["minimum_within"])>sample["threshold"]
    for record in (commitment["files"],dec["backend"],obs["code"]):
        for n,h in record.items():
            p=(ROOT if "/" in n else src)/n
            assert digest(p)==h, n


def test_original_candidates_judged_against_the_same_truth():
    # Cada realización puede errar en un sentido. No se permite adaptar la
    # verdad a cada una, pues la medición es la misma.
    before=np.array([[1,0,0,0],[0,1,0,0]])
    after=before[::-1]
    joint=extreme_pair(before,after,1,0,1,1)
    assert joint.reference_sse==joint.candidate_sse
    assert joint.residual(0,1)==0


def test_vertex_bound_by_full_search():
    rng=np.random.default_rng(38456)
    for m in range(1,5):
        x=np.array(list(product(range(m+1),repeat=4)))
        for y in range(-1,4*m+2):
            valid=x[abs(x.sum(-1)-y)<=1]
            p,q=rng.integers(0,m+1,(2,2,4))
            for num,den in ((0,1),(955,10000),(1,1)):
                result=extreme_pair(p,q,y,num,den,m)
                a=((valid[:,None,:]-p[None,:,:])**2).sum((1,2))
                b=((valid[:,None,:]-q[None,:,:])**2).sum((1,2))
                assert result.residual(num,den)==((den-num)*a-den*b).min()
                assert abs(int(result.witness.sum())-y)<=1


def test_ratio_reaches_its_claimed_threshold_or_returns_a_counterexample():
    # Varios perfiles de pérdida con una regla común para comparar el
    # numerador y el denominador de una reducción relativa.
    frontier=[(121,100),(220,193),(700,658)]
    def score(n,d):
        i=min(range(3),key=lambda j:(d-n)*frontier[j][0]-d*frontier[j][1])
        return (*frontier[i],str(i))
    r=min_ratio(score)
    assert r["exact"] and r["pct"]==6
    assert r["trace"][-1]["signed_residual"]=="0"
    neg=min_ratio(lambda n,d: (10,11,"test"))
    assert not neg["exact"] and neg["adverse_pct"]==-10
    with pytest.raises(ValueError):min_ratio(lambda n,d: (0,0,"test"))


def test_integer_arithmetic_and_validation():
    p=np.zeros((2,4),np.uint8)
    for bad in [(-1,1),(2,1),(0,0),(1,4_000_000_000_000)]:
        with pytest.raises(ValueError):extreme_pair(p,p,5,*bad)
    for y in [-2,1022,3.2]:
        with pytest.raises(ValueError):extreme_pair(p,p,y,1,2)
    with pytest.raises(ValueError):extreme_pair(p[:1],p,5,1,2)
    with pytest.raises(ValueError):extreme_pair(p,p,5,1,2,0)
    for y in [-1,0,505,1020,1021]:
        d=3_700_000_000_000
        res=extreme_pair(p,255-p,y,d-1,d)
        assert res.residual(d-1,d)==res.reference_sse-d*res.candidate_sse


def test_cascade_coverage_fixed_point_and_safety():
    rng=np.random.default_rng(406142)
    x=rng.integers(0,256,(72,62,3),dtype=np.uint8)
    p=rng.integers(0,256,x.shape,dtype=np.uint8)
    y=blocks(x).sum(-1,dtype=np.int64)+rng.integers(-1,2,(36,31,3))
    g=certify(p,constrain(p,y),y)[0]
    a=inside_band(blocks(p),y).prudent
    c=inside_band(blocks(g),y).prudent
    held=(blocks(p)==blocks(g)).all(-1)
    assert np.array_equal(c.values,np.where(held[...,None],a.values,blocks(g)))
    assert np.array_equal(a.compatible,c.compatible)
    for z in (a,c):
        assert (max_damage(blocks(p),z.values,y)<=0).all()
        assert np.array_equal(z.values,inside_band(z.values,y).prudent.values)
    assert (max_damage(blocks(g),c.values,y)<=0).all()


def test_unchanged_and_reflected_edge_conditions():
    p=np.array([[0,0,0,0],[255]*4,[13,50,100,245],[5,2,2,1]])
    for y in ([0,1020,408,10],[-1,1021,409,9]):
        a=inside_band(p,np.array(y)).prudent
        assert (a.values==p).all()
        assert a.compatible.all()


def test_reading_seven_teaching_example():
    from scripts.fresh39.siete import control
    from scripts.fresh39.ejemplo import render
    assert control()==json.loads((ROOT/"results/fresh39/example-seven.json").read_bytes())
    result=control()
    assert (result["n"],result["previous_wins"],result["direct_wins"],result["ties"])==(369,120,189,60)
    assert render()==(ROOT/"web/lectura7.html").read_text(encoding="utf8")
    assert [r["old"]-r["new"] for r in result["examples"]]==[-2,2]


def test_known_comparator_uses_the_same_rounded_images():
    z=json.loads((ROOT/"results/fresh39/reference-check.json").read_bytes())
    assert z["unchanged"] and z["compared_losses"]==256
    assert len(z["matching_images"])==9 and set(z["matching_images"].values())=={32}
    previous=json.loads((ROOT/"results/rounding-band/summary.json").read_bytes())
    assert abs(z["old_pct"]-previous["samples"]["photos"]["protected"]["paired"]["prudent-certified"]["pct"])<1e-10
