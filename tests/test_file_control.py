"""Validar el control de archivo y sus límites sin las fotos originales."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pytest

from scripts.archive_control import BUDGETS, protected
from review.archive_check import compute

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"results/whole-file"


def test_full_file_margins():
    rng=np.random.default_rng(180)
    for n in (1,23,BUDGETS["protected"]):
        payload=rng.bytes(n)
        assert protected(payload,"jpeg444",735)==payload
    for n in (0,BUDGETS["protected"]+1):
        with pytest.raises(ValueError):
            protected(bytes(n),"jpeg420",442)


def test_post_hoc_table_and_code():
    old=json.loads((SOURCE/"summary.json").read_text(encoding="utf8"))
    current=compute(SOURCE)
    assert current["cases"]==80 and current["rows"]==480
    for label,profiles in current["results"].items():
        assert profiles["jpeg444"]["better"]==80
        for key,metrics in profiles.items():
            for stat,value in metrics.items():
                np.testing.assert_allclose(value,old["results"][label][key][stat],rtol=1e-12,atol=1e-12)
    info=json.loads((SOURCE/"metadata.json").read_text(encoding="utf8"))
    raw=(ROOT/"scripts/archive_control.py").read_bytes().replace(b"\r\n",b"\n")
    assert hashlib.sha256(raw).hexdigest()==info["code"]
