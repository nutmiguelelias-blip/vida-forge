from itertools import product
from types import SimpleNamespace

import numpy as np
import pytest

from vida_forge.sequence import AXES, N, SAMPLES
from vida_forge.sequence_rounding import choose, options, failures, repair
from vida_forge.windows import blocks


def test_corners_of_a_fractional_mean():
    mean_times_three = np.array([0,1,2,4,7,0,76,32,0,12,98,255*3])
    obtained = options(mean_times_three,3)
    values = [set((n//3,(n+2)//3)) for n in mean_times_three]
    assert set(map(tuple,obtained.tolist()))==set(product(*values))


def test_choose_against_independent_search():
    rng = np.random.default_rng(70031)
    for _ in range(16):
        one = rng.integers(10,245,size=12)
        two = one.copy()
        for j in range(3):
            two[4*j:4*j+4] += rng.choice([-1,1])*np.array([1,-1,0,0])
        x = np.stack((one,two))
        thresholds = x @ AXES.T
        cut = thresholds.min(0)
        axis = np.arange(16)
        y = one.reshape(3,4).sum(1)
        result,_,_ = choose(x,y,axis,cut,np.ones(16,bool))
        candidates = product(*(set((t//2,(t+1)//2)) for t in one+two))
        def ok(z):
            return all(abs(sum(z[4*j:4*j+4])-y[j])<=1 for j in range(3)) and all(
                sum(a*b for a,b in zip(w,z,strict=True))>=c for w,c in zip(AXES,cut,strict=True))
        possible = [q for q in candidates if ok(q)]+[tuple(one),tuple(two)]
        winner = min((sum((2*np.array(z)-one-two)**2),z) for z in possible)
        assert tuple(result)==winner[1]


def test_contradictions_of_rounding_and_padding():
    x = np.full((256,256,3),120,np.uint8)
    y = blocks(x).sum(-1,dtype=np.int64)
    # El patrón permitido tiene contraste rojo horizontal positivo en la primera esquina.
    d = np.zeros((N,SAMPLES,12),dtype=np.int16)
    d[0,:8,:2] = (1,-1)
    d[0,8:,:2] = (-1,1)
    q = np.array([[0,1,1],[0,0,8191]],np.int64)
    wire = SimpleNamespace(replay=[(q,np.array([True,False]))])
    z,record = repair(x,y,x,d,wire)
    assert record["after_round"]==1 and record["corrected"]==0 and record["changed"]==1
    assert np.array_equal(z[0,:2,0],[121,119])
    assert not (z[2:]!=x[2:]).any()
    assert record["extra_bytes"]==0
    repeat,check = repair(z,y,x,d,wire)
    assert np.array_equal(repeat,z) and check["changed"]==0
    with pytest.raises(ValueError):
        repair(x,y,x,d*0,wire)


def test_integer_comparison_is_exact_at_boundary():
    q = np.array([[0,1,2],[0,1,3],[0,1,1]])
    z = np.zeros((1,12),dtype=np.int64)
    z[0,0] = 6
    assert not failures(z,q,np.array([True,False,True]),np.array([3])).any()
