import numpy as np
import pytest

from vida_forge.windows import blocks, image
from vida_forge.window_policy import (SENSOR, constrain, fixed_clip, guidance_map, select,
                                     pack, unpack, apply_reply, POLICIES)


def data():
    rng=np.random.default_rng(69441)
    x=rng.integers(0,256,(64,64,3),dtype=np.uint8)
    p=rng.integers(0,256,(64,64,3),dtype=np.uint8)
    x[:8]=0
    x[-6:]=255
    p[:3]=255
    p[-4:]=0
    y=SENSOR.primary(blocks(x))+rng.integers(-1,2,(32,32,3))
    return x,p,y


def test_feasibility_inequality_and_safe_clip():
    x,p,y=data()
    corrected=constrain(p,y,integer=False)
    before=(blocks(p).astype(float)-blocks(x))**2
    after=(blocks(corrected)-blocks(x))**2
    movement=(blocks(corrected)-blocks(p))**2
    assert np.all((after+movement).sum(-1)<=before.sum(-1)+1e-7)
    result=constrain(p,y,integer=True)
    assert result.dtype==np.uint8
    assert np.all(abs(SENSOR.primary(blocks(result))-y)<=1)
    assert np.array_equal(constrain(result,y),result)
    assert np.array_equal(constrain(x,y),x)
    assert np.all((blocks(fixed_clip(p,y)).astype(float)-blocks(x))**2 <= before)
    assert np.array_equal(image(blocks(x)),x)


def test_rounding_can_increase_error():
    # Una sola unidad para una suma mínima. El desempate puede ponerla en otro píxel.
    x=np.zeros((2,2,3),np.uint8)
    x[1,1]=1
    p=np.zeros_like(x)
    y=np.full((1,1,3),2)
    c=constrain(p,y,integer=False)
    d=constrain(p,y)
    assert np.mean((c-x)**2)<np.mean(x**2)<np.mean((d.astype(float)-x)**2)


def test_same_charge_and_only_mask_changes():
    x,p,y=data()
    z=SENSOR.auxiliary(blocks(x))
    a=constrain(p,y)
    b=constrain(np.flip(p,0),y)
    masks=select(y,"scene-1",(a,b),102)
    again=select(y,"scene-1",(b,a),102)
    assert tuple(masks)==POLICIES
    for k,mask in masks.items():
        assert np.array_equal(again[k],mask)
        assert mask.sum()==102
        assert np.array_equal(unpack(pack(mask,1),mask.shape,1),mask)
        reply=pack(z[mask]+2,27)
        assert len(reply)==(102*81+7)//8
        recovered=apply_reply(a,y,mask,reply)
        assert np.array_equal(blocks(recovered)[mask],blocks(x)[mask])
        assert np.array_equal(blocks(recovered)[~mask],blocks(a)[~mask])


def test_tied_gains_and_shuffled_histogram():
    _,_,y=data()
    scores=guidance_map(y)
    perm=guidance_map(y,kind="shuffle",seed=123)
    assert np.allclose(scores.mean(),.25)
    assert (scores!=perm).any() and np.array_equal(np.sort(scores.ravel()),np.sort(perm.ravel()))
    assert np.all(guidance_map(y*0+501)==.25)
    assert np.all(guidance_map(y,kind="uniform")==.25)


def test_rejects_packet_errors():
    with pytest.raises(ValueError):
        pack(np.array([1024]),10)
    with pytest.raises(ValueError):
        unpack(bytes([1]),(1,),1)
    with pytest.raises(ValueError):
        unpack(b"",(8,),1)
    x,p,y=data()
    with pytest.raises(ValueError):
        constrain(p,y+5000)
    with pytest.raises(ValueError):
        select(y,"scene",(x,p),9999)
