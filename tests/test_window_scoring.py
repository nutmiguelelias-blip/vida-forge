"""Comprobaciones compactas. Ningún ejemplo proviene del examen."""
import numpy as np
import pytest

from scripts.window_compare import aggregate
from scripts.window_input import SEEDS
from scripts.window_metrics import (Reader, channel_sse, coverage, diversity)
from scripts.window_queries import ASK,K,METHODS,STAGES,LOCAL,planned_masks,query_name
from scripts.window_restore import corrections, load_reply, scene_files
from scripts.window_grade import calibration, verify_local
from vida_forge.window_policy import SENSOR, apply_reply, pack
from vida_forge.window_robust import risk_map
from vida_forge.windows import blocks


def sample(side=16):
    rng=np.random.default_rng(292837)
    x=rng.integers(0,256,(side,side,3),dtype=np.uint8)
    y=blocks(x).sum(axis=-1,dtype=int)+rng.integers(-1,2,(side//2,side//2,3))
    p=rng.integers(0,256,x.shape,dtype=np.uint8)
    return x,y,p


def test_unavailable_details_and_certified_changes():
    x,y,p=sample()
    initial=channel_sse(p,x)
    per_pixel=np.abs(p.astype(float)-x).mean(-1)
    evaluator=Reader(x,y)
    empty=np.zeros(y.shape[:2],bool)
    results=corrections(p,y)
    assert tuple(results)==LOCAL
    for stage,q in results.items():
        verify_local(stage,p,q,y,initial,x)
        z=evaluator.assess(q,per_pixel,per_pixel,initial,empty)
        assert abs(z["mse"]-np.mean((q.astype(float)-x)**2))<1e-9
        assert 0<=z["violation"]<=1
        assert z["covered_correct"]+z["unproved_equal"]==pytest.approx(z["fully_recovered"])
        if stage=="certified":
            assert z["quad_hurt"]==0
    assert calibration(p,results["projected"],y)["accepted"]>0
    report=coverage(x,p,y,11)
    assert report["mse_low_100"]==pytest.approx(initial.mean()/4.)
    assert diversity(p,p,~empty)["unqueried_gap"]==0
    y0=np.full(y.shape,-1)
    original=np.zeros_like(x)
    perfect=Reader(original,y0).assess(original,per_pixel,per_pixel,initial,empty)
    assert perfect["psnr"] is None and perfect["ssim"]==1
    assert perfect["covered"]==1 and perfect["unknown_mse"] is None


def test_queries_only_change_asked_positions(tmp_path):
    x,y,p=sample(256)
    q=corrections(p,y)["projected"]
    other=corrections(255-p,y)["projected"]
    masks=planned_masks(y,"8"*24,[q,other])
    assert tuple(masks)==ASK
    assert all(mask.sum()==K for mask in masks.values())
    risks=risk_map((q,other),y)
    assert all(risks[~masks["minimax"]].sum()<=risks[~mask].sum()+1e-8 for mask in masks.values())
    query=query_name("8"*24,"frozen","edge")
    mask=masks["edge"]
    (tmp_path/query).write_bytes(pack(mask,1))
    aux=SENSOR.auxiliary(blocks(x)[mask])
    from scripts.window_input import sha
    reply=query[:-5]+".reply"
    (tmp_path/reply).write_bytes(pack(aux+2,27))
    hashes={reply:sha(tmp_path/reply)}
    zone,data=load_reply(tmp_path,tmp_path,query,hashes)
    z=apply_reply(q,y,zone,data)
    assert np.array_equal(blocks(z)[mask],blocks(x)[mask])
    assert np.array_equal(blocks(z)[~mask],blocks(q)[~mask])
    (tmp_path/reply).write_bytes(data[:-1])
    with pytest.raises(ValueError):
        load_reply(tmp_path,tmp_path,query,hashes)
    assert len(list(scene_files("a",True)))==344


def test_score_grid_has_no_implicit_duplicate_scenes():
    rows=[]
    groups=["gb82"]*8+["bowl"]*4+["seashell"]*4+["synthetic"]*4
    for i,g in enumerate(groups):
        for seed in SEEDS:
            for method in METHODS:
                for stage in STAGES:
                    rows.append(dict(id=str(i),scene="case"+str(i),group=g,seed=seed,
                                     method=method,stage=stage,mse=i+1+(seed==SEEDS[1])))
    bank,avg,meta=aggregate(rows,False)
    assert len(bank)==20*len(METHODS)*len(STAGES)
    assert avg["0","plain","native"]["mse"]==1.5
    with pytest.raises(ValueError):
        aggregate(rows+[rows[-1]],False)
    with pytest.raises(ValueError):
        aggregate(rows[:-1],False)
