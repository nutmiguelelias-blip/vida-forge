"""Crea el examen o califica una entrega ya cerrada. El calificador reconstruye la clave."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import secrets
import time

import numpy as np
from PIL import Image, ImageOps
import psutil

from vida_forge.assessment import grade
from vida_forge.learn import _save_json
from vida_forge.patterns import make_chart, ambiguous_pair
from vida_forge.restore import KINDS, degrade, forward
from vida_forge.verifier import Prediction, PUBLIC

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/"data/manifest.json"
FROZEN = ["vida_forge/"+f+".py" for f in
          ("learn", "patterns", "restore", "correct", "verifier", "assessment", "evaluator")]
FROZEN += ["scripts/exam.py", "scripts/predict.py", "scripts/summary.py", "data/manifest.json"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def derive(secret, label):
    return sha256(bytes.fromhex(secret)+b"/"+label.encode("utf-8")).hexdigest()


def originals(data, config):
    secret, size = config["seed"], config["size"]
    for j in range(config["charts"]):
        name = f"chart-{j:03d}"
        ref, key = make_chart(int(derive(secret, name), 16), size)
        yield name, "procedural", ref, key
    for record in read(MANIFEST)["items"]:
        if record["split"] != config["split"]:
            continue
        file = data/record["path"]
        if digest(file) != record["sha256"]:
            raise ValueError("Foto incorrecta o modificada")
        with Image.open(file) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            crop = ImageOps.fit(rgb, (size, size), Image.Resampling.LANCZOS)
        yield record["id"], record["source"], np.asarray(crop, np.float32)/255, None


def tasks(data, config):
    secret = config["seed"]
    for scene, source, ref, key in originals(data, config):
        for kind in KINDS:
            seed = int(derive(secret, scene+"/"+kind), 16)
            obs, params = degrade(ref, kind, seed)
            identity = derive(secret, "task/"+scene+"/"+kind)[:24]
            yield identity, scene, source, ref, key, obs, params
    for j in range(config["twins"]):
        scene = f"twins-{j:03d}"
        a, b, y = ambiguous_pair(int(derive(secret, scene), 16), config["size"])
        obs, p = degrade(a, "down2", 0)
        if not np.array_equal(y, obs) or not np.array_equal(y, forward(b, p)):
            raise RuntimeError("Los gemelos no producen medidas idénticas")
        yield derive(secret, "task/"+scene)[:24], scene, "twins", a, b, obs, p


def prepare(run, data, split, charts, twins, size, replay=None):
    vault, inbox = run/"vault", run/"inbox"
    if not 0 <= charts <= 200 or not 0 <= twins <= 200:
        raise ValueError("Número de casos fuera del límite del piloto")
    if (run/"commitment.json").exists() or (run/"predictions").exists():
        raise FileExistsError("Usa una carpeta nueva. Se conserva el examen anterior.")
    vault.mkdir(parents=True, exist_ok=True)
    inbox.mkdir(parents=True, exist_ok=True)
    if (vault/"key.json").exists():
        config = read(vault/"key.json")
    else:
        seed = replay or secrets.token_hex(32)
        if len(bytes.fromhex(seed)) != 32:
            raise ValueError("Se esperan 32 bytes en hexadecimal")
        config = dict(seed=seed, split=split, charts=charts, twins=twins, size=size)
        _save_json(vault/"key.json", config)
    queue = {}
    for identity, _, _, _, _, observation, params in tasks(data, config):
        file = inbox/(identity+".npy")
        np.save(file, observation, allow_pickle=False)
        if identity in queue:
            raise ValueError("Identificador duplicado")
        queue[identity] = dict(params=params, sha256=digest(file))
    _save_json(inbox/"index.json", dict(sorted(queue.items())))
    commit = dict(key_sha256=digest(vault/"key.json"), inputs=digest(inbox/"index.json"),
                  count=len(queue), protocol={k:v for k,v in config.items() if k != "seed"},
                  files={name:digest(ROOT/name) for name in FROZEN})
    _save_json(run/"commitment.json", commit)
    return commit


def check_lock(run):
    commit = read(run/"commitment.json")
    target = run/"predictions"
    queue = read(run/"inbox/index.json")
    lock = read(target/"lock.json")
    if not (commit["key_sha256"] == digest(run/"vault/key.json")
            and commit["inputs"] == digest(run/"inbox/index.json") == lock["fingerprint"]["inputs"]
            and queue.keys() == lock["submissions"].keys() and len(queue) == commit["count"]):
        raise ValueError("La entrega no corresponde al examen completo")
    if {name:digest(ROOT/name) for name in FROZEN} != commit["files"]:
        raise ValueError("Cambió el código desde el compromiso")
    for identity, signature in lock["submissions"].items():
        record = target/(identity+".json")
        if signature != digest(record) or read(record)["sha256"] != digest(target/(identity+".npz")):
            raise ValueError("Entrega alterada después del cierre")
        if digest(run/"inbox"/(identity+".npy")) != queue[identity]["sha256"]:
            raise ValueError("Cambió una observación")
    return queue


def score_twins(a, b, y, data, p):
    if "abstain" not in data or data["abstain"].dtype != bool:
        raise ValueError("Falta el certificado de ambigüedad")
    rows = []
    midpoint = (a+b)*.5
    for name in PUBLIC:
        img = data[name].astype(np.float64)
        ma, mb = float(np.mean((img-a)**2)), float(np.mean((img-b)**2))
        gap = float(np.mean((img-midpoint)**2))
        if not np.isclose(.5*(ma+mb), gap + 1/64, rtol=0, atol=1.e-12):
            raise ArithmeticError("Identidad de ambigüedad inválida")
        rows.append(dict(method=name, a_mse=ma, b_mse=mb, pair_mse=.5*(ma+mb), excess=gap,
                         certified_abstention=float(data["abstain"].mean()),
                         empirical_abstention=float((data[name+"_u"] >= .5).mean()),
                         measurement_mae=float(np.abs(forward(data[name], p)-y).mean())))
    return rows


def score(run, data):
    start = time.perf_counter()
    queue = check_lock(run)
    config = read(run/"vault/key.json")
    target = run/"predictions"
    scored = run/"scored"
    scored.mkdir(exist_ok=True)
    rows, twins, costs = [], [], []
    for n, (identity, scene, source, reference, key, obs, params) in enumerate(tasks(data, config), 1):
        item = queue[identity]
        measured = np.load(run/"inbox"/(identity+".npy"), allow_pickle=False)
        if item["params"] != params or not np.array_equal(measured, obs):
            raise ValueError("La medición regenerada difiere")
        file = scored/(identity+".json")
        if not file.exists():
            with np.load(target/(identity+".npz"), allow_pickle=False) as batch:
                if source == "twins":
                    result = score_twins(reference, key, obs, batch, params)
                else:
                    result = []
                    for name in PUBLIC:
                        prediction = Prediction(batch[name], batch[name+"_u"])
                        metrics = grade(reference, obs, params, prediction, batch["E"], key)
                        result.append(dict(scene=scene, source=source, kind=params["kind"],
                                           method=name, **metrics))
            _save_json(file, result)
        if source == "twins":
            twins.extend([dict(scene=scene, **row) for row in read(file)])
        else:
            rows.extend(read(file))
        info = read(target/(identity+".json"))["info"]
        costs.append(dict(scene=scene, source=source, kind=params["kind"], **info))
        if n % 16 == 0:
            print("Calificados", n, "/", len(queue), flush=True)
    lock = read(target/"lock.json")
    report = dict(config=config, commitment=read(run/"commitment.json"),
                  predictions_sha256=digest(target/"lock.json"),
                  models=lock["fingerprint"]["models"], sampled_rss_bytes=lock["sampled_rss_bytes"],
                  last_prediction_session_s=lock["last_session_s"], last_grade_session_s=time.perf_counter()-start,
                  rows=rows, twins=twins, costs=costs)
    _save_json(run/"report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "grade"])
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--split", choices=["dev", "external", "synthetic"], default="synthetic")
    parser.add_argument("--size", type=int, choices=[128, 160, 192, 224, 256], default=192)
    parser.add_argument("--charts", type=int, default=24)
    parser.add_argument("--twins", type=int, default=8)
    parser.add_argument("--replay", help="Semilla revelada de un examen ya cerrado")
    a = parser.parse_args()
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    if a.stage == "prepare":
        c = prepare(a.run, a.data, a.split, a.charts, a.twins, a.size, a.replay)
        print("Compromiso", c["key_sha256"], "observaciones", c["count"])
    else:
        r = score(a.run, a.data)
        print("Filas", len(r["rows"]), "gemelos", len(r["twins"]))
