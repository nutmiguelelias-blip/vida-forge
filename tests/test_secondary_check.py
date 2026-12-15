import numpy as np
import pytest
from review.secondary_check import STRATA,pairs,paired,squared
from scripts.wave_score import METHODS
from scripts.seq_alert import analyze,SIZES,ORDER
from scripts.digital_score import KINDS,score_table


def test_reviewer_builds_independent_resample_and_checks_the_selection():
    groups=[g for g in STRATA for _ in range(10)]
    rng=np.random.default_rng(310)
    names=list(map(str,range(80)))
    values={k:rng.uniform(1,400,size=80) for k in (*KINDS,*METHODS)}
    expected=score_table(values,names,groups,2500)
    index=pairs(groups,2500)
    for v in expected["pools"].values():
        paired(values["full"],[values[k] for k in v["members"]],index,v)
    expected["contrasts"]["edge"]["pct"]["lo"]+=.01
    with pytest.raises(ValueError):
        paired(values["full"],[values["edge"]],index,expected["contrasts"]["edge"])


def test_error_landscape_and_posterior_ranking():
    a=np.zeros((256,256,3),np.uint8)
    b=a.copy()
    b[0,0,1]=255
    b[1,1,2]=20
    b[0,2,2]=1
    assert np.array_equal(squared(a,b)[:3],[255**2+20**2,1,0])
    groups=list(STRATA)
    scores=np.random.default_rng(8809).uniform(.01,200,(8,len(ORDER),len(SIZES)))
    scores[:,:,-1]=130
    recorded=analyze(scores,groups)
    idx=pairs(groups)
    for k in (0,11,23,44,47):
        v=recorded["contrasts"][k]
        j=SIZES.index(v["accepted"])
        x=scores[:,ORDER.index(v["first"]),j]
        y=scores[:,ORDER.index(v["other"]),j] if v["other"]!="all" else scores[:,0,-1]
        paired(x,[y],idx,v)
