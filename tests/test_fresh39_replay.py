"""Pruebas del recálculo público con una cohorte totalmente artificial."""
from fractions import Fraction
from pathlib import Path
import json
import numpy as np
import pytest
from scripts.fresh39.desde_cero import totals, estimate, interval, gain, calculate
from scripts.fresh39.resumen import counts, SEED

def invented():
    rows=[]
    population=[]
    labels={("prudent" if k==1 else "certified" if k==3 else "v"+str(k)):f"C{k:02d}" for k in range(11)}
    for i in range(144):
        rid=f"{i:024x}"
        population.append(dict(id=rid,group=str(i%12)))
        for k in range(11):
            for j in range(2):
                rows.append(dict(id=rid,code="C%02d"%k,replica=str(j),
                                 sse=str(1+i*7+(i%9)*k*(4-j))))
    return rows,labels,population

def test_fraction_and_inequalities():
    assert gain(9045,10000)==Fraction(955,100)
    for candidate in (9044,9045,9046):
        q=estimate([("g","a",candidate,10000)])
        assert q["point_at_least_955"]==(candidate<=9045)
        iv=interval([("g","a",candidate,10000)],draws=261)
        assert iv["decision"]==("meets" if candidate<=9045 else "below")
    assert interval([("x","x",0,1)],draws=100)["ci"]==[100.,100.]

def test_table_guards_and_bootstrap():
    data,mapping,meta=invented()
    paired=totals(reversed(data),mapping,list(reversed(meta)))
    assert len(paired)==144
    stage=estimate(paired)
    direct=interval(paired,draws=5000)
    weights=counts([t[1] for t in paired],[t[0] for t in paired],SEED,draws=5000)
    a,b=np.asarray([t[2:] for t in paired],dtype=float).T/393216
    boot=100*(1-(weights@a)/(weights@b))
    assert np.allclose(np.percentile(boot,[2.5,97.5]),direct["ci"],rtol=0,atol=1e-10)
    assert stage["pct"]==pytest.approx(100*(1-a.mean()/b.mean()))
    for changed in (data[:-1],data+[data[-1]],data[:-1]+[dict(data[-1],sse="-1")],
                    data[:-1]+[dict(data[-1],code="unknown")]):
        with pytest.raises(ValueError):
            totals(changed,mapping,meta)

def test_integrity_when_the_study_has_been_released():
    folder=Path(__file__).resolve().parents[1]/"results/fresh39"
    if not (folder/"summary.json").exists():
        pytest.skip("Se necesita la entrega publicada")
    ref=json.loads((folder/"summary.json").read_bytes())["primary"]
    data=calculate(folder,False)
    for k in ("wins","ties","losses","photos"):
        assert ref[k]==data[k]
    assert data["pct"]==pytest.approx(ref["pct"],abs=1e-10)
