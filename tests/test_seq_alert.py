import numpy as np
import pytest

from scripts.seq_alert import second_moments,orderings,analyze,SIZES,ORDER
from scripts.wave_score import FAMILIES
from vida_forge.sequence import N, SAMPLES
from vida_forge.window_policy import named_seed


def test_total_second_moment_reproduces_decomposition():
    rng=np.random.default_rng(8189)
    d=rng.integers(-80,81,(87,SAMPLES,12),dtype=np.int16)
    alive=rng.random((87,SAMPLES))>.47
    alive[:,0]=True
    alive[0,1:]=False
    u,m,l=second_moments(d,alive)
    assert u[0]==0 and m[0]==l[0] and l[0]>0
    for i,z in enumerate(d):
        y=z[alive[i]].astype(float)
        assert u[i]==pytest.approx(y.var(axis=0).sum())
        assert m[i]==pytest.approx((y*y).sum(1).mean())
        assert l[i]==pytest.approx(np.square(y.mean(0)).sum())


def test_tie_uses_identical_random_order():
    key="check"
    paths=orderings(key,np.zeros((4,N)))
    perm=np.random.default_rng(named_seed("alert",key)).permutation(N)
    for k,a in paths.items():
        assert np.array_equal(a,perm if k=="random" or k.endswith("_tied") else np.arange(N))
    with pytest.raises(ValueError):
        orderings(key,np.ones((4,N)))


def test_synthetic_coverage_preserves_the_whole_image():
    x=np.full((8,len(ORDER),len(SIZES)),50.,dtype=float)
    x[:,1,0]=25.
    out=analyze(x,list(FAMILIES))
    assert out["contrasts"][0]["pct"]["value"]==50.
    assert out["contrasts"][-1]["pct"]["value"]==0
    x[0,1,-1]=40.
    with pytest.raises(ValueError):
        analyze(x,list(FAMILIES))
