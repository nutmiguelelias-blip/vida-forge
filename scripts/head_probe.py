"""Experimento de un paso con la proyección de FLUX.2 Klein Base 4B."""
import argparse
import json
from pathlib import Path
import secrets
from time import perf_counter

import numpy as np
import psutil
from safetensors.torch import load_file
import torch

from scripts.summary import paired
from vida_forge.evaluator import evaluate
from vida_forge.flux import MODELS
from vida_forge.head import (PROMPT, TRAIN_SCENES, TRAIN_KEY, TEST_SCENES, TIMES, cache_features,
                             chart, decode, read_heads, safe_write, sha, train_heads)
from vida_forge.learn import _save_json
from vida_forge.stream import embed_prompts, low_memory_pipeline

VARIANTS = ["frozen", "plain", "protected"]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepare_text(model, root):
    if (root/"text.json").exists():
        if sha(root/"text.safetensors") != read(root/"text.json")["sha256"]:
            raise ValueError("Texto inconsistente")
        return
    t0 = perf_counter()
    emb = embed_prompts(model, [PROMPT, ""])
    safe_write(root/"text.safetensors", dict(text=emb[:1].clone(), empty=emb[1:].clone()))
    _save_json(root/"text.json", dict(sha256=sha(root/"text.safetensors"),
                                      seconds=perf_counter()-t0, prompt=PROMPT))


def features(model, root, test, replay):
    text = load_file(root/"text.safetensors")["text"]
    if sha(root/"text.safetensors") != read(root/"text.json")["sha256"]:
        raise ValueError("Texto alterado")
    if test:
        read_heads(root)
        vault = root/"vault"
        vault.mkdir(exist_ok=True)
        keyfile = vault/"key.json"
        if not keyfile.exists():
            key = replay or secrets.token_hex(32)
            if len(bytes.fromhex(key)) != 32 or key == TRAIN_KEY:
                raise ValueError("Clave de prueba no válida")
            _save_json(keyfile, dict(key=key, fitted=sha(root/"fit.json")))
        cfg = read(keyfile)
        if cfg["fitted"] != sha(root/"fit.json"):
            raise ValueError("Se modificó el ajuste")
        key = cfg["key"]
        output = root/"test"
    else:
        if (root/"vault").exists():
            raise FileExistsError("El ajuste ya está cerrado")
        key, output, vault = TRAIN_KEY, root/"train", None
    with low_memory_pipeline(model, variant="base") as pipe:
        records = cache_features(pipe, text, key, output, TEST_SCENES if test else TRAIN_SCENES,
                                 answers=vault)
    if test:
        _save_json(root/"commit.json", dict(key=sha(keyfile), fit=sha(root/"fit.json"), inputs=records,
                                             answers=[sha(vault/f"scene-{i:03d}.safetensors")
                                                      for i in range(TEST_SCENES)]))
    else:
        report = train_heads(root)
        print("Entrenados", {tag:x["parameters"] for tag,x in report.items()})


@torch.inference_mode()
def predict(model, root):
    from diffusers import AutoencoderKLFlux2
    commit = read(root/"commit.json")
    if sha(root/"fit.json") != commit["fit"] or (root/"lock.json").exists():
        raise ValueError("Ajuste alterado o entrega ya cerrada")
    heads = read_heads(root)
    vae = AutoencoderKLFlux2.from_pretrained(model/"vae", local_files_only=True,
                                            use_safetensors=True, torch_dtype=torch.float32)
    vae.enable_slicing()
    vae.eval().to("cuda")
    target = root/"predictions"
    target.mkdir(exist_ok=True)
    hashes = []
    start = perf_counter()
    for i in range(TEST_SCENES):
        file = root/"test"/f"scene-{i:03d}.safetensors"
        if sha(file) != commit["inputs"][i]:
            raise ValueError("Entrada modificada")
        item = load_file(file)
        if set(item) != {"hidden", "noisy", "frozen", "time"}:
            raise ValueError("Canal de respuesta prohibido")
        predictions = {}
        for tag in VARIANTS:
            v = item["frozen"]
            if tag != "frozen":
                v = v + heads[tag](item["hidden"])
            z = item["noisy"]-item["time"][:, None, None]*v
            predictions[tag] = v
            predictions[tag+"_rgb"] = torch.from_numpy(decode(vae,z))
        safe_write(target/file.name, predictions)
        hashes.append(sha(target/file.name))
        print("Entrega", i+1, flush=True)
    _save_json(root/"lock.json", dict(commit=sha(root/"commit.json"), predictions=hashes,
                                       seconds=perf_counter()-start))


def summarize(rows):
    result = {}
    fields = ("flow_mse","mae","ssim","damage","repair")
    for level in [None,*TIMES]:
        subset = [r for r in rows if level is None or r["time"] == level]
        scenes = sorted({r["scene"] for r in subset})
        values = {}
        delta = {}
        for tag in VARIANTS:
            values[tag] = {}
            for field in fields:
                values[tag][field] = np.array([np.mean([r[field] for r in subset
                                if r["scene"] == scene and r["variant"] == tag]) for scene in scenes])
        for lhs,rhs in [("protected","plain"), ("protected","frozen"), ("plain","frozen")]:
            delta[lhs+"-"+rhs] = {k:paired(values[lhs][k]-values[rhs][k]) for k in fields}
        result[str(level) if level else "all"] = dict(
            means={v:{k:float(z.mean()) for k,z in group.items()} for v,group in values.items()},
            paired=delta)
    return result


def grade(root):
    commit = read(root/"commit.json")
    lock = read(root/"lock.json")
    if (lock["commit"] != sha(root/"commit.json") or commit["key"] != sha(root/"vault/key.json")
            or commit["fit"] != sha(root/"fit.json")):
        raise ValueError("Cierre no válido")
    secret = read(root/"vault/key.json")["key"]
    rows = []
    for i in range(TEST_SCENES):
        name = f"scene-{i:03d}.safetensors"
        if (sha(root/"predictions"/name) != lock["predictions"][i]
                or sha(root/"vault"/name) != commit["answers"][i]):
            raise ValueError("Datos alterados")
        answers = load_file(root/"vault"/name)["target"]
        images = load_file(root/"predictions"/name)
        ref = chart(secret, i)
        for j,t in enumerate(TIMES):
            base = images["frozen_rgb"][j].numpy()
            old = np.abs(base-ref).mean(-1)
            for tag in VARIANTS:
                rgb = images[tag+"_rgb"][j].numpy()
                error = np.abs(rgb-ref).mean(-1)
                quality = evaluate(ref, rgb)[0]
                rows.append(dict(scene=i, time=t, variant=tag,
                                 flow_mse=float((images[tag][j]-answers[j]).square().mean()),
                                 damage=float(((old <= .025) & (error > .05)).mean()),
                                 repair=float(((old > .05) & (error <= .025)).mean()),
                                 mae=quality["mae"], ssim=quality["ssim"]))
    result = summarize(rows)
    resources = {}
    for tag, n in [("train",TRAIN_SCENES),("test",TEST_SCENES)]:
        records = [read(root/tag/f"scene-{i:03d}.json") for i in range(n)]
        resources[tag] = dict(seconds=sum(r["seconds"] for r in records),
                              peak_cuda_bytes=max(r["peak_cuda_bytes"] for r in records))
    _save_json(root/"report.json", dict(model=MODELS["base"][0], revision=MODELS["base"][1],
                                         test_seed=secret, fit=read(root/"fit.json"), resources=resources,
                                         commit=commit, lock=lock, rows=rows, summary=result))
    print(result["all"]["means"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["text","train","test","predict","grade"])
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--replay")
    a = parser.parse_args()
    a.root.mkdir(exist_ok=True, parents=True)
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    if a.step != "grade":
        torch.cuda.set_per_process_memory_fraction(.60)
    if a.step == "text":
        prepare_text(a.model,a.root)
    if a.step in ("train","test"):
        features(a.model,a.root,a.step=="test",a.replay)
    if a.step == "predict":
        predict(a.model,a.root)
    if a.step == "grade":
        grade(a.root)
