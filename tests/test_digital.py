from itertools import combinations
from math import comb
from types import SimpleNamespace

import numpy as np
import pytest

from review.digital_decode import direct
from scripts.digital_score import score_table
from scripts.wave_score import FAMILIES,METHODS
from scripts.digital_validation import KINDS
from vida_forge import digital as d
from vida_forge.sequence import N
from vida_forge.windows import blocks


def test_all_subsets_up_to_ten():
    for n in range(1,11):
        for k in range(n+1):
            values=set()
            for p in combinations(range(n),k):
                mask=np.zeros(n,bool)
                mask[list(p)]=True
                i=d.rank(mask)
                assert np.array_equal(d.unrank(n,k,i),mask)
                values.add(i)
            assert values==set(range(comb(n,k)))


def test_pulse_lengths_and_rejection():
    rng=np.random.default_rng(5108)
    for size in (0,1,47,1024):
        m=np.zeros(3*N,dtype=np.int64)
        pos=rng.choice(3*N,size,replace=False)
        m[pos]=rng.integers(1,6,size=size)*rng.choice([-1,1],size)
        m[2]=11
        buf=d.write_levels(m)
        assert buf.cursor==d.costs(abs(m))
        for eps in (-1,0,1):
            packet=d.frame(1,0,41,buf)
            ans=d.channel(packet,np.full(1024,eps))
            assert len(ans)==2048
            mode,axis,step,tape=d.unpack_packet(ans)
            assert (mode,axis,step)==(1,0,41)
            assert np.array_equal(d.read_levels(tape),m)
    with pytest.raises(ValueError):
        d.unpack_packet(ans[:-1])
    with pytest.raises(ValueError):
        d.unpack_packet(ans[:6]+bytes((128^ans[6],))+ans[7:])


def test_independent_decode_all_modes():
    x=np.full((256,256,3),112,dtype=np.uint8)
    rng=np.random.default_rng(74452)
    proto=SimpleNamespace(base=x,y=blocks(x).sum(-1,dtype=np.int64),
                          order=rng.permutation(N*3))
    v=np.zeros(N*3,int)
    v[rng.choice(3*N,733,replace=False)]=rng.integers(-10,11,size=733)
    noise=rng.integers(-1,2,1024)
    for mode in (0,1,2,3):
        if mode==3:
            tape=d.Buffer(int.from_bytes(rng.bytes(d.BODY//8),"big"),d.BODY)
        else:
            tape=d.write_levels(v) if mode else d.Buffer()
        msg=d.channel(d.frame(mode,mode,47,tape),noise)
        assert np.array_equal(d.decode(msg,proto),direct(msg,proto))


def test_score_family_selection():
    rng=np.random.default_rng(1920)
    all_keys=(*KINDS,*METHODS)
    samples={name:rng.uniform(.5,50,80) for name in all_keys}
    groups=[k for k in FAMILIES for _ in range(10)]
    rep=score_table(samples,list(range(80)),groups,1200)
    assert len(rep["means"])==52
    for main in rep["pools"].values():
        winner=min(main["members"],key=lambda k:rep["means"][k])
        assert winner==main["other"]
        assert main["pct"]["value"]==pytest.approx(rep["contrasts"][winner]["pct"]["value"])
        assert main["simultaneous_lo"]<main["simultaneous_hi"]
