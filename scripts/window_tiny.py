"""Texto y edición a partir de las sumas recibidas con un generador externo."""
import argparse
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil
from PIL import Image
import torch

from scripts.convert_tiny import SPEC, digest, validate
from scripts.window_input import (ROOT, CONTRACT, PROMPT, SEEDS, condition, effective_seed,
                                  measurement, queue, read, run_dir, save, sha, write_png)

GEN=read(ROOT/"data/window-generation.json")
CFG=4.
SIDE=256
STEPS=50
TAIL=6


def sequences(tokenizer,prompt):
    """Todas las palabras entran en ventanas CLIP. Se evita truncar el final."""
    n=tokenizer.model_max_length
    if n!=77:
        raise ValueError("Se esperaba contexto CLIP de 77 posiciones")
    tokens=tokenizer.encode(prompt,add_special_tokens=False,truncation=False,verbose=False)
    def pad(ids):
        return [tokenizer.bos_token_id,*ids,tokenizer.eos_token_id]+[tokenizer.pad_token_id]*(n-2-len(ids))
    parts=[pad(tokens[i:i+n-2]) for i in range(0,len(tokens),n-2)] or [pad([])]
    empty=[pad([]) for _ in parts]
    return torch.tensor(parts+empty,dtype=torch.long),len(tokens)


@torch.inference_mode()
def embeds(model,prompt):
    ids,length=sequences(model.tokenizer,prompt)
    encoded=model.text_encoder(ids.to(model.text_encoder.device))[0]
    positive,negative=encoded.chunk(2,dim=0)
    args=[x.reshape(1,-1,x.shape[-1]).contiguous() for x in (positive,negative)]
    if not all(torch.isfinite(x).all() for x in args):
        raise ArithmeticError("Texto no finito")
    return (*args,length)


def load(folder,device):
    from diffusers import StableDiffusionImg2ImgPipeline, StableDiffusionPipeline
    validate(folder)
    # Se mantienen los módulos en float32 por compatibilidad con la GPU del piloto.
    model=StableDiffusionPipeline.from_pretrained(folder,torch_dtype=torch.float32,
         local_files_only=True,use_safetensors=True,low_cpu_mem_usage=True)
    if type(model.scheduler).__name__!="DPMSolverMultistepScheduler":
        raise ValueError("Planificador diferente al registrado")
    model.to(device)
    other=StableDiffusionImg2ImgPipeline(**model.components)
    for branch in (model,other):
        branch.set_progress_bar_config(disable=True)
    return model,other


@torch.inference_mode()
def produce(pipe,encoded,folder,seed,prompt,pin,device,source=None):
    pos,neg,n=encoded
    folder.mkdir(exist_ok=True,parents=True)
    log=folder/"tiny.json"
    editing=source is not None
    steps=TAIL if editing else STEPS
    params=dict(model="segmind/tiny-sd",revision=read(SPEC)["revision"],prompt=prompt,seed=seed,
             source=sha256(source.tobytes()).hexdigest() if editing else None,manifest=pin,
             device=device,dtype="float32",tokens=n,windows=pos.shape[1]//77,steps=steps,
             scheduler=type(pipe.scheduler).__name__,full_plan=STEPS,guidance=CFG,side=SIDE)
    if log.exists():
        previous=read(log)
        if (previous["params"]!=params or sha(folder/"tiny.png")!=previous["sha256"]
                or len(previous["history"])!=steps):
            raise ValueError("La salida guardada pertenece a otra tarea")
        return
    options={"image":source,"strength":TAIL/STEPS} if editing else {"height":SIDE,"width":SIDE}
    gen=torch.Generator(device="cpu").manual_seed(seed)
    history=[]
    cuda=device=="cuda"
    if cuda:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    start=perf_counter()
    def check(model,i,t,d):
        if not torch.isfinite(d["latents"]).all():
            raise FloatingPointError("Trayectoria inválida en Tiny-SD")
        history.append(dict(step=i+1,t=float(t),elapsed=perf_counter()-start))
        return d
    result=pipe(prompt_embeds=pos,negative_prompt_embeds=neg,num_inference_steps=STEPS,
             guidance_scale=CFG,generator=gen,output_type="np",callback_on_step_end=check,**options)
    if result.nsfw_content_detected is not None and any(result.nsfw_content_detected):
        raise ValueError("Salida marcada por el filtro del modelo")
    rgb=result.images[0]
    if rgb.shape!=(SIDE,SIDE,3) or not np.isfinite(rgb).all() or len(history)!=steps:
        raise ArithmeticError("Salida inesperada en Tiny-SD")
    data=np.rint(np.clip(rgb,0,1)*255).astype(np.uint8)
    fingerprint=write_png(folder,"tiny",data)
    record=dict(params=params,history=history,sha256=fingerprint,seconds=perf_counter()-start,
         peak_cuda_bytes=torch.cuda.max_memory_allocated() if cuda else 0,
         reserved_bytes=torch.cuda.max_memory_reserved() if cuda else 0,
         sampled_rss_bytes=psutil.Process().memory_info().rss)
    save(log,record)
    print("tiny","image" if editing else "text",seed,steps,round(record["seconds"],2),"s",flush=True)


def main(args):
    start=perf_counter()
    a,b=load(args.model,args.device)
    pin=digest(args.model/"manifest.json")
    text_embed=embeds(a,GEN["prompt"])
    image_embed=embeds(a,PROMPT)
    print("Tiny-SD",args.device,"tokens",text_embed[-1],image_embed[-1],
          "setup",round(perf_counter()-start,2),"s",flush=True)
    if args.mode=="check":
        return
    if args.mode=="smoke":
        # Únicamente se prueba el circuito con una entrada ajena al examen.
        plain=Image.new("RGB",(SIDE,SIDE),(128,128,128))
        produce(b,image_embed,args.out/"smoke",1134,PROMPT,pin,args.device,plain)
        return
    if (CONTRACT["sampler_steps"],CONTRACT["tail_steps"])!=(STEPS,TAIL):
        raise ValueError("El plan de adquisición cambió")
    if args.mode in ("text","both"):
        for seed in GEN["seeds"]:
            produce(a,text_embed,args.text/str(seed),seed,GEN["prompt"],pin,args.device)
    if args.mode in ("condition","both"):
        for name in queue(args.inbox)[args.first:args.limit]:
            measured=condition(measurement(args.inbox,name))
            for nominal in SEEDS:
                out=run_dir(args.out,name,nominal)
                produce(b,image_embed,out,effective_seed(name,nominal),PROMPT,pin,args.device,measured)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("model","out","text","inbox"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--mode",choices=("check","smoke","text","condition","both"),default="both")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--limit",type=int,default=20)
    p.add_argument("--device",choices=("cpu","cuda"),default="cuda")
    args=p.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(1)
    if args.device=="cuda":
        torch.cuda.set_per_process_memory_fraction(.60)
    main(args)
