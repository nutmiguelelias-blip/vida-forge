"""Comprobar que las dos rutas estadísticas usan la misma unidad de análisis."""
import csv
import numpy as np

from scripts.rate_summary import analyze, write_rows
from scripts.rate_run import edge_order, edge_mask, match_send, match_receive, calibration
from vida_forge.rates import ALL, budget
from vida_forge.window_policy import SENSOR, select
from vida_forge.windows import blocks
from review.ratecheck import audit


def test_agreement(tmp_path):
    source = tmp_path / "scenes.csv"
    records = []
    rng = np.random.default_rng(311)
    for i, g in enumerate(["seashell"]*4 + ["gb82"]*8 + ["synthetic"]*4 + ["bowl"]*4):
        for branch in ("mean", "flux"):
            for family,b in ALL:
                records.append(dict(id=str(1000+i), group=g, family=family, b=b,
                                    branch=branch, mse=20+rng.integers(110)*.5, mae=4,
                                    exact=.1, worse=0, better=.8, different=.9, violations=0))
    rng.shuffle(records)
    write_rows(source, records)
    analyze(source, tmp_path)
    with (tmp_path / "contrasts.csv").open(encoding="utf8") as f:
        ref = {(r["set"],r["branch"],r["family"],int(r["b"])):r for r in csv.DictReader(f)}
    with source.open(encoding="utf8") as f:
        obtained = audit(f)
    assert len(obtained) == 112 and len(ref) == 390
    for subset, branch, family, b, *actual in obtained:
        r = ref[subset,branch,family,b]
        columns = ("reduction","lo","hi","sim_lo","sim_hi")
        assert np.allclose(actual,[float(r[k]) for k in columns],atol=1e-10,rtol=0)


def test_reduced_edges():
    rng = np.random.default_rng(315)
    x = rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)
    original = blocks(x)
    y = original.sum(-1, dtype=np.int64)
    aux = SENSOR.auxiliary(original)+1
    order = edge_order(y,"sample")
    before = np.zeros_like(x)
    full = select(y,"sample",[before,before],1638)["edge"]
    last = np.zeros((128,128), bool)
    for b in range(1,10):
        mask = edge_mask(order, b)
        assert not (mask & ~full).any()
        assert not (last & ~mask).any()
        last = mask
        cost = budget("matched", b)
        msg = match_send(aux, order, b)
        assert len(msg) == cost["bytes_extra"]
        rebuilt = match_receive(msg, order, b, y, before)
        assert np.array_equal(blocks(rebuilt)[mask], original[mask])
        assert not blocks(rebuilt)[~mask].any()
    assert len(calibration()) == 169
