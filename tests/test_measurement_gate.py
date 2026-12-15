from types import SimpleNamespace
import numpy as np
from PIL import Image
import pytest

from vida_forge.measurement_gate import check_edit,check_outputs
from vida_forge.windows import blocks


def test_sum_repair_and_opaque_input():
    x=Image.new("RGB",(4,2),(4,4,4))
    y=np.full((1,2,3),18,dtype=np.int64)
    p=check_edit(x,y)
    # La proyección 4,4,4,4 a 5,4,4,4 es perjudicial para al menos una verdad.
    assert np.all(p.proposed) and not np.any(p.accepted)
    assert not np.any(p.compatible)
    assert np.array_equal(np.asarray(p.output),np.asarray(x))
    before=np.array(x)
    allow=np.ones((2,4),bool)
    allow[0,0]=False
    z=check_edit(x,np.zeros_like(y),Image.new("RGB",(4,2),(0,0,0)),allow=allow)
    assert np.all(z.accepted[0,1]) and not np.any(z.accepted[0,0])
    assert np.all(np.asarray(z.output)[:,:2]==4) and np.all(np.asarray(z.output)[:,2:]==0)
    assert np.array_equal(before,np.asarray(x))


def test_many_known_truths_and_no_increase_in_accepted_groups():
    rng=np.random.default_rng(31444)
    x=rng.integers(0,256,(128,128,3),dtype=np.uint8)
    noisy=rng.integers(0,256,(128,128,3),dtype=np.uint8)
    y=blocks(x).sum(-1,dtype=np.int64)+rng.integers(-1,2,(64,64,3))
    a=Image.fromarray(noisy)
    p=check_outputs(SimpleNamespace(images=[a]),[y])[0]
    def sse(z):
        return ((blocks(x).astype(int)-blocks(z))**2).sum(-1)
    new=np.asarray(p.output)
    assert np.all(sse(new)<=sse(noisy))
    assert np.all(sse(new)[p.accepted]-sse(noisy)[p.accepted]<=p.loss_bound[p.accepted])
    assert np.any(p.accepted) and p.summary()["bound_total"]<0


def test_errors():
    img=Image.new("RGB",(2,2))
    with pytest.raises(ValueError):
        check_outputs(SimpleNamespace(images=[img]),[])
    with pytest.raises(ValueError):
        check_outputs(SimpleNamespace(images=np.zeros((1,4,4,3))),[np.zeros((2,2,3))])
    with pytest.raises(ValueError):
        check_edit(img,np.ones((1,1,3),float))
    with pytest.raises(ValueError):
        check_edit(img,np.full((1,1,3),1022,dtype=int))
    with pytest.raises(ValueError):
        check_edit(img,np.full((1,1,3),22,dtype=int),allow=np.ones((1,1),bool))
    with pytest.raises(ValueError):
        check_edit(img,np.full((1,1,3),22,dtype=int),candidate=img.convert("L"))


def test_diffusers_compatible_output():
    pytest.importorskip("diffusers")
    from diffusers.pipelines.flux2.pipeline_output import Flux2PipelineOutput
    p=Image.new("RGB",(2,2),(4,4,4))
    y=np.zeros((1,1,3),np.int64)
    result=Flux2PipelineOutput(images=[p])
    accepted=check_outputs(result,[y])[0]
    assert accepted.accepted.all() and accepted.compatible.all()
    assert np.asarray(result.images[0]).min()==4
