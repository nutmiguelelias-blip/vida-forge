"""Batería reanudable. Ejecuta únicamente el modelo rápido y pesos locales."""
import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import psutil
import torch
from safetensors.torch import load_file

from vida_forge.flux import MODELS
from vida_forge.scenes import scene_input
from vida_forge.stream import low_memory_pipeline
from scripts.encode_flux import SCENES


def file_hash(path):
    with path.open("rb") as f:
        import hashlib
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_embedding(entry, folder):
    name = entry["case"]
    record = json.loads((folder/(name+".json")).read_text(encoding="utf8"))
    tensor = load_file(folder/(name+".safetensors"))["embedding"]
    if (record["prompt_sha256"] != sha256(entry["prompt"].encode()).hexdigest()
            or record["embedding_sha256"] != sha256(tensor.numpy().tobytes()).hexdigest()
            or record["revision"] != MODELS["fast"][1] or tensor.shape != (1, 512, 7680)):
        raise ValueError("Codificación cambiada o no compatible")
    return tensor, record


@torch.inference_mode()
def run_one(pipe, item, args, seed):
    name = item["case"]
    target = args.out/(name+"-"+str(seed))
    record = target.with_suffix(".json")
    png = target.with_suffix(".png")
    if record.exists():
        info = json.loads(record.read_text(encoding="utf8"))
        if (file_hash(png) != info["sha256"] or info["side"] != args.side or
                info["text"]["prompt_sha256"] != sha256(item["prompt"].encode()).hexdigest()):
            raise ValueError("Resultado modificado. Usa otro destino.")
        print("Reutilizando", target.name, flush=True)
        return
    image, boxes = scene_input(name, args.side, args.data)
    tensor, text_record = read_embedding(item, args.embeddings)
    generator = torch.Generator(device="cpu").manual_seed(seed)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    process = psutil.Process()
    times, rss = [], []
    start = perf_counter()

    def check(pipeline, i, t, tensors):
        if not torch.isfinite(tensors["latents"]).all():
            raise ArithmeticError("Latentes con valores no finitos")
        torch.cuda.synchronize()
        elapsed = perf_counter()-start
        times.append(elapsed)
        rss.append(process.memory_info().rss)
        print(name, seed, "paso", i+1, round(elapsed, 2), "s", flush=True)
        return tensors

    result = pipe(prompt_embeds=tensor.to("cuda"), generator=generator,
                  image=image, height=args.side, width=args.side, num_inference_steps=4,
                  guidance_scale=1., output_type="pil", callback_on_step_end=check)
    torch.cuda.synchronize()
    elapsed = perf_counter()-start
    candidate = result.images[0]
    if candidate.size != (args.side, args.side) or candidate.mode != "RGB":
        raise ValueError("Dimensiones o modo inesperados")
    if max(hi-lo for lo, hi in candidate.getextrema()) < 4:
        raise ArithmeticError("Imagen casi constante")
    candidate.save(png)
    info = dict(case=name, task=item["task"], seed=seed, side=args.side, steps=4, guidance=1.,
                model=MODELS["fast"][0], revision=MODELS["fast"][1], sha256=file_hash(png),
                rgb_sha256=sha256(candidate.tobytes()).hexdigest(), protected_boxes=boxes,
                input_rgb_sha256=None if image is None else sha256(image.tobytes()).hexdigest(),
                device=torch.cuda.get_device_name(0), torch=str(torch.__version__), cuda=torch.version.cuda,
                dtype="float32", text=text_record, gpu_peak_bytes=torch.cuda.max_memory_allocated(),
                gpu_reserved_bytes=torch.cuda.max_memory_reserved(),
                sampled_rss_bytes=max(rss+[process.memory_info().rss]), generative_s=elapsed,
                cumulative_step_s=times)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(info, indent=2)+"\n", encoding="utf8")
    tmp.replace(record)
    print("Guardado", png.name, round(elapsed, 2), "s", info["gpu_peak_bytes"], flush=True)


def main(args):
    if not torch.cuda.is_available():
        raise RuntimeError("Falta una GPU CUDA para esta ruta")
    torch.set_num_threads(2)
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.cuda.set_per_process_memory_fraction(.60)
    args.out.mkdir(parents=True, exist_ok=True)
    items = {c["case"]:c for c in json.loads(SCENES.read_text(encoding="utf8"))}
    if not set(args.cases).issubset(items):
        raise ValueError("Escena desconocida")
    if "history" in args.cases and args.data is None:
        raise ValueError("Para la foto histórica se requiere --data")
    with low_memory_pipeline(args.model) as pipe:
        for offset in range(args.first, args.first+args.count):
            for name in args.cases:
                item = items[name]
                run_one(pipe, item, args, item["seed"]+offset)
                gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for k in ("model", "embeddings", "out"):
        parser.add_argument("--"+k, type=Path, required=True)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--cases", nargs="+", default=["cafe"])
    parser.add_argument("--side", type=int, choices=(256, 320, 384, 448, 512), default=384)
    parser.add_argument("--first", type=int, choices=range(8), default=0)
    parser.add_argument("--count", type=int, choices=range(1, 9), default=1)
    main(parser.parse_args())
