"""Examen ficticio de 4 × 4, con una única consulta de cuatro posibles."""
import json
import io
from pathlib import Path

import numpy as np
import pytest

from scripts import window_external_audit as audit


def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, np.ndarray):
        stream = io.BytesIO()
        np.save(stream, obj)
        obj = stream.getvalue()
    if not isinstance(obj, bytes):
        obj = json.dumps(obj).encode()
    path.write_bytes(obj)
    return audit.digest(obj)


@pytest.fixture
def toy(tmp_path, monkeypatch):
    for key, value in dict(SCENES=1, SIDE=2, BUDGET=1, SEEDS=("7",),
                           METHODS=("test",), ASK=("random",)).items():
        monkeypatch.setattr(audit, key, value)
    name = "0" * 24
    exam, requests, recon, rows = [tmp_path / d for d in ("e", "q", "r", "rows.csv")]
    truth = np.full((4, 4, 3), 200, np.uint8)
    # Cuatro veces 200 más el desplazamiento de codificación.
    packed = int(format(801, "010b") * 12, 2).to_bytes(15, "big")
    reading = put(exam / "inbox" / (name + ".sum"), packed)
    index = put(exam / "inbox/index.json", {name: reading})
    ref = put(exam / "vault" / (name + ".npy"), truth)
    aux = put(exam / "vault" / (name + ".aux"), b"synthetic")
    catalog = put(exam / "vault/key.json", dict(scenes={name: dict(reference=ref, answer=aux)}))
    put(exam / "commitment.json", dict(protocol="G28", inbox=index, key=catalog,
                                        scenes=1, shape=[4, 4, 3]))
    filename = name + "-test-random.mask"
    mask = put(requests / filename, bytes([128]))
    question = put(requests / "request-lock.json", dict(protocol="G28+G29+G30",
                   inbox=index, rounding=False, k=1, masks={filename: mask}))
    outputs = {}
    table = ["id,seed,method,stage,mse,mae,violation"]
    for stage in (*audit.LOCAL, "random"):
        path = f"{name}/7/test-{stage}.npy"
        x = truth.copy()
        if stage == "continuous":
            x = x.astype(float)
        if stage == "native":
            x.fill(255)
        if stage == "projected":
            x[0, 0, 0] += 1
        outputs[path] = put(recon / path, x)
        values = {"native": "3025,55,1", "projected": f"{1/48},{1/48},0"}
        table.append(f"{name},7,test,{stage}," + values.get(stage, "0,0,0"))
    rows.write_text("\n".join(table), encoding="utf8")
    lock = put(recon / "output-lock.json", dict(outputs=outputs, inbox=index,
                                                 rounding=False, requests=question))
    return dict(exam=exam, requests=requests, recon=recon, rows=rows, lock=lock)


def test_complete(toy):
    report = audit.verify(**toy)
    assert report["ok"], report
    assert report["counts"] == dict(scenes=1, rows=6, masks=1,
                                     queried_blocks=1, certified_groups=12)
    assert str(toy["exam"]) not in json.dumps(report)


def test_gate_before_vault(toy, monkeypatch):
    calls = []
    original = Path.read_bytes

    def read(path):
        calls.append(path.name)
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", read)
    toy["lock"] = "0" * 64
    assert audit.verify(**toy)["failure"] == "hash_json"
    assert calls == ["output-lock.json"]


@pytest.mark.parametrize("stage,position,error", [
    ("random", (0, 1, 0), "inside_channels"),
    ("random", (2, 1, 0), "outside_channels"),
    ("certified", (1, 2, 1), "sse_increases"),
])
def test_resealed_fault(toy, stage, position, error):
    path = toy["recon"] / "output-lock.json"
    lock = json.loads(path.read_bytes())
    key = next(k for k in lock["outputs"] if k.endswith("-" + stage + ".npy"))
    x = np.load(toy["recon"] / key)
    x[position] = 0
    lock["outputs"][key] = put(toy["recon"] / key, x)
    toy["lock"] = put(path, lock)
    report = audit.verify(**toy)
    assert not report["ok"]
    for field in (error, "mse", "mae", "violation"):
        assert report["discrepancies"][field] == 1


def test_missing_row(toy):
    rows = toy["rows"]
    rows.write_text(rows.read_text().rsplit("\n", 1)[0])
    assert audit.verify(**toy)["failure"] == "row_coverage"


def test_changed_file(toy):
    next(toy["recon"].rglob("*.npy")).write_bytes(b"bad")
    assert audit.verify(**toy)["failure"] == "hash_npy"


def test_padding_and_tolerance():
    with pytest.raises(audit.Invalid):
        audit.decode(bytes([129]), (2, 2), 1)
    x = np.full((2, 2, 3), 1.0)
    x[0, 0] += [0, 0.5e-7, 2e-7]
    assert audit.measure(x, x, 3)[0][2] == pytest.approx(1/3)
