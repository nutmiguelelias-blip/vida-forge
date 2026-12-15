"""Pruebas de G34 sin abrir fotografías del examen."""
from itertools import product
import json

import numpy as np
import pytest

from scripts.wave_run import catalog,ROOT, fixed_mask
from scripts.wave_score import ratio, multiplicities, summary, FAMILIES, METHODS
from review.wave_control import examine
from vida_forge.wave import (FULL,SHORT,MODES,reply_bits,read_bits,encode_requests,read_requests,
                             contrast_fractions,Protocol,Sensor,H,Mode)
from vida_forge.window_policy import pack, apply_reply, SENSOR, constrain
from vida_forge.small_channel import repeated
from vida_forge.windows import blocks


def matrix():
    j=np.arange(1<<14,dtype=np.int64)
    return ((j[:,None]>>np.arange(14))&1).astype(bool).ravel()


def test_source_and_prior_arithmetic():
    assert len(catalog())==80
    prior=ROOT/"results/wave/exploratory"
    doc=examine((prior/"known.csv").read_bytes())
    assert doc==json.loads((prior/"details.json").read_text(encoding="utf8"))
    assert doc["vs_edge"]["wave"]["mean_pct"]<0<doc["vs_edge"]["wave"]["reduction_pct"]
    assert doc["earthrise_pct"]<-240


def test_every_permitted_return_and_answer_word():
    truth=matrix()
    ix=np.arange(49152,dtype=np.int64)
    for perturb in (-1,0,1):
        data=reply_bits(truth,np.full(16384,perturb,np.int64))
        assert np.array_equal(read_bits(data),truth)
        tape=encode_requests(ix,np.full_like(ix,perturb))
        assert np.array_equal(read_requests(tape,len(ix)),ix)
    with pytest.raises(ValueError):
        read_bits(b"\xff\xff")
    with pytest.raises(ValueError):
        read_requests(b"\xff\xff\xc0",1)


def test_two_returns_are_byte_aligned_separately():
    m=MODES["paid_wave"]
    assert (FULL,SHORT,m.first)==(14336,840,630)
    assert m.budget()["extra_bytes"]==2011
    assert m.budget()["alignment_bits"]==8
    assert m.budget()["spare_bits"]==296
    assert MODES["wave"].budget()["extra_bytes"]==2048
    assert m.budget()["expected_counts"]==3440640
    assert MODES["paid_equal_light"].budget()["expected_counts"]==pytest.approx(58720256)
    assert MODES["wave"].budget()["expected_counts"]==58720256
    assert all(m.budget()["extra_bytes"]<=2048 for m in MODES.values())


class PublicCalibration:
    weights=np.zeros((24,12),np.int64)
    def amplitudes(self,y):
        return np.tile((.75,2.50),(3*16384,1))


def test_cold_replay_and_signed_auxiliary():
    rng=np.random.default_rng(2738)
    x=rng.integers(0,256,(256,256,3),dtype=np.uint8)
    x[:8,:8]=0
    x[-8:,-8:]=255
    y=SENSOR.primary(blocks(x))+rng.integers(-1,2,(128,128,3))
    estimator=Protocol(y,PublicCalibration())
    actual=Sensor(x)
    for name,mode in MODES.items():
        ask,_=actual.probe(mode,mode.seed("example",0))
        z,raw,log=estimator.run(mode,ask=ask)
        decoder=Protocol(y,PublicCalibration())
        check,record,report=decoder.run(mode,payload=raw)
        assert report==log and record==raw and np.array_equal(z,check)
        assert len(raw)==mode.budget()["extra_bytes"]
        assert np.max(np.abs(blocks(z).astype(int).sum(-1)-y))<=1
        if mode.explicit:
            corrupt=bytearray(raw)
            corrupt[120+1417]|=1
            with pytest.raises(ValueError):
                decoder.run(mode,payload=bytes(corrupt))
    mask=fixed_mask(y,"example")
    for e in (-1,0,1):
        aux=SENSOR.auxiliary(blocks(x))+e
        inside=apply_reply(constrain(repeated(y),y),y,mask,pack(aux[mask]+1,27))
        assert np.array_equal(blocks(inside)[mask],blocks(x)[mask])


def test_flags_and_physical_degeneracies():
    assert (H.sum(-1)==0).all()
    assert np.array_equal(H @ H.T,4*np.eye(3))
    x=np.zeros((256,256,3),np.uint8)
    s,p=contrast_fractions(x)
    assert np.all(s==0) and np.all(p==.5)
    # El contraste de referencia alineado se anula para p=q y visibilidad 1.
    sensor=Sensor(x)
    ask,_=sensor.probe(Mode(),88)
    ix=np.arange(140,dtype=int)
    assert not ask(ix,0,True,np.zeros(140),p[ix]).any()
    for p0,q0 in product((0.,.1,.3,.6,1.),repeat=2):
        n0=(np.sqrt(p0*(1-q0))-np.sqrt((1-p0)*q0))**2+2*np.sqrt(p0*(1-p0)*q0*(1-q0))
        assert n0==pytest.approx(p0*(1-q0)+(1-p0)*q0)


def test_decision_and_strata():
    labels=[g for g in FAMILIES for j in range(10)]
    weights=multiplicities(labels,100)
    assert (weights.reshape(100,8,10).sum(-1)==10).all()
    assert ratio(48,60)==20.
    ids=[f"example-{j}" for j in range(80)]
    values={k:np.full(80,100.) for k in METHODS}
    values["wave"][:]=70.
    result=summary(ids,labels,values,100)
    assert result["assessment"]=="supported"
    assert result["pools"]["protected"]["positive"]
    values["wave"][:]=110
    assert summary(ids,labels,values,100)["assessment"]=="below"
    values["wave"][::2]=50
    assert summary(ids,labels,values,1000)["assessment"]=="inconclusive"
