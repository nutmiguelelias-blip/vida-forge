"""Una generación desde ruido puro, emparejada por semilla y reanudable por paso."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image
import psutil
import torch
from safetensors.torch import load_file

from vida_forge.flux import MODELS
from vida_forge.head import PROMPT, read_heads, decode, safe_write, sha
from vida_forge.learn import _save_json
from vida_forge.stream import low_memory_pipeline

TAGS = ("frozen", "plain", "protected")
SEED = 412906
STEPS = 50
GUIDANCE = 4.
SIDE = 256


def delta_hook(heads):
    """Cada rama conserva su propia trayectoria. La rama congelada no se modifica."""
    def hook(module, inputs, output):
        if len(output) not in (3, 6):
            raise ValueError("El lote debe contener ternas completas")
        parts = []
        for i, group in enumerate(output.split(1)):
            name = TAGS[i % len(TAGS)]
            if name != "frozen":
                group = group + heads[name](inputs[0][i:i+1])
            parts.append(group)
        return torch.cat(parts, dim=0)
    return hook


def guidance(conditional, empty, strength=GUIDANCE):
    return empty+strength*(conditional-empty)


def schedule(pipe, resolution, steps, device):
    from diffusers.pipelines.flux2.pipeline_flux2_klein import compute_empirical_mu, retrieve_timesteps
    sigmas = None if getattr(pipe.scheduler.config,"use_flow_sigmas",False) else np.linspace(1.,1/steps,steps)
    times, _ = retrieve_timesteps(pipe.scheduler, steps, device, sigmas=sigmas,
                                  mu=compute_empirical_mu(resolution,steps))
    return times


def velocity(pipe, latents, cond, null, image_ids, time, together):
    def call(state,text,ids):
        txt = pipe._prepare_text_ids(text).to(state.device)
        prediction = pipe.transformer(
            hidden_states=state, timestep=time.expand(len(state)).to(state.dtype)/1000,
            guidance=None, encoder_hidden_states=text, txt_ids=txt, img_ids=ids,
            return_dict=False)[0]
        return prediction[:, :state.shape[1]]
    if together:
        pair = call(torch.cat((latents, latents)), torch.cat((cond, null)),
                    torch.cat((image_ids,image_ids)))
        pos, neg = pair.chunk(2)
    else:
        pos = call(latents,cond,image_ids)
        neg = call(latents,null,image_ids)
    return guidance(pos,neg)


@torch.inference_mode()
def run(pipe, root, target, together=True, *, seed=SEED, prompt=PROMPT, text_root=None):
    device = torch.device("cuda")
    target.mkdir(parents=True,exist_ok=True)
    heads = {k:v.to(device) for k,v in read_heads(root).items()}
    text_root = root if text_root is None else text_root
    record = json.loads((text_root/"text.json").read_text(encoding="utf8"))
    if sha(text_root/"text.safetensors") != record["sha256"] or record["prompt"] != prompt:
        raise ValueError("Huella de texto alterada")
    text = load_file(text_root/"text.safetensors")
    cond, null = [text[k].to(device).expand(3,-1,-1).contiguous() for k in ("text","empty")]
    gen = torch.Generator(device="cpu").manual_seed(seed)
    initial, ids = pipe.prepare_latents(1,pipe.transformer.config.in_channels//4,SIDE,SIDE,
                                        torch.float32,device,gen)
    state = initial.expand(3,-1,-1).clone().contiguous()
    image_ids = ids.expand(3,-1,-1).contiguous()
    times = schedule(pipe,state.shape[1],STEPS,device)
    params = dict(model=MODELS["base"][0], revision=MODELS["base"][1], prompt=prompt,
                  fit_digest=sha(root/"fit.json"), side=SIDE, guidance=GUIDANCE, steps=STEPS,
                  seed=seed, initial_sha256=sha256(initial.cpu().numpy().tobytes()).hexdigest(),
                  times=times.cpu().tolist())
    history = []
    log = target/"progress.json"
    if log.exists():
        previous = json.loads(log.read_text(encoding="utf8"))
        path = target/previous["state_file"]
        if previous["params"] != params or sha(path) != previous["state_sha256"]:
            raise ValueError("Reanudación incompatible")
        history = previous["history"]
        state = load_file(path)["latents"].to(device)
        together = together and history[-1]["joint_cfg"]
    pipe.scheduler.set_begin_index(len(history))
    handle = pipe.transformer.proj_out.register_forward_hook(delta_hook(heads))
    try:
        for i in range(len(history), len(times)):
            t0 = perf_counter()
            torch.cuda.reset_peak_memory_stats()
            retried = False
            try:
                change = velocity(pipe,state,cond,null,image_ids,times[i],together)
            except torch.cuda.OutOfMemoryError:
                if not together:
                    raise
                together, retried = False, True
            if retried:
                torch.cuda.empty_cache()
                change = velocity(pipe,state,cond,null,image_ids,times[i],False)
            state = pipe.scheduler.step(change,times[i],state,return_dict=False)[0]
            if not torch.isfinite(state).all():
                raise FloatingPointError("Generación inestable")
            slot = target/f"trajectory-{i%2}.safetensors"
            safe_write(slot,dict(latents=state))
            elapsed = perf_counter()-t0
            history.append(dict(step=i+1, joint_cfg=together, fallback=retried, seconds=elapsed,
                                peak_cuda_bytes=torch.cuda.max_memory_allocated(),
                                sampled_rss_bytes=psutil.Process().memory_info().rss))
            _save_json(log,dict(params=params,history=history,state_file=slot.name,state_sha256=sha(slot)))
            print(i+1, "/", len(times), round(elapsed,2), "s", history[-1]["peak_cuda_bytes"],flush=True)
    finally:
        handle.remove()
    result = {}
    for tag,image in zip(TAGS,decode(pipe.vae,state)):
        path = target/(tag+".png")
        Image.fromarray(np.rint(255*image).astype(np.uint8)).save(path)
        result[tag] = sha(path)
    _save_json(target/"generation.json",dict(params=params,history=history,sha256=result,
                                              peak_cuda_bytes=torch.cuda.max_memory_allocated()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("model","root","out"):
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--separate", action="store_true")
    args = p.parse_args()
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(.60)
    with low_memory_pipeline(args.model,variant="base") as pipeline:
        run(pipeline,args.root,args.out,not args.separate)
