"""Contrastar el revisor con cálculos conocidos, sin material de examen."""
import numpy as np
import pytest

from review.wave_check import (EXPECTED,photon_count,recompute,channel)
from scripts.wave_score import FAMILIES,METHODS,summary
from vida_forge.wave import Sensor,MODES,Protocol


def test_simultaneous_resampling_independent():
    assert set(EXPECTED)==set(METHODS)
    rng=np.random.default_rng(3001)
    data={k:rng.uniform(1,100,80) for k in METHODS}
    groups=[g for g in FAMILIES for _ in range(10)]
    ids=[f"control-{i}" for i in range(80)]
    report=summary(ids,groups,data,2000)
    assert recompute(data,groups,report,2000)==90
    report["pools"]["protected"]["band"]+=.001
    with pytest.raises(ValueError):
        recompute(data,groups,report,2000)


class ConstantCalibration:
    weights = np.zeros((24,12),np.int64)
    def amplitudes(self,y):
        return np.full((49152,2),2.)


def test_actual_count_and_independent_return_check():
    x=np.random.default_rng(401).integers(0,255,(256,256,3),dtype=np.uint8)
    y=x.reshape(128,2,128,2,3).sum((1,3)).astype(np.int64)
    sensor=Sensor(x)
    protocol=Protocol(y,ConstantCalibration())
    for name,mode in MODES.items():
        ask,physical=sensor.probe(mode,mode.seed("example",1))
        assert physical==photon_count("example",name,1)
        _,data,_=protocol.run(mode,ask=ask)
        channel(data,name)
        if mode.explicit:
            with pytest.raises(ValueError):
                channel(data[:-1],name)
            with pytest.raises(ValueError):
                channel(data[:120]+bytes(1891),name)
