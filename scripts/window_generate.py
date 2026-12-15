"""G28. Texto a imagen. Seis semillas equiparadas e imágenes independientes del examen."""
from argparse import ArgumentParser
import gc
import json
from pathlib import Path
from time import perf_counter
import psutil
from safetensors.torch import load_file
import torch

from scripts.generate_base import run, TAGS
from vida_forge.flux import MODELS
from vida_forge.head import sha, safe_write
from vida_forge.learn import _save_json
from vida_forge.stream import low_memory_pipeline, embed_prompts

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"data/window-generation.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def prepare_prompt(path, out, prompt):
    out.mkdir(parents=True,exist_ok=True)
    metadata=out/"text.json"
    embedding=out/"text.safetensors"
    if not metadata.exists():
        start=perf_counter()
        tensor=embed_prompts(path, [prompt,""])
        safe_write(embedding,dict(text=tensor[:1].clone(), empty=tensor[1:].clone()))
        _save_json(metadata,dict(sha256=sha(embedding),prompt=prompt,seconds=perf_counter()-start))
    rec=read(metadata)
    if rec["prompt"]!=prompt or sha(embedding)!=rec["sha256"]:
        raise ValueError("Texto o representación cambiados")
    return load_file(embedding)["text"]


@torch.inference_mode()
def fast_one(pipe, text, folder, prompt, seed, image=None):
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/"fast.png"
    record=folder/"fast.json"
    from hashlib import sha256
    source=sha256(image.tobytes()).hexdigest() if image else None
    if record.exists():
        meta=read(record)
        if ((meta["prompt"],meta["seed"],meta["source"],meta["sha256"]) !=
                (prompt,seed,source,sha(target))):
            raise ValueError("Archivo rápido incoherente")
        return
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    start=perf_counter()
    generator=torch.Generator(device="cpu").manual_seed(seed)
    times=[]
    def check(pipeline, index, timestep, tensors):
        if not torch.isfinite(tensors["latents"]).all():
            raise ArithmeticError("Trayectoria no finita")
        torch.cuda.synchronize()
        times.append(perf_counter()-start)
        return tensors
    result=pipe(prompt_embeds=text.to("cuda"),generator=generator,image=image,height=256,width=256,
                num_inference_steps=4,guidance_scale=1.,output_type="pil",callback_on_step_end=check)
    torch.cuda.synchronize()
    output=result.images[0]
    if output.size!=(256,256) or output.mode!="RGB" or len(times)!=4:
        raise ArithmeticError("Salida inesperada")
    output.save(target)
    meta=dict(model=MODELS["fast"][0],revision=MODELS["fast"][1],prompt=prompt,seed=seed,
              source=source,side=256,steps=4,guidance=1.,sha256=sha(target),
              seconds=perf_counter()-start,step_end=times,peak_cuda_bytes=torch.cuda.max_memory_allocated(),
              reserved_bytes=torch.cuda.max_memory_reserved())
    _save_json(record,meta)
    print("fast",seed,"OK",round(meta["seconds"],2),flush=True)


def main(args):
    cfg=read(CONFIG)
    if cfg["side"]!=256 or cfg["fast_steps"]!=4 or cfg["base_steps"]!=50 or cfg["base_cfg"]!=4:
        raise ValueError("Presupuesto no admitido")
    seeds=cfg["seeds"][args.first:args.limit]
    if args.phase in ("fast","all"):
        text=prepare_prompt(args.fast,args.out/"fast-text",cfg["prompt"])
        gc.collect()
        with low_memory_pipeline(args.fast) as pipe:
            for s in seeds:
                fast_one(pipe,text,args.out/str(s),cfg["prompt"],s)
        del pipe, text
        gc.collect()
        torch.cuda.empty_cache()
    if args.phase in ("base","all"):
        prepare_prompt(args.base,args.out/"base-text",cfg["prompt"])
        gc.collect()
        with low_memory_pipeline(args.base,variant="base") as pipe:
            for s in seeds:
                print("base",s,flush=True)
                target=args.out/str(s)
                if (target/"generation.json").exists():
                    meta=read(target/"generation.json")
                    ps=meta["params"]
                    if (ps["prompt"]!=cfg["prompt"] or ps["seed"]!=s or ps["fit_digest"]!=sha(args.heads/"fit.json")
                            or any(sha(target/(k+".png"))!=meta["sha256"][k] for k in TAGS)):
                        raise ValueError("Guardado final incompatible")
                    continue
                run(pipe,args.heads,target,True,seed=s,prompt=cfg["prompt"],text_root=args.out/"base-text")
                gc.collect()


if __name__=="__main__":
    p=ArgumentParser()
    for name in ("fast","base","heads","out"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--phase",choices=("fast","base","all"),default="all")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--limit",type=int,default=6)
    args=p.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(.60)
    main(args)
