"""Auditoría G28 sin GPU. Comprueba la coherencia de artefactos, no su autenticidad.

Ejecutar verify_condition o verify_text antes de puntuar cada carpeta y
verify_cohort(condition_folders, text_folders) una vez para comparar lotes.
No abre pesos, latentes ni referencias. Una huella declarada sin su fichero
solo se puede contrastar entre ejecuciones, no volver a calcular.
"""
from hashlib import sha256
from io import BytesIO
import json
import math
import re

import numpy as np
from PIL import Image

from scripts.window_input import (
    BASE, CONFIG, CONTRACT, CONTROLS, GENERATORS, PROMPT, ROOT, SEEDS,
    condition, effective_seed, read, sha,
)

from vida_forge.flux import MODELS
from vida_forge.window_policy import SENSOR, guidance_map, named_seed, pack
from vida_forge.windows import image

PILOT = read(ROOT / "results/head/generation.json")["params"]
LEGACY = read(ROOT / "results/prediction-lock.json")["fingerprint"]["models"]
TINY = read(ROOT / "data/tiny-files.json")
GEN = read(ROOT / "data/window-generation.json")


def _check(ok, field):
    if not ok:
        raise ValueError(f"G28 incoherente en {field}")


def _pairs(items):
    result = {}
    for k, v in items:
        _check(k not in result, f"clave repetida {k}")
        result[k] = v
    return result


def _record(folder, tag):
    path = folder / (tag + ".json")
    rec = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=_pairs)
    _check(isinstance(rec, dict), path)
    return rec


def _match(obj, **expected):
    for k, v in expected.items():
        value = obj[k]
        _check(value == v and (type(value) == type(v) or
               (type(v) is float and type(value) is int)), k)


def _digest(value):
    _check(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "SHA-256")
    return value


def _positive(value, field):
    _check(type(value) in (float, int) and math.isfinite(value) and value > 0, field)
    return value


def _memory(rec, cuda=True, reserved=True, rss=True):
    keys = ["peak_cuda_bytes"]
    if reserved:
        keys.append("reserved_bytes")
    if rss:
        keys.append("sampled_rss_bytes")
    for k in keys:
        positive = cuda or k == "sampled_rss_bytes"
        _check(type(rec[k]) is int and (rec[k] > 0 if positive else rec[k] == 0), k)
    if reserved:
        _check(rec["reserved_bytes"] >= rec["peak_cuda_bytes"], "memoria reservada")


def _series(values, count, field, increasing=False):
    _check(isinstance(values, list) and len(values) == count, field)
    for value in values:
        _positive(value, field)
    _check(all(a < b if increasing else a > b for a, b in zip(values, values[1:])), field)


def _png(folder, key, expected, reference=None):
    path = folder / (key + ".png")
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    _check(digest == expected, path)
    with Image.open(BytesIO(raw), formats=["PNG"]) as pic:
        _check(pic.size == (256, 256) and pic.mode == "RGB" and pic.n_frames == 1, path)
        pic.verify()
    with Image.open(BytesIO(raw), formats=["PNG"]) as pic:
        pic.load()
        if reference is not None:
            _check(np.array_equal(np.asarray(pic), reference), path)
    return digest

def _other(folder, seed, prompt, source):
    fast = _record(folder, "fast")
    model, revision, steps, strength = MODELS["fast"]
    _match(fast, model=model, revision=revision, steps=steps, guidance=strength,
           side=256, seed=seed, prompt=prompt, source=source)
    _series(fast["step_end"], 4, "fast.step_end", increasing=True)
    _check(fast["step_end"][-1] <= _positive(fast["seconds"], "fast.seconds"), "fast.seconds")
    _memory(fast, rss=False)

    tiny = _record(folder, "tiny")
    p = tiny["params"]
    count = 6 if source else 50
    _match(p, model=TINY["repo"], revision=TINY["revision"], prompt=prompt, seed=seed,
           source=source, side=256, guidance=4., steps=count, full_plan=50,
           dtype="float32", scheduler="DPMSolverMultistepScheduler")
    _digest(p["manifest"])
    _check(p["device"] in ("cuda", "cpu"), "tiny.device")
    _check(type(p["tokens"]) is int and p["tokens"] > 0, "tiny.tokens")
    _match(p, windows=(p["tokens"] + 74) // 75)
    _memory(tiny, cuda=p["device"] == "cuda")
    h = tiny["history"]
    _series([row["elapsed"] for row in h], count, "tiny.elapsed", increasing=True)
    _series([row["t"] for row in h], count, "tiny.t")
    for i, row in enumerate(h, 1):
        _match(row, step=i)
    _check(h[-1]["elapsed"] <= _positive(tiny["seconds"], "tiny.seconds"), "tiny.seconds")
    return {key: _png(folder, key, rec["sha256"]) for key, rec in (("fast", fast), ("tiny", tiny))}


def _base(folder, seed, prompt, identity=None):
    editing = identity is not None
    rec = _record(folder, "base" if editing else "generation")
    p = rec["params"]
    model, revision, steps, strength = MODELS["base"]
    count = 6 if editing else 50
    _match(p, model=model, revision=revision, steps=steps, guidance=strength,
           side=256, seed=seed, prompt=prompt, fit_digest=PILOT["fit_digest"],
           times=PILOT["times"][-count:])
    if editing:
        _match(p, **identity, tail=count, contract=sha(CONFIG), methods=list(BASE))
        for key in ("noise", "anchor_tensor", "text"):
            _digest(p[key])
        _series(p["sigmas"], count, "base.sigmas")
        for t, sigma in zip(p["times"], p["sigmas"]):
            _check(math.isclose(t / 1000, sigma, rel_tol=1e-6), "base.sigmas")
    else:
        _digest(p["initial_sha256"])

    history = rec["history"]
    _check(isinstance(history, list) and len(history) == count, "base.history")
    previous = None
    for i, row in enumerate(history):
        if editing:
            _match(row, index=44+i, shared_velocity=i == 0)
        else:
            _match(row, step=i+1)
        current = row["joint_cfg"]
        retry = row["retry" if editing else "fallback"]
        _check(type(current) is bool and type(retry) is bool, "base.cfg")
        _check(not (current and retry), "base.retry")
        if previous is not None:
            _check((current or retry) == previous, "base.joint_cfg")
        previous = current
        _positive(row["seconds"], "base.seconds")
        _memory(row, reserved=editing)
    _memory(rec, reserved=False, rss=False)
    if editing:
        for field in ("setup_seconds", "decode_seconds", "steps_seconds"):
            _positive(rec[field], field)
        _check(math.isclose(rec["steps_seconds"], sum(r["seconds"] for r in history)),
               "base.steps_seconds")
        _check(rec["peak_cuda_bytes"] >= max(r["peak_cuda_bytes"] for r in history), "base.peak")
    keys = BASE if editing else BASE[:3]
    _check(set(rec["sha256"]) == set(keys), "base.sha256")
    return {k: _png(folder, k, rec["sha256"][k]) for k in keys}

def _controls(folder, seed, y, input_hash):
    rec = _record(folder, "controls")
    _match(rec, inputs=input_hash, seed=seed, models=LEGACY)
    _check(set(rec["sha256"]) == set(CONTROLS), "controls.sha256")
    for key in ("seconds_shared_per_scene", "seconds_draw", "rss_bytes"):
        _positive(rec[key], key)
    # Dos controles se reproducen sin consultar ninguna red ni referencia.
    obs = np.clip(y / 1020, 0., 1.).astype(np.float32)
    nearest = np.rint(obs * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1)
    draw = image(SENSOR.uniform_draw(y, np.random.default_rng(seed))).astype(np.uint8)
    refs = {"nearest": nearest, "draw": draw}
    return {k: _png(folder, k, rec["sha256"][k], refs.get(k)) for k in CONTROLS}


def verify_condition(folder, y, name, nominal, input_hash):
    """Comprueba los 13 PNG contra la medición pública y devuelve sus SHA-256."""
    _check(nominal in SEEDS and re.fullmatch("[a-f0-9]{24}", name), "escena o semilla")
    _check(folder.name == str(nominal) and folder.parent.name == name, "ruta de escena")
    _match(CONTRACT, side=256, sampler_steps=50, tail_steps=6, base_guidance=4,
           fast_steps=4, planned_variants=list(GENERATORS))
    _check(y.shape == (128, 128, 3) and y.dtype.kind in "iu" and
           y.min() >= -1 and y.max() <= 1021, "medición")
    y = y.astype(np.int64)
    _check(sha256(pack(y + 1, 10)).hexdigest() == input_hash, "input_hash")
    seed = effective_seed(name, nominal)
    source = sha256(condition(y).tobytes()).hexdigest()
    shuffle = named_seed("shuffle", name)
    rates = np.stack([guidance_map(y, size=16, kind=k, seed=shuffle) for k in BASE[3:]])
    identity = dict(input_hash=input_hash, nominal=nominal, condition=source,
                    gains=sha256(rates.tobytes()).hexdigest())
    return (_base(folder, seed, PROMPT, identity) | _other(folder, seed, PROMPT, source)
            | _controls(folder, seed, y, input_hash))


def verify_text(folder, seed):
    """Comprueba las cinco imágenes sin fuente visual, en orden de método."""
    _match(GEN, side=256, fast_steps=4, base_steps=50, base_cfg=4, seeds=CONTRACT["text_seed"])
    _check(seed in GEN["seeds"] and folder.name == str(seed), "semilla de texto")
    return _base(folder, seed, GEN["prompt"]) | _other(folder, seed, GEN["prompt"], None)


def verify_cohort(condition_folders, text_folders):
    """Contrasta carpetas ya validadas. Exige las dos semillas por escena y los seis textos.

    Acepta subconjuntos de escenas completas y cada modalidad por separado
    (lista vacía para omitir una). La identidad de las escenas se valida en el buzón.
    """
    constants, scenes, texts, noise, seeds = {}, {}, set(), set(), set()

    def same(key, value):
        _check(constants.setdefault(key, value) == value, key)

    for editing, folders in ((True, condition_folders), (False, text_folders)):
        for folder in folders:
            p = _record(folder, "base" if editing else "generation")["params"]
            tiny = _record(folder, "tiny")
            same("manifest", tiny["params"]["manifest"])
            same("device", tiny["params"]["device"])
            same(("tokens", editing), tiny["params"]["tokens"])
            same(("t", editing), [r["t"] for r in tiny["history"]])
            h = p["noise" if editing else "initial_sha256"]
            _check(h not in noise and p["seed"] not in seeds, "ruido o semilla reutilizados")
            noise.add(h)
            seeds.add(p["seed"])
            if editing:
                name = folder.parent.name
                scenes.setdefault(name, set()).add(p["nominal"])
                same("text", p["text"])
                for key in ("condition", "input_hash", "anchor_tensor", "gains"):
                    same((name, key), p[key])
                hashes = _record(folder, "controls")["sha256"]
                for k in CONTROLS[:4]:
                    same((name, k), hashes[k])
            else:
                texts.add(p["seed"])
    _check(scenes or texts, "lote vacío")
    _check(not texts or texts == set(GEN["seeds"]), "lote de texto incompleto")
    _check(all(group == set(SEEDS) for group in scenes.values()), "parejas incompletas")
    if scenes and texts:
        _check(constants["t", True] == constants["t", False][-6:], "calendario Tiny")
