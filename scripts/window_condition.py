"""G28. Seis trayectorias de Klein Base por lectura y semilla, más edición rápida."""
import argparse
import gc
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil
from safetensors.torch import load_file
import torch

from scripts.generate_base import delta_hook, velocity, schedule, GUIDANCE, STEPS, SIDE
from scripts.window_input import (BASE, CONFIG, CONTRACT, PROMPT, SEEDS, condition, effective_seed,
                                   measurement, queue, read, run_dir, save, sha, write_png)
from scripts.window_generate import fast_one, prepare_prompt
from vida_forge.flux import MODELS
from vida_forge.head import assemble, decode, read_heads, safe_write
from vida_forge.stream import low_memory_pipeline
from vida_forge.window_policy import guidance_map, named_seed
from vida_forge.window_round import EXTRA, extra_rates

TAIL=CONTRACT["tail_steps"]
START=STEPS-TAIL


def guided_velocity(state,velocity0,anchor,gains,sigma):
    """Se desplaza la predicción limpia hacia el dato observado, no hacia la verdad."""
    if gains.shape!=(3,state.shape[1],1) or state.shape!=velocity0.shape:
        raise ValueError("Dimensiones incompatibles")
    return (1-gains)*velocity0 + gains*((state-anchor)/sigma)


def protected_hook(head):
    """Aplica el mismo ajuste de rango cuatro por fila que en la terna de referencia."""
    def hook(module,inputs,output):
        if len(output) not in (3,6):
            raise ValueError("Se requieren ternas completas")
        return torch.cat([row+head(inputs[0][i:i+1]) for i,row in enumerate(output.split(1))])
    return hook


def predict_group(pipe,hook,state,cond,null,ids,time,together):
    handle=pipe.transformer.proj_out.register_forward_hook(hook)
    try:
        return velocity(pipe,state,cond,null,ids,time,together)
    finally:
        handle.remove()


def predict_all(pipe,heads,state,anchor,gains,sigma,cond,null,ids,time,together,first):
    """El primer estado es idéntico. La velocidad protegida se puede reutilizar antes de guiar."""
    plain=predict_group(pipe,delta_hook(heads),state[:3],cond,null,ids,time,together)
    if first:
        if not torch.equal(state[2:3].expand_as(state[3:]),state[3:]):
            raise ValueError("No se comparten velocidades entre trayectorias diferentes")
        before=plain[2:3].expand_as(state[3:])
    else:
        before=predict_group(pipe,protected_hook(heads["protected"]),state[3:],cond,null,ids,time,together)
    guided=guided_velocity(state[3:],before,anchor,gains,sigma)
    return torch.cat((plain,guided))


def predict_extra(pipe,heads,state,anchor,gains,sigma,cond,null,ids,time,together,first):
    """G30. Tres controles con el mismo ajuste protegido y señales diferentes."""
    raw=predict_group(pipe,protected_hook(heads["protected"]),state,cond,null,ids,time,together)
    return guided_velocity(state,raw,anchor,gains,sigma)


def rates(y,name):
    # Misma permutación para ambas semillas. Varía únicamente el ruido generativo.
    seed=named_seed("shuffle",name)
    return np.stack([guidance_map(y,size=16,kind=k,seed=seed)
                     for k in BASE[3:]]).reshape(3,256,1)


def resume(folder,params,initial):
    log=folder/"checkpoint.json"
    if not log.exists():
        return [],initial,True
    rec=read(log)
    history=rec["history"]
    if (not 1<=len(history)<=TAIL or rec["params"]!=params or
            [h["index"] for h in history]!=list(range(START,START+len(history)))):
        raise ValueError("Los parámetros guardados son de otro experimento")
    end=START+len(history)
    path=folder/f"conditional-{(end-1)%2}.safetensors"
    if (history[-1]["index"]!=end-1 or rec["state_file"]!=path.name
            or rec["sha256"]!=sha(path)):
        raise ValueError("Paso de reanudación incoherente")
    state=load_file(path)["state"]
    if state.shape!=initial.shape or state.dtype!=initial.dtype or not torch.isfinite(state).all():
        raise ValueError("Estado de reanudación incorrecto")
    return history,state.to(initial.device),history[-1]["joint_cfg"]


def fingerprint(x):
    return sha256(x.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def validate_existing(path,identity):
    rec=read(path)
    if (any(rec["params"].get(k)!=v for k,v in identity.items())
            or [h["index"] for h in rec["history"]]!=list(range(START,STEPS))
            or any(sha(path.with_name(k+".png"))!=rec["sha256"][k] for k in identity["methods"])):
        raise ValueError("Ejecución guardada incompatible")


@torch.inference_mode()
def base_one(pipe,heads,embeddings,fit,folder,y,name,nominal,input_hash,text_hash,*,joint=True,extra=False):
    device=torch.device("cuda")
    seed=effective_seed(name,nominal)
    rgb=condition(y)
    labels=EXTRA if extra else BASE
    estimate=predict_extra if extra else predict_all
    rates_np=extra_rates(y) if extra else rates(y,name)
    identity=dict(model=MODELS["base"][0],revision=MODELS["base"][1],prompt=PROMPT,
                  input_hash=input_hash,fit_digest=fit,contract=sha(CONFIG),text=text_hash,
                  methods=list(labels),seed=seed,nominal=nominal,guidance=GUIDANCE,
                  steps=STEPS,tail=TAIL,side=SIDE,condition=sha256(rgb.tobytes()).hexdigest(),
                  gains=sha256(rates_np.tobytes()).hexdigest())
    record=folder/"base.json"
    if record.exists():
        validate_existing(record,identity)
        return
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t0=perf_counter()
    cond,null=embeddings
    z,_=assemble(pipe.vae,np.asarray(rgb,np.float32)/255,[0.],seed)
    anchor=pipe._pack_latents(z)
    noise,ids=pipe.prepare_latents(1,pipe.transformer.config.in_channels//4,SIDE,SIDE,
                                  torch.float32,device,torch.Generator(device="cpu").manual_seed(seed))
    ids=ids.expand(3,-1,-1).contiguous()
    times=schedule(pipe,anchor.shape[1],STEPS,device)
    scales=pipe.scheduler.sigmas[START:STEPS].to(device)
    if (anchor.shape!=(1,256,128) or noise.shape!=anchor.shape or len(scales)!=TAIL
            or not torch.all((scales>0)&(scales<=1))):
        raise ValueError("La representación o los pasos no coinciden con el protocolo")
    gains=torch.from_numpy(rates_np).to(anchor)
    original=(1-scales[0])*anchor+scales[0]*noise
    params=dict(**identity,anchor_tensor=fingerprint(anchor),noise=fingerprint(noise),
                times=times[START:].cpu().tolist(),sigmas=scales.cpu().tolist())
    history,state,together=resume(folder,params,original.expand(len(labels),-1,-1).clone().contiguous())
    together=joint and together
    pipe.scheduler.set_begin_index(START+len(history))
    setup=perf_counter()-t0
    peak_setup=torch.cuda.max_memory_allocated()
    for i in range(START+len(history),STEPS):
        t0=perf_counter()
        torch.cuda.reset_peak_memory_stats()
        retry=False
        args=(pipe,heads,state,anchor,gains,scales[i-START],cond,null,ids,times[i])
        try:
            v=estimate(*args,together,i==START)
        except torch.cuda.OutOfMemoryError:
            if not together:
                raise
            together,retry=False,True
        if retry:
            torch.cuda.empty_cache()
            v=estimate(*args,False,i==START)
        state=pipe.scheduler.step(v,times[i],state,return_dict=False)[0]
        if not torch.isfinite(state).all():
            raise FloatingPointError("Trayectoria no finita")
        slot=folder/f"conditional-{i%2}.safetensors"
        safe_write(slot,{"state":state})
        elapsed=perf_counter()-t0
        history.append(dict(index=i,seconds=elapsed,joint_cfg=together,retry=retry,
             shared_velocity=not extra and i==START,peak_cuda_bytes=torch.cuda.max_memory_allocated(),
             reserved_bytes=torch.cuda.max_memory_reserved(),sampled_rss_bytes=psutil.Process().memory_info().rss))
        save(folder/"checkpoint.json",dict(params=params,history=history,state_file=slot.name,sha256=sha(slot)))
        print("step",i+1,"/",STEPS,"s",round(elapsed,2),"peak",history[-1]["peak_cuda_bytes"],flush=True)
    t0=perf_counter()
    torch.cuda.reset_peak_memory_stats()
    hashes={}
    for j,part in enumerate(state.split(3)):
        decoded=decode(pipe.vae,part)
        for k,image in zip(labels[3*j:3*j+3],decoded):
            hashes[k]=write_png(folder,k,np.rint(255*image).astype(np.uint8))
    decode_time=perf_counter()-t0
    save(record,dict(params=params,history=history,sha256=hashes,
              setup_seconds=setup,decode_seconds=decode_time,steps_seconds=sum(h["seconds"] for h in history),
              peak_cuda_bytes=max(peak_setup,torch.cuda.max_memory_allocated(),
                                  max(h["peak_cuda_bytes"] for h in history))))


def main(args):
    if (STEPS,GUIDANCE,SIDE,TAIL,CONTRACT["fast_steps"])!=(50,4,256,6,4):
        raise ValueError("Presupuesto no previsto")
    names=queue(args.inbox)[args.first:args.limit]
    if args.phase in ("fast","both"):
        encoded=prepare_prompt(args.fast,args.context/"fast",PROMPT)
        gc.collect()
        with low_memory_pipeline(args.fast) as pipe:
            for i,name in enumerate(names):
                rgb=condition(measurement(args.inbox,name))
                print("fast scene",i+1,flush=True)
                for nominal in SEEDS:
                    folder=run_dir(args.out,name,nominal)
                    fast_one(pipe,encoded,folder,PROMPT,effective_seed(name,nominal),image=rgb)
        del pipe,encoded
        gc.collect()
        torch.cuda.empty_cache()
    if args.phase in ("base","both","rounding"):
        root=args.context/"base"
        prepare_prompt(args.base,root,PROMPT)
        path=root/"text.safetensors"
        text=load_file(path)
        embeddings=[text[k].to("cuda").expand(3,-1,-1).contiguous() for k in ("text","empty")]
        heads={k:v.to("cuda") for k,v in read_heads(args.heads).items()}
        fit=sha(args.heads/"fit.json")
        text_hash=sha(path)
        gc.collect()
        with low_memory_pipeline(args.base,variant="base") as pipe:
            for i,name in enumerate(names):
                y=measurement(args.inbox,name)
                input_hash=sha(args.inbox/(name+".sum"))
                extra=args.phase=="rounding"
                for nominal in (SEEDS[:1] if extra else SEEDS):
                    print("supplement" if extra else "base scene",i+1,"/",len(names),"seed",nominal,flush=True)
                    folder=run_dir(args.out,name,nominal)
                    if extra:
                        folder=folder/"rounding"
                        folder.mkdir(exist_ok=True)
                    base_one(pipe,heads,embeddings,fit,folder,y,name,nominal,input_hash,text_hash,
                             joint=not args.separate,extra=extra)
                    gc.collect()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("inbox","fast","base","heads","out","context"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--phase",choices=("fast","base","both","rounding"),default="both")
    p.add_argument("--separate",action="store_true")
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--limit",type=int,default=20)
    args=p.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(.60)
    main(args)
