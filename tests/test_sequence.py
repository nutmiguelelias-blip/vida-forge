from itertools import product

import numpy as np
import pytest

from scripts.seq_sensor import sender
from vida_forge import sequence as s
from vida_forge.sequence_wire import (Dialogue, PaidDialogue, SKIP, from_codes,
                                      query_codes, read_return, protected_return)
from vida_forge.windows import blocks


def test_bruteforce_fixed_menu():
    rng = np.random.default_rng(5621)
    for n in range(1,7):
        combos = np.asarray(list(product(range(3),repeat=n)),int)
        for _ in range(12):
            a,b = rng.integers(0,8,(2,n))
            expected = (combos>=1)@a + (combos>=2)@b
            for budget in range(2*n+1):
                plan = s.fixed_alloc(a,b,budget)
                score = a @ (plan>=1) + b @ (plan>=2)
                assert score==expected[combos.sum(1)==budget].max()


def test_posteriors_and_first_and_second_gains_against_direct_enumeration():
    def residual(z, cells):
        return sum(((z[c]-z[c].mean(0))**2).sum() for c in cells if c.any())

    rng = np.random.default_rng(44133)
    d = rng.integers(-127,128,(4,16,12),dtype=np.int16)
    d[2,11:] = d[2,0]
    d[3] = 0
    sig = s.signal_bank(d)
    for mode in ("first","following","posterior"):
        active = rng.random((4,16))>.45 if mode=="posterior" else np.ones((4,16),bool)
        split = rng.random((4,16))<.3 if mode=="following" else None
        gain = s._batch_best(d,sig,active,split)
        for i,x in enumerate(d):
            groups = [active[i]] if split is None else [split[i],~split[i]]
            num = active[i].sum()
            loss = residual(x,groups)
            def score(probe):
                return (loss-residual(x,[g & b for g in groups for b in (probe,~probe)]))/num
            best = max([0]+[score(z>=t) for z in sig[i] for t in set(z[active[i]])])
            assert gain.gain[i]==pytest.approx(best,abs=1e-7)
            assert score(sig[i,gain.axis[i]]>=gain.threshold[i])==pytest.approx(best,abs=1e-7)
            assert s.scatter(d[i:i+1],active[i:i+1])[0]==pytest.approx(
                residual(x,[active[i]])/num)


def test_integer_hypotheses():
    rng = np.random.default_rng(115)
    p = rng.integers(0,256,(91,1,3,4))
    raw = rng.integers(-255,256,(91,16,3,4))
    slack = np.minimum(p,255-p)
    d = s.balanced(raw,slack)
    for paired in (True,False):
        cases = s.hypotheses(d.reshape(91,16,12),paired).reshape(91,16,3,4)
        assert not cases.sum(-1).any()
        assert (p+cases).min()>=0 and (p+cases).max()<=255
        if paired:
            assert not (cases[:,:8]+cases[:,8:]).any()


def test_addresses_bits_and_cost():
    plan = np.array([[0,0,-8192],[s.N-1,15,8191],[1333,7,-6]])
    assert np.array_equal(from_codes(query_codes(plan)),plan)
    assert s.PAID==33
    plan = np.tile(plan,(154,1))
    data = protected_return(plan,"cost")
    assert len(data)==1964 and (len(data)+2*s.PAID)*8==16240
    assert np.array_equal(read_return(data,462),plan)
    with pytest.raises(ValueError):
        read_return(data[:-1]+b"\x01",462)
    with pytest.raises(ValueError):
        query_codes(np.array([[s.N,0,0]]))


def test_no_free_bits_and_explicit_queries():
    y = np.zeros(s.SHAPE,dtype=int)
    x = np.zeros((256,256,3),np.uint8)
    oracle = sender(x,y)
    wire = Dialogue("abc",oracle=oracle)
    for step in range(s.PACKETS):
        assert not wire.same_sum(step,y).any()
    data, _ = wire.finish()
    assert len(data)==2048
    back, reply = wire.charged()
    assert len(reply)==66
    limited = PaidDialogue("abc",back,reply)
    with pytest.raises(ValueError):
        limited.batch(np.array([SKIP]))
    for step in range(s.PAID):
        assert not limited.same_sum(step,y).any()
    assert limited.finish()[0]==reply
    with pytest.raises(ValueError):
        limited.batch(np.array([SKIP]))
    with pytest.raises(ValueError):
        PaidDialogue("abc",back,data)
    with pytest.raises(ValueError):
        Dialogue("abc",data=bytes([255])*2048).batch(np.array([SKIP]))
    with pytest.raises(ValueError):
        Dialogue("abc",oracle=lambda z:np.ones(len(z),bool)).batch(np.array([SKIP]))


def test_sign_of_axis_and_block_layout():
    x = np.arange(256*256*3).astype(np.uint8).reshape(256,256,3)
    cube = blocks(x).astype(int)
    y = cube.sum(-1)
    loc = np.arange(16)
    plan = np.column_stack((loc,loc,np.zeros(16,dtype=int)))
    center = cube.reshape(s.N,12)
    q = s.addresses(plan,center)
    oracle = sender(x,y)
    assert oracle(q).all()
    q[:,2] += 1
    assert not oracle(q).any()
    with pytest.raises(ValueError):
        s.features(np.full((128,128,3),1022,int))


def test_controls_spend_and_preserve_sum():
    from scripts.seq_common import ALL
    from scripts.seq_run import budget, amount, controls, fixed_mask, HISTORY, calibration
    from vida_forge import rates
    from vida_forge.window_policy import SENSOR, pack, constrain
    from vida_forge.small_channel import repeated
    rng = np.random.default_rng(700)
    ref = rng.integers(0,256,(256,256,3),dtype=np.uint8)
    y = SENSOR.primary(blocks(ref))+rng.integers(-1,2,(128,128,3))
    aux = SENSOR.auxiliary(blocks(ref))+rng.integers(-1,2,(128,128,3))
    p = constrain(repeated(y),y)
    m = fixed_mask(y,"t")
    data = {"edge":pack(m,1)+pack(aux[m]+1,27)}
    source = rates.Sender(ref,calibration())
    for f in HISTORY:
        data[f] = source.encode(f,1,"t")
        assert len(data[f])==amount(f)==2048
    images = controls(y,"t",data.__getitem__,p)
    for k,img in images.items():
        assert np.max(np.abs(blocks(img).astype(int).sum(-1)-y))<=1
    assert np.array_equal(blocks(images["edge"])[m],blocks(ref)[m])
    for k in ALL:
        v = budget(k)
        assert v["forward"]+v["reverse"]+v["alignment"]==8*v["extra_bytes"]
        assert v["forward"]+v["reverse"]+v["spare"]==v["limit"]
    assert budget("edge")["extra_bytes"]==18633
    assert budget("paid")["extra_bytes"]==2030
    assert budget("fixed_one")["total_bytes"]==63488


def test_resampling_reselects_control_and_respects_constant_effect():
    from scripts.seq_score import describe, ALL, DRAWS
    x = np.full((20,len(ALL)),4.)
    groups = np.repeat(list("abcde"),4).tolist()
    x[:,ALL.index("adaptive")] = 3.
    x[:,ALL.index("edge")] = 1.
    record = describe(x,groups)
    s = record["simultaneous"]
    assert s["beats_all"] and s["lower_pct"]==25 and s["resamples_with_tie"]==DRAWS
    assert record["single"]["edge"]["reduction_pct"]["value"]==-200
    x[:,ALL.index("fixed_one")] = x[:,ALL.index("fixed_two")] = 4
    x[::2,ALL.index("fixed_one")] = 3
    x[1::2,ALL.index("fixed_two")] = 3
    record = describe(x,groups)
    assert record["pools"]["fixed_pair"]["reduction_pct"]["hi"]<=15.
    assert record["single"]["fixed_one"]["reduction_pct"]["hi"]>15.


def test_rechecking_a_binary_cut_after_rounding():
    img = np.zeros((256,256,3),np.uint8)
    wire = Dialogue("cuts",oracle=lambda z:z[:,2]<8191)
    wire.batch(np.array([[0,0,1],[0,1,0]]))
    assert wire.agreement(img)==dict(checked=2,inconsistent=1,inconsistent_blocks=1)
