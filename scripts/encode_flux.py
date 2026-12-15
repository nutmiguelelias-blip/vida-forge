"""Codifica en lotes pequeños los textos de la batería. Solo usa pesos locales."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import psutil
import torch
from safetensors.torch import save_file

from vida_forge.stream import embed_prompts
from vida_forge.flux import MODELS

SCENES = Path(__file__).resolve().parents[1]/"data/scenarios.json"


def encode(folder, output, batch=2):
    output.mkdir(parents=True, exist_ok=True)
    cases = json.loads(SCENES.read_text(encoding="utf8"))
    todo = []
    for item in cases:
        name = item["case"]
        digest = sha256(item["prompt"].encode()).hexdigest()
        if (output/(name+".safetensors")).is_file():
            info = json.loads((output/(name+".json")).read_text(encoding="utf8"))
            if info["prompt_sha256"] != digest or info["revision"] != MODELS["fast"][1]:
                raise ValueError("Han cambiado el modelo o el texto. Usa otro directorio.")
        else:
            todo.append(item)
    for offset in range(0, len(todo), batch):
        group = todo[offset:offset+batch]
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        t = perf_counter()
        values = embed_prompts(folder, [item["prompt"] for item in group])
        elapsed = perf_counter()-t
        for i, item in enumerate(group):
            name = item["case"]
            text = values[i:i+1].clone()
            info = dict(case=name, revision=MODELS["fast"][1],
                        prompt_sha256=sha256(item["prompt"].encode()).hexdigest(),
                        embedding_sha256=sha256(text.numpy().tobytes()).hexdigest(),
                        batch=[x["case"] for x in group], batch_seconds=elapsed,
                        peak_cuda_bytes=torch.cuda.max_memory_allocated(),
                        process_rss=psutil.Process().memory_info().rss)
            (output/(name+".json")).write_text(json.dumps(info, indent=2)+"\n", encoding="utf8")
            tmp = output/(name+".tmp")
            save_file(dict(embedding=text), tmp)
            tmp.replace(output/(name+".safetensors"))
            print(json.dumps(info), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--batch", type=int, choices=(1, 2, 3, 4), default=2)
    args = parser.parse_args()
    torch.set_num_threads(2)
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.cuda.set_per_process_memory_fraction(0.58)
    encode(args.model, args.out, args.batch)
