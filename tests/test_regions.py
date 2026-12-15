from copy import deepcopy
import json
from pathlib import Path
import pytest
from review.regions import verify
from scripts.continuous import exclusion


def test_closed_and_open_geometry():
    rows=json.loads((Path(__file__).resolve().parents[1]/"results/continuous.json").read_text())
    for row in rows:
        if row["M"]<=5:
            assert verify(row) == ("excluded" if row["excluded"] else "open")
            own=exclusion(row["M"],row["T"])
            assert own["nodes"] == row["nodes"]
            assert own.get("sha256") == row.get("sha256")
            assert verify(own) == verify(row)


def test_invalid_certificates():
    c=exclusion(5,32)
    for field, bad in (("sha256","0"*64),("nodes",1),("depth",0),("M",1),("T",33)):
        changed=deepcopy(c)
        changed[field]=bad
        with pytest.raises(ValueError):
            verify(changed)
    positive=exclusion(5,33)
    positive["point"]=[1,2,1]
    with pytest.raises(ValueError):
        verify(positive)
