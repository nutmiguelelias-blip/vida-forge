from itertools import product
import numpy as np
import pytest

from vida_forge.cut import witness,checked_damage
from vida_forge.window_robust import max_damage
from vida_forge.windows import WindowSensor


@pytest.mark.parametrize("m",[1,2,3])
def test_all_small_cuts(m):
    cube=np.array(list(product(range(m+1),repeat=4)))
    p=np.repeat(cube,len(cube),axis=0)
    q=np.tile(cube,(len(cube),1))
    for y in range(-1,4*m+2):
        value=np.full(len(p),y)
        z,t=witness(p,q,value,m)
        result=checked_damage(p,q,value,z,t,m)
        assert np.array_equal(result,max_damage(p,q,value,sensor=WindowSensor(m,1,1)))


def test_tamper_and_counterexample():
    p=np.array([4]*4)
    q=np.array([5,4,4,4])
    z,t=witness(p,q,18)
    assert checked_damage(p,q,18,z,t)>0
    with pytest.raises(ArithmeticError):
        checked_damage(p,q,18,np.array([17,0,0,0]),t)
    with pytest.raises(ArithmeticError):
        checked_damage(p,q,18,z,32)
    with pytest.raises(ValueError):
        witness(p,q,-2)


def test_general_domain_cuts():
    rng=np.random.default_rng(890332)
    a,b=rng.integers(0,256,(2,4,1200,3,4),dtype=np.uint8)
    y=rng.integers(-1,1022,(4,1200,3))
    z,t=witness(a,b,y)
    assert np.array_equal(checked_damage(a,b,y,z,t),max_damage(a,b,y))


def test_two_examples_in_lean():
    before=np.array([1,4,0,3])
    after=np.full(4,2)
    # Los intervalos de suma originales son más amplios. Para estos dos
    # ejemplos solo queda activa una frontera al recortarlos a radio uno.
    for reading,expected_score,expected_z in ((4,1,[0,4,0,1]),(14,-2,[4,4,1,4])):
        z,t=witness(before,after,reading,4)
        assert t==expected_score and np.array_equal(z,expected_z)
        checked_damage(before,after,reading,z,t,4)
