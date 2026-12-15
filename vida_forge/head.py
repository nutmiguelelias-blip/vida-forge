"""Adaptación de la última proyección de Klein Base. El tronco nunca recibe gradientes."""
import hashlib
import math
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file, save_file

from .learn import _save_json
from .lora import PROMPT
from .patterns import make_chart

TIMES = (.25, .55, .85)
TRAIN_SCENES = 16
TEST_SCENES = 12
STEPS = 240
RANK = 4
SIZE = 256
STEP_SEED = 6172048
TRAIN_KEY = hashlib.sha256(b"forge/base/proj_out/training/v1").hexdigest()


def key_seed(key, i, role):
    return int.from_bytes(hashlib.sha256(bytes.fromhex(key)+f"/{role}/{i}".encode()).digest()[:8], "big")


def chart(key, i):
    return make_chart(key_seed(key, i, "chart"), SIZE)[0]


def safe_write(path, tensors):
    tmp = path.with_suffix(".tmp")
    save_file({k:x.detach().contiguous().cpu() for k,x in tensors.items()}, tmp)
    tmp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LastLayerLoRA(nn.Module):
    """Representa el incremento de la matriz congelada como B por A."""
    def __init__(self, dim=3072, output=128, rank=RANK):
        super().__init__()
        self.down = nn.Linear(dim, rank, bias=False)
        self.up = nn.Linear(rank, output, bias=False)
        nn.init.normal_(self.down.weight, std=1/math.sqrt(dim))
        nn.init.zeros_(self.up.weight)

    def forward(self, hidden):
        return self.up(self.down(hidden))


def head_loss(velocity, target, frozen, coefficient):
    """La cuarta parte con menor error del modelo congelado se usa como región fiable."""
    base_mse = (frozen-target).square().mean(-1)
    predicted = (velocity-target).square().mean(-1)
    limit = torch.quantile(base_mse, .25, dim=-1, keepdim=True)
    damaged = torch.relu(predicted-base_mse) * (base_mse <= limit)
    return predicted.mean()+coefficient*damaged.mean(), predicted.mean(), damaged.mean()


def assemble(vae, ref, times, seed):
    from diffusers import Flux2KleinPipeline as P
    pixels = torch.from_numpy(np.array(ref, copy=True)).permute(2,0,1)[None].to(vae.device)
    z = P._patchify_latents(vae.encode(pixels*2-1).latent_dist.mode())
    mean = vae.bn.running_mean[None, :, None, None]
    sd = (vae.bn.running_var[None, :, None, None]+vae.config.batch_norm_eps).sqrt()
    z = (z-mean)/sd
    rng = torch.Generator(device="cpu").manual_seed(seed)
    noise = torch.randn(z.shape, generator=rng).to(z)
    t = torch.tensor(times, device=z.device, dtype=z.dtype)[:,None,None,None]
    # Mismo ruido e imagen a través del tiempo. Se remuestrea por escena al comparar.
    noisy = (1-t)*z + t*noise
    target = P._pack_latents(noise-z).expand(len(times),-1,-1)
    return noisy, target


@torch.inference_mode()
def extract_one(pipe, text, ref, noise_seed, times=TIMES):
    from diffusers import Flux2KleinPipeline as P
    noisy, target = assemble(pipe.vae, ref, times, noise_seed)
    packed = P._pack_latents(noisy)
    t = torch.tensor(times, device=packed.device, dtype=packed.dtype)
    states = text.to(packed).expand(len(times), -1, -1)
    saved = {}

    def capture(module, inputs):
        saved["hidden"] = inputs[0].detach().cpu()

    hook = pipe.transformer.proj_out.register_forward_pre_hook(capture)
    try:
        velocity = pipe.transformer(
            hidden_states=packed, timestep=t, guidance=None, encoder_hidden_states=states,
            txt_ids=P._prepare_text_ids(states).to(noisy.device),
            img_ids=P._prepare_latent_ids(noisy).to(noisy.device), return_dict=False)[0]
    finally:
        hook.remove()
    saved.update(frozen=velocity.cpu(), target=target.cpu(), noisy=packed.cpu(), time=t.cpu())
    if not all(torch.isfinite(x).all() for x in saved.values()):
        raise FloatingPointError("Valores no finitos en el tronco")
    return saved


def cache_features(pipe, text, key, directory, count, *, answers=None):
    directory = Path(directory)
    directory.mkdir(exist_ok=True, parents=True)
    hashes = []
    if answers is not None:
        answers.mkdir(exist_ok=True, parents=True)
    for i in range(count):
        path = directory/f"scene-{i:03d}.safetensors"
        log = path.with_suffix(".json")
        if not log.exists():
            start = perf_counter()
            torch.cuda.reset_peak_memory_stats()
            item = extract_one(pipe, text, chart(key, i), key_seed(key, i, "noise"))
            if answers is not None:
                # La salida para el modelo no contiene ni el objetivo, ni la carta, ni la semilla.
                safe_write(answers/path.name, dict(target=item.pop("target")))
            safe_write(path, item)
            _save_json(log, dict(scene=i, digest=sha(path), key_hash=hashlib.sha256(key.encode()).hexdigest(),
                                 seconds=perf_counter()-start, peak_cuda_bytes=torch.cuda.max_memory_allocated()))
        import json
        record = json.loads(log.read_text(encoding="utf-8"))
        if record["digest"] != sha(path) or record["key_hash"] != hashlib.sha256(key.encode()).hexdigest():
            raise ValueError("Características incompatibles")
        hashes.append(record["digest"])
        print("Escena", i+1, "/", count, round(record["seconds"], 2), "s", flush=True)
    return hashes


def fit_head(bank, steps=STEPS, coefficient=0., seed=STEP_SEED):
    if not bank:
        raise ValueError("Se necesitan escenas de entrenamiento")
    torch.manual_seed(seed)
    model = LastLayerLoRA(bank[0]["hidden"].shape[-1], bank[0]["frozen"].shape[-1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0005, weight_decay=.0001)
    order = torch.randint(len(bank), (steps,), generator=torch.Generator().manual_seed(seed+1))
    history = []
    for step, j in enumerate(order.tolist(),1):
        item = bank[j]
        optimizer.zero_grad(set_to_none=True)
        v = item["frozen"] + model(item["hidden"])
        loss, mse, damage = head_loss(v, item["target"], item["frozen"], coefficient)
        if not torch.isfinite(loss):
            raise FloatingPointError("Pérdida no finita")
        loss.backward()
        grad = nn.utils.clip_grad_norm_(model.parameters(), 1.)
        optimizer.step()
        if step == 1 or step % 40 == 0 or step == steps:
            history.append(dict(step=step, scene=j, mse=mse.item(), penalty=damage.item(), grad=grad.item()))
    return model.eval(), history


def train_heads(directory):
    folder = Path(directory)
    files = [folder/"train"/f"scene-{i:03d}.safetensors" for i in range(TRAIN_SCENES)]
    bank = [load_file(p) for p in files]
    results = {}
    for tag, penalty in [("plain",0.), ("protected",4.)]:
        start = perf_counter()
        head, history = fit_head(bank, coefficient=penalty)
        dest = folder/f"{tag}.safetensors"
        safe_write(dest, head.state_dict())
        results[tag] = dict(coefficient=penalty, rank=RANK, steps=STEPS, seed=STEP_SEED,
                            parameters=sum(p.numel() for p in head.parameters()),
                            seconds=perf_counter()-start, history=history, sha256=sha(dest))
    _save_json(folder/"fit.json", dict(variants=results, times=TIMES, train_key=TRAIN_KEY,
                                      scenes=TRAIN_SCENES, prompt=PROMPT, feature_hashes=[sha(p) for p in files]))
    return results


def read_heads(root):
    import json
    fit = json.loads((root/"fit.json").read_text(encoding="utf8"))
    heads = {}
    for tag in ("plain", "protected"):
        path = root/(tag+".safetensors")
        if fit["variants"][tag]["sha256"] != sha(path):
            raise ValueError("El adaptador cambió después del ajuste")
        model = LastLayerLoRA()
        model.load_state_dict(load_file(path))
        heads[tag] = model.eval()
    return heads


@torch.inference_mode()
def decode(vae, packed):
    from diffusers import Flux2KleinPipeline as P
    n, length, channels = packed.shape
    side = math.isqrt(length)
    z = packed.transpose(1,2).reshape(n, channels, side, side).to(vae.device)
    mean = vae.bn.running_mean[None, :, None, None]
    sd = (vae.bn.running_var[None, :, None, None]+vae.config.batch_norm_eps).sqrt()
    z = P._unpatchify_latents(z*sd+mean)
    out = (vae.decode(z, return_dict=False)[0]*.5+.5).clamp(0,1).permute(0,2,3,1)
    if not torch.isfinite(out).all():
        raise FloatingPointError("Reconstrucción no finita")
    return out.cpu().numpy()
