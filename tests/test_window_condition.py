"""Lecturas sintéticas, sin consultar escenas del examen."""
from types import SimpleNamespace
import numpy as np
import pytest
from scripts.window_input import condition, measurement, queue, save, sha
from vida_forge.window_policy import pack

torch=pytest.importorskip("torch")
pytest.importorskip("diffusers")
from scripts.window_condition import (START, guided_velocity, predict_all, rates, resume)
from scripts.window_tiny import sequences
from vida_forge.head import safe_write


def test_input_is_sum_only(tmp_path):
    names=["%024x"%i for i in range(20)]
    y=np.resize(np.array([-1,510,1021]),(128,128,3))
    data=pack(y+1,10)
    path=tmp_path/(names[0]+".sum")
    path.write_bytes(data)
    save(tmp_path/"index.json",{k:sha(path) for k in names})
    assert queue(tmp_path)==names
    assert np.array_equal(measurement(tmp_path,names[0]),y)
    assert condition(y).getpixel((4,4))==(0,128,255)
    path.write_bytes(data[:-1]+bytes([data[-1]^1]))
    with pytest.raises(ValueError):
        measurement(tmp_path,names[0])


def test_conditional_rate_and_alignment():
    y=np.zeros((128,128,3),int)
    y[:8,:8]=510
    a,b,c=rates(y,"a"*24)
    assert np.allclose(a,.25)
    assert np.allclose(np.mean(b),.25)
    assert np.array_equal(np.sort(b.ravel()),np.sort(c.ravel()))
    assert np.argmin(b)==0
    assert np.argmin(c)!=0
    # La trayectoria limpia se acerca la fracción pactada, sin modificar otro punto.
    x=torch.randn(3,256,4)
    v=torch.randn_like(x)
    z=torch.randn(1,256,4)
    gain=torch.from_numpy(np.stack((a,b,c)))
    s=.32
    corrected=guided_velocity(x,v,z,gain,s)
    torch.testing.assert_close(x-s*corrected,(1-gain)*(x-s*v)+gain*z)


class Mini(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.proj_out=torch.nn.Identity()

    def forward(self,hidden_states,timestep,encoder_hidden_states,**kwargs):
        x=hidden_states+encoder_hidden_states[:,:1]+timestep[:,None,None]
        return (self.proj_out(x),)


@pytest.mark.parametrize("shared",[False,True])
def test_six_branches_are_isolated(shared):
    pipe=SimpleNamespace(transformer=Mini(),_prepare_text_ids=lambda v:torch.zeros_like(v))
    heads=dict(plain=lambda x:x*.5,protected=lambda x:-x*.25)
    state=torch.randn(6,4,5)
    y=torch.randn(1,4,5)
    gains=torch.rand(3,4,1)
    ids=torch.zeros(3,4,4)
    c=torch.ones(3,5,5)
    e=torch.zeros_like(c)
    t=torch.tensor(250.)
    args=(pipe,heads,state,y,gains,.25,c,e,ids,t)
    if shared:
        with pytest.raises(ValueError):
            predict_all(*args,True,True)
        state[3:]=state[2:3].clone()
    got=predict_all(*args,True,shared)
    assert torch.equal(got,predict_all(*args,False,False))
    assert not pipe.transformer.proj_out._forward_hooks
    for i,k in enumerate([1.,1.5,.75,.75,.75,.75]):
        raw=k*(state[i]+.25+4)
        if i>=3:
            a=gains[i-3]
            raw=raw*(1-a)+a*(state[i]-y[0])/.25
        torch.testing.assert_close(got[i],raw)


def test_resume_requires_same_setup_and_state(tmp_path):
    init=torch.zeros(6,4,5)
    params={"run":1}
    state=init+1
    slot=tmp_path/("conditional-%d.safetensors"%(START%2))
    safe_write(slot,{"state":state})
    assert resume(tmp_path,params,init)[0]==[]
    history=[dict(index=START,joint_cfg=False)]
    save(tmp_path/"checkpoint.json",dict(params=params,history=history,state_file=slot.name,sha256=sha(slot)))
    h,x,joint=resume(tmp_path,params,init)
    assert h==history and torch.equal(x,state) and not joint
    with pytest.raises(ValueError):
        resume(tmp_path,{},init)
    safe_write(slot,{"state":init})
    with pytest.raises(ValueError):
        resume(tmp_path,params,init)


def test_long_clip_prompt_is_not_cut():
    ids=list(range(1,176))
    tok=SimpleNamespace(model_max_length=77,encode=lambda *a,**k:ids,
                        bos_token_id=180,eos_token_id=181,pad_token_id=0)
    windows,n=sequences(tok,"abc")
    assert n==175 and windows.shape==(6,77)
    assert [x for x in windows[:3].ravel().tolist() if 0<x<180]==ids
    assert torch.all(windows[3:,0]==180)
    assert torch.all(windows[3:,1]==181)
    assert torch.all(windows[3:,2:]==0)


def test_g30_preserves_guidance_and_excludes_rounded_residue():
    from scripts.window_condition import predict_extra
    from vida_forge.window_round import extra_rates, quantized, rounded_mask

    y=np.random.default_rng(18).integers(-1,1022,(128,128,3))
    coarse=quantized(y)
    gains=extra_rates(y)
    assert np.array_equal(quantized(coarse),coarse)
    assert np.array_equal(extra_rates(coarse)[0],gains[0])
    assert np.array_equal(rounded_mask(coarse,"a",112),rounded_mask(y,"a",112))
    np.testing.assert_allclose(gains.mean(axis=1),.25,rtol=1e-6)
    assert np.all((gains>=.1)&(gains<=.4))

    pipe=SimpleNamespace(transformer=Mini(),_prepare_text_ids=lambda v:torch.zeros_like(v))
    heads=dict(protected=lambda x:-x*.25)
    state=torch.randn(3,256,5)
    z=torch.randn(1,256,5)
    ids=torch.zeros(3,256,4)
    c=torch.ones(3,5,5)
    e=torch.zeros_like(c)
    t=torch.tensor(250.)
    rates_np=torch.from_numpy(gains)
    v=predict_extra(pipe,heads,state,z,rates_np,.25,c,e,ids,t,True,False)
    expected=(1-rates_np)*.75*(state+.25+4)+rates_np*(state-z)/.25
    torch.testing.assert_close(v,expected)
