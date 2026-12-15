"""Datos artificiales G28. Ninguna dependencia de salidas o pesos experimentales."""
from hashlib import sha256

import numpy as np
from PIL import Image
import pytest

from scripts import window_integrity as audit
from scripts.window_input import (BASE, CONTROLS, GENERATORS, PROMPT, SEEDS, condition,
                                  effective_seed, read, save, sha, write_png)
from vida_forge.window_policy import SENSOR, guidance_map, named_seed, pack
from vida_forge.windows import image

NAME = "ab" * 12
Y = np.arange(128*128*3).reshape(128, 128, 3) % 1023 - 1
INPUT = sha256(pack(Y + 1, 10)).hexdigest()


def make(root, nominal, editing):
    folder = root / NAME / str(nominal) if editing else root / str(nominal)
    folder.mkdir(parents=True)
    seed = effective_seed(NAME, nominal) if editing else nominal
    prompt = PROMPT if editing else audit.GEN["prompt"]
    source = sha256(condition(Y).tobytes()).hexdigest() if editing else None
    noise = sha256(str(seed).encode()).hexdigest()
    n = 6 if editing else 50
    keys = BASE if editing else BASE[:3]
    params = {k: audit.PILOT[k] for k in ("model", "revision", "fit_digest", "side", "steps", "guidance")}
    params.update(seed=seed, prompt=prompt, times=audit.PILOT["times"][-n:])
    costs = dict(peak_cuda_bytes=10, reserved_bytes=12, sampled_rss_bytes=100)
    rgb = np.zeros((256, 256, 3), np.uint8)
    rec = dict(params=params, peak_cuda_bytes=10,
               sha256={k: write_png(folder, k, rgb+i) for i, k in enumerate(keys)})
    if editing:
        maps = [guidance_map(Y, size=16, kind=k, seed=named_seed("shuffle", NAME)) for k in keys[3:]]
        params.update(condition=source, noise=noise, nominal=nominal, input_hash=INPUT, tail=n,
                      gains=sha256(np.stack(maps).tobytes()).hexdigest(), anchor_tensor="f"*64,
                      text="d"*64, contract=sha(audit.CONFIG), methods=list(keys),
                      sigmas=[t / 1000 for t in params["times"]])
        rec.update(setup_seconds=1., decode_seconds=1., steps_seconds=n,
                   history=[dict(index=i, retry=False, joint_cfg=True, seconds=1.,
                                 shared_velocity=i == 44, **costs) for i in range(44, 50)])
        save(folder / "base.json", rec)
        obs = np.clip(Y / 1020, 0, 1).astype(np.float32)
        nearest = np.rint(obs.repeat(2, 0).repeat(2, 1)*255).astype(np.uint8)
        draw = image(SENSOR.uniform_draw(Y, np.random.default_rng(seed))).astype(np.uint8)
        arrays = dict(nearest=nearest, draw=draw)
        hashes = {k: write_png(folder, k, arrays.get(k, rgb)) for k in CONTROLS}
        save(folder / "controls.json", dict(seed=seed, inputs=INPUT, models=audit.LEGACY, sha256=hashes,
             seconds_shared_per_scene=1., seconds_draw=1., rss_bytes=100))
    else:
        params.update(initial_sha256=noise)
        rec.update(history=[dict(step=i+1, fallback=False, joint_cfg=True, seconds=1.,
                            **costs) for i in range(n)])
        save(folder / "generation.json", rec)
    common = dict(seed=seed, prompt=prompt, side=256, source=source)
    model, revision, steps, guidance = audit.MODELS["fast"]
    save(folder / "fast.json", dict(**common, **costs, model=model, revision=revision,
         guidance=guidance, steps=steps, step_end=[1., 2., 3., 4.], seconds=5.,
         sha256=write_png(folder, "fast", rgb)))
    tiny = dict(**common, model=audit.TINY["repo"], revision=audit.TINY["revision"],
                manifest="a"*64, guidance=4., steps=n, full_plan=50, device="cuda",
                dtype="float32", tokens=80, windows=2, scheduler="DPMSolverMultistepScheduler")
    save(folder / "tiny.json", dict(params=tiny, seconds=n+1, **costs,
         sha256=write_png(folder, "tiny", rgb),
         history=[dict(step=i+1, t=20*(n-i), elapsed=i+1) for i in range(n)]))
    return folder


def test_cohort(tmp_path):
    cond = [make(tmp_path, n, True) for n in SEEDS]
    texts = [make(tmp_path, n, False) for n in audit.GEN["seeds"]]
    for folder, n in zip(cond, SEEDS):
        verified = audit.verify_condition(folder, Y, NAME, n, INPUT)
        assert tuple(verified) == GENERATORS + CONTROLS
        assert all(value == sha(folder / (k + ".png")) for k, value in verified.items())
    for folder, n in zip(texts, audit.GEN["seeds"]):
        assert tuple(audit.verify_text(folder, n)) == BASE[:3] + ("fast", "tiny")
    audit.verify_cohort(cond, texts)
    with pytest.raises(ValueError):
        audit.verify_cohort(cond[:1], texts)
    path = cond[0] / "base.json"
    rec = read(path)
    rec["params"]["noise"] = read(cond[1] / "base.json")["params"]["noise"]
    save(path, rec)
    with pytest.raises(ValueError, match="ruido"):
        audit.verify_cohort(cond, texts)


@pytest.mark.parametrize("tag,keys,value", [
    ("base", ("params", "nominal"), SEEDS[1]),
    ("base", ("params", "methods"), list(reversed(BASE))),
    ("base", ("params", "gains"), "a"*64),
    ("base", ("params", "fit_digest"), "a"*64),
    ("base", ("params", "revision"), "0"*40),
    ("base", ("history", 3, "index"), 49),
    ("base", ("history", 4, "shared_velocity"), True),
    ("base", ("steps_seconds",), 8),
    ("controls", ("models",), {}),
    ("controls", ("seed",), SEEDS[0]),
    ("fast", ("source",), None),
    ("fast", ("step_end",), [1, 2, 2, 4]),
    ("tiny", ("params", "prompt"), "otro"),
    ("tiny", ("params", "steps"), 50),
    ("tiny", ("history", 3, "step"), 5),
    ("tiny", ("peak_cuda_bytes",), 0),
])
def test_tampered(tmp_path, tag, keys, value):
    folder = make(tmp_path, SEEDS[0], True)
    path = folder / (tag + ".json")
    rec = target = read(path)
    for k in keys[:-1]:
        target = target[k]
    target[keys[-1]] = value
    save(path, rec)
    with pytest.raises(ValueError):
        audit.verify_condition(folder, Y, NAME, SEEDS[0], INPUT)


def test_inputs(tmp_path):
    folder = make(tmp_path, SEEDS[0], True)
    with pytest.raises(ValueError, match="input_hash"):
        audit.verify_condition(folder, Y, NAME, SEEDS[0], "a"*64)
    write_png(folder, "draw", np.zeros((256, 256, 3), np.uint8))
    path = folder / "controls.json"
    rec = read(path)
    rec["sha256"]["draw"] = sha(folder / "draw.png")
    save(path, rec)
    with pytest.raises(ValueError, match="draw"):
        audit.verify_condition(folder, Y, NAME, SEEDS[0], INPUT)


def test_png(tmp_path):
    seed = audit.GEN["seeds"][0]
    folder = make(tmp_path, seed, False)
    target = folder / "frozen.png"
    Image.new("RGB", (255, 256)).save(target)
    with pytest.raises(ValueError, match="frozen"):
        audit.verify_text(folder, seed)
    path = folder / "generation.json"
    rec = read(path)
    rec["sha256"]["frozen"] = sha(target)
    save(path, rec)
    with pytest.raises(ValueError, match="frozen"):
        audit.verify_text(folder, seed)
