"""Los lectores solo ven controles artificiales."""
import numpy as np
import pytest

from scripts.window_text import _regions, choose, similarity
from scripts.window_stats import paired, interval
from vida_forge.window_chart import layout, overlay
from vida_forge.window_read import grey, matrix, radial, cross, slanted, diagonals
from vida_forge.window_registration import find_star, symmetry


def test_radial_and_cross_separate():
    for n in (36,71,72,73,84):
        g=grey(layout(104,pairs=n,cross=False)[0])
        assert radial(g)["pairs"]==n
        assert radial(g)["ok"]==(n==72)
        assert not cross(g)["ok"]
    pos=layout(106)[0]
    assert cross(grey(pos))["ok"]
    assert find_star(np.roll(pos,(4,-5),axis=(0,1)))["ok"]
    assert not find_star(np.full_like(pos,100))["ok"]


def test_periodic_and_rotated_are_different():
    pos=layout(6987)[0]
    assert matrix(grey(pos))["ok"] and symmetry(pos)["ok"]
    assert matrix(grey(layout(6987,checker=True)[0]))["status"]=="periodic"
    pos[64:112,16:112]=pos[16:64,16:112][::-1,::-1]
    assert not symmetry(pos)["ok"]
    assert diagonals(grey(pos))["ok"] and slanted(grey(pos))["ok"]
    assert not diagonals(grey(layout(6987,diagonal=False)[0]))["ok"]


def test_proxy_ignores_hidden_matrix_and_overlay_is_local():
    mask,values=_regions()
    assert not mask[:120,:120].any()
    assert similarity(layout(12)[0],mask,values)==pytest.approx(1)
    assert similarity(layout(9831)[0],mask,values)==pytest.approx(1)
    assert choose([.5,.5,.1,.2,.3,.1])==[0,4]
    with pytest.raises(ValueError):
        choose([.1]*4)
    data=np.random.default_rng(2).integers(0,256,size=(256,256,3),dtype=np.uint8)
    modified,area=overlay(data,23)
    assert np.array_equal(data[~area],modified[~area]) and area.any() and not area.all()


def test_strata_preserve_proportions():
    labels=["a"]*8+["b"]*4+["c"]*4
    x=np.repeat([1,2,3],[8,4,4])
    report=interval(x,labels)
    assert report["mean"]==report["lo"]==report["hi"]==1.75
    assert paired(x,2*x,labels)["reduction_pct"]["mean"]==50
    assert paired(x,0*x,labels)["reduction_pct"] is None
    with pytest.raises(ValueError):
        interval(x[:-1],labels)
