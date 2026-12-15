"""Cotejar el registro público de T36 con el original de G28 y sus controles."""
import json
from hashlib import sha256
from pathlib import Path
import numpy as np

from scripts.reader_audit import exterior,locate_plus
from vida_forge.window_chart import layout

BASE=Path(__file__).resolve().parents[1]/"results/windows/text"


def test_initial_measurement_stays_fixed():
    initial=BASE/"text-report.json"
    d=json.loads((BASE/"diagnostic.json").read_text(encoding="utf8"))
    assert sha256(initial.read_bytes()).hexdigest()==d["fixed_report"]
    all_rows=json.loads(initial.read_text(encoding="utf8"))["rows"]
    primary={(r["model"],r["seed"],r["mode"]):r for r in all_rows}
    assert len(primary)==len(d["scenes"])==60
    for z in d["scenes"]:
        m=primary[z["model"],z["seed"],z["mode"]]
        assert z["original_word"]==m["scores"]["word"]
        assert z["original_cross"]==m["scores"]["cross"]
        assert m["changes_outside"]==0
    native=[r for r in d["scenes"] if r["mode"]=="native" and r["model"]!="tiny"]
    assert sum(r["original_word"] for r in native)==7
    assert sum(r["transcription"]=="VIDA42" for r in native)==24
    assert len([r for r in native if r["plus"]])==24
    assert not any(r["scores"]["all_five"] for r in all_rows if r["mode"]=="native")
    assert all(r["scores"]["all_five"] for r in all_rows if r["mode"]=="overlay")
    assert sum(r["outside"]["flag"] for r in d["scenes"] if r["mode"]=="overlay")==30


def test_misplaced_bar_and_negative_controls():
    d=json.loads((BASE/"diagnostic.json").read_text(encoding="utf8"))
    assert len(d["controls"])==24
    for row in d["controls"]:
        assert row["clean_fixed"] and row["altered_fixed"]
        assert row["plus_center"] and not row["no_plus"]
        assert row["moved_read"]=="VIDA42" and row["control_read"]!="VIDA42"
        assert row["altered_ink"]["flag"] and not row["clean_ink"]["flag"]
    c=layout(362621)[0]
    assert not exterior(c)["flag"]
    c[120:128,16:112]=0
    assert exterior(c)["largest"]==768
    assert not locate_plus(np.full_like(c,255))
