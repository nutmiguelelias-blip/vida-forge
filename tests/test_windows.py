"""Pruebas de independencia y exhaustividad de la ley de ventanas."""
from itertools import product

import numpy as np
import pytest
from vida_forge.windows import WindowSensor, blocks, image
from vida_forge.ticket import FiberCodec


@pytest.mark.parametrize("m", [1, 2, 3, 7])
@pytest.mark.parametrize("r,e", [(0,0),(1,0),(0,1),(1,1),(2,3)])
def test_complete_interval(m,r,e):
    sensor=WindowSensor(m,r,e)
    xs=np.asarray(sorted(product(range(m+1),repeat=4),key=sum))
    totals=np.asarray([sum(x) for x in xs])
    assert np.array_equal(sensor.primary(xs),totals)
    assert np.array_equal(sensor.rank(xs),np.arange(len(xs)))
    assert np.array_equal(sensor.unrank(np.arange(len(xs))),xs)
    sizes=[]
    for v in range(-r,4*m+r+1):
        size=int(np.count_nonzero(abs(totals-v)<=r))
        sizes.append(size)
        assert sensor.count(v)==size
    assert sensor.peak[1]==max(sizes)
    assert sensor.levels==(2*e+1)*max(sizes)
    channel=sensor.auxiliary(xs)
    assert int(channel.min())==0 and int(channel.max())+2*e+1==sensor.levels
    for dr,de in product(range(-r,r+1),range(-e,e+1)):
        assert np.array_equal(sensor.recover(totals+dr,channel+de),xs)
    for v in range(-r,4*m+r+1):
        z=channel[abs(totals-v)<=r]
        assert len(np.unique(z))==len(z)


def test_eight_bit_numbers_and_global_local_distinction():
    for r,e,levels,bits in [(0,0,11184896,(10,24)),(0,1,33554688,(10,26)),(1,1,100662528,(10,27))]:
        s=WindowSensor(255,r,e)
        assert s.bits==bits
        assert s.levels==levels
        if r==1:
            assert s.peak==(509,33554176)
            assert s.count(-1)==s.count(1021)==1
            assert s.count(0)==5
            assert s.count(510)==33554176
            assert s.log_volume([-1,1021,-1])==0.
            assert s.log_volume([510,510,510])>74.9
    c=FiberCodec("S")
    assert [c.count((i,)) for i in [509,510,511]]==[11184640,11184896,11184640]
    assert 2**25+256==WindowSensor(255,0,1).levels


def test_boundary_cycle_and_image():
    rng=np.random.default_rng(15087)
    sample=rng.integers(0,256,(64,92,3),dtype=np.uint8)
    assert np.array_equal(image(blocks(sample)),sample)
    sensor=WindowSensor()
    rank=np.array([0,1,sensor.peak[1]-1,sensor.peak[1],sensor.peak[1]+1,2**32-1])
    assert np.array_equal(sensor.rank(sensor.unrank(rank)),rank)
    x=blocks(sample)
    observed=sensor.primary(x)+rng.integers(-1,2,x.shape[:-1])
    z=sensor.auxiliary(x)+rng.integers(-1,2,x.shape[:-1])
    assert np.array_equal(sensor.recover(observed,z),x)
    a=sensor.uniform_draw(observed,rng)
    b=sensor.uniform_draw(observed,rng)
    assert np.any(a!=b)
    assert np.max(abs(sensor.primary(a)-observed))<=1


def test_failure_and_integer_domain():
    s=WindowSensor()
    for op in (lambda:s.recover(-1,3),lambda:s.recover(0,s.levels),lambda:s.recover([0],1),
               lambda:s.count(-2),lambda:s.count(1022),lambda:s.primary([0,0,1]),
               lambda:s.unrank(2**32),lambda:s.rank([0,0.,0,1]),lambda:WindowSensor(256),
               lambda:s.count(np.array([2**63+1],dtype=np.uint64))):
        with pytest.raises(ValueError):
            op()


def test_no_guess_deserves_credit_for_the_diagonal():
    c=FiberCodec("C",1)
    x,y=(1,0,0,1),(0,1,1,0)
    assert c.measure(x)==c.measure(y)==(2,1,1)
    assert c.count((2,1,1))==2 and c.lengths([(2,1,1)])==(1,1)
    assert c.rank(x)[2]!=c.rank(y)[2]
    assert c.unrank((2,1,1),0)==y and c.unrank((2,1,1),1)==x
