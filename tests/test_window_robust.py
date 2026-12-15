import numpy as np
import pytest

from scripts.window_bruteforce import assignments, exhaustive
from vida_forge.window_policy import constrain
from vida_forge.window_robust import certify, max_damage, minimax, risk_map, worst_pair_twice
from vida_forge.windows import WindowSensor, image


def test_enumerated_loss_and_change():
    for m in (1,2):
        r=exhaustive(m)
        assert r["loss_mismatches"]==r["damage_mismatches"]==0
    assert assignments(15)["mismatches"]==0


def test_counterexample_to_rounding():
    y=np.full((1,1,3),18)
    x=image(np.tile([4,5,4,4],(1,1,3,1))).astype(np.uint8)
    p=np.full_like(x,4)
    rounded=constrain(p,y)
    assert ((rounded.astype(float)-x)**2).sum()>((p.astype(float)-x)**2).sum()
    safe,keep,bound=certify(p,rounded,y)
    assert np.array_equal(safe,p) and not keep.any() and (bound>0).all()
    assert risk_map((p,p),y).shape==(1,1)


def test_extrema_not_only_endpoints():
    sensor=WindowSensor(4,3,1)
    p=np.full(4,2)
    # En la banda 1 a 7 el peor caso ocurre en la suma 4.
    assert worst_pair_twice(p,p,4,sensor=sensor)==32
    assert max_damage(p,p,4,sensor=sensor)==0
    with pytest.raises(ValueError):
        worst_pair_twice(p,p,23,sensor=sensor)
    with pytest.raises(ValueError):
        minimax(np.zeros((5,5)),"x",26)


def test_certified_random():
    rng=np.random.default_rng(285)
    p=rng.integers(0,256,(16,16,3),dtype=np.uint8)
    x=rng.integers(0,256,p.shape,dtype=np.uint8)
    y=x.reshape(8,2,8,2,3).sum((1,3),dtype=int)+rng.integers(-1,2,(8,8,3))
    q=constrain(p,y)
    out,accepted,bound=certify(p,q,y)
    def score(v):
        return ((v.astype(int)-x.astype(int))**2).reshape(8,2,8,2,3).sum((1,3))
    assert (score(q)-score(p)<=bound).all()
    assert (score(out)<=score(p)).all()
    assert accepted.any()


@pytest.mark.parametrize("dtype",[np.uint8,np.uint64,np.int64,np.float64])
def test_minimax_handles_unsigned_scores(dtype):
    scores=np.array([[0,1]],dtype=dtype)
    assert np.array_equal(minimax(scores,"unsigned",1),np.array([[False,True]]))
    if dtype==np.uint64:
        top=np.array([[2**63,2**63+1]],dtype=dtype)
        assert minimax(top,"unsigned",1)[0,1]
