"""Aprendizaje con escenas procedurales. El examen y las fotos permanecen fuera."""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import torch
from torch import nn
from torch.nn import functional as F
from safetensors.torch import load_file, save_file

from .patterns import make_chart
from .restore import KINDS, METHODS, baseline, degrade

TRAIN_SEED = 770013
CAL_SEED = 880013
TRAIN_COUNT = 64
CAL_COUNT = 32
WIDTH = 24
PATCH = 40
BATCH = 8
STEPS = 900


def scene(seed, size=128, *, chart=False):
    """Dibuja cartas o escenas de capas, con fondos suaves, grano y oclusiones."""
    if chart:
        return make_chart(seed, size)[0]
    rng = np.random.default_rng(seed)
    gradient = rng.integers(0, 256, (4, 4, 3), dtype=np.uint8)
    canvas = Image.fromarray(gradient).resize((size, size), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(canvas)
    for i in range(100):
        x, y = rng.integers(-size//4, size, 2).tolist()
        w, h = rng.integers(2, size//2, 2).tolist()
        rgb = tuple(rng.integers(0, 256, 3).tolist())
        if i % 3 == 0:
            draw.polygon([(x, y+h), (x+w, y), (x+w, y+h)], fill=rgb)
        elif i % 3 == 1:
            draw.ellipse((x, y, x+w, y+h), fill=rgb)
        else:
            draw.rectangle((x, y, x+w, y+h), fill=rgb)
    x = np.asarray(canvas).astype(np.float32)/255
    blur = rng.choice([0, 0.4, 0.7, 1.1, 1.8])
    x = ndimage.gaussian_filter(x, (blur, blur, 0))
    grain = rng.normal(size=(size, size, 1)) * rng.choice([0., 0.015, 0.04, 0.07])
    return np.clip(x+grain, 0, 1).astype(np.float32)


def synthetic_cases(start, count, size=128):
    """Cada imagen y sus ocho derivados pertenecen a una única partición."""
    for i in range(count):
        seed = start+i
        truth = scene(seed, size, chart=i % 3 == 0)
        for j, kind in enumerate(KINDS):
            observation, params = degrade(truth, kind, seed*16+j)
            yield truth, observation, params


def experts(obs, params):
    return np.stack([baseline(obs, params, m) for m in METHODS])


def editable(xs, params):
    """Limita cambios a lo perdido si existe una inversa exacta en el resto."""
    kind = params["kind"]
    region = np.ones_like(xs[0])
    if kind == "missing":
        y, x, bottom, right = params["rect"]
        region.fill(0)
        region[y:bottom, x:right] = 1
    if kind == "exposure":
        region = (xs[0] >= 1).astype(np.float32)
    return region


def features(xs, params):
    # Los cambios respecto al método clásico son más pequeños que el color absoluto.
    anchor = xs[2]
    channels = [anchor, editable(xs, params)]
    channels += [(xs[j] - anchor)*4 for j in (0, 1, 3)]
    high = anchor - ndimage.uniform_filter(anchor, (3, 3, 1))
    channels.append(high*4)
    onehot = np.eye(len(KINDS), dtype=np.float32)[KINDS.index(params["kind"])]
    channels.append(np.broadcast_to(onehot, (*anchor.shape[:2], len(onehot))))
    return np.concatenate(channels, axis=2).transpose(2, 0, 1).copy()


class ResidualRestore(nn.Module):
    """Red pequeña de cuatro convoluciones. Predice el cambio respecto al clásico."""
    def __init__(self):
        super().__init__()
        def conv(a, b):
            return nn.Conv2d(a, b, 3, padding=1, padding_mode="replicate")
        self.body = nn.Sequential(conv(18+len(KINDS), WIDTH), nn.SiLU(),
                                  conv(WIDTH, WIDTH), nn.SiLU(),
                                  conv(WIDTH, WIDTH), nn.SiLU(), conv(WIDTH, 3))
        nn.init.zeros_(self.body[-1].weight)
        nn.init.zeros_(self.body[-1].bias)

    def forward(self, x):
        base, mask = x[:, :3], x[:, 3:6]
        return (base + mask * self.body(x)*0.1).clamp(0, 1)


def preservation_loss(pred, target, base):
    """Penaliza aumentar el error cuadrático en píxeles inicialmente fiables."""
    old = (base-target).abs().mean(dim=1)
    penalty = ((pred-target).square().mean(1) - (base-target).square().mean(1)).relu()
    return (penalty * (old <= 0.025)).mean()


def _bank():
    # En memoria se guarda solo un recorte por observación, en precisión completa.
    rng = np.random.default_rng(TRAIN_SEED)
    bank = []
    for target, observed, p in synthetic_cases(TRAIN_SEED, TRAIN_COUNT):
        data = features(experts(observed, p), p)
        top, left = rng.integers(0, data.shape[1]-PATCH+1, size=2)
        if p["kind"] == "missing":
            top, left = rng.integers(34, 55, size=2)
        crop = np.s_[:, top:top+PATCH, left:left+PATCH]
        bank.append((data[crop].copy(), target.transpose(2, 0, 1)[crop].copy()))
    return tuple(torch.from_numpy(np.stack(x)) for x in zip(*bank))


def _state_digest(model):
    sha = hashlib.sha256()
    for name, param in sorted(model.state_dict().items()):
        sha.update(name.encode())
        sha.update(param.detach().cpu().contiguous().numpy().tobytes())
    return sha.hexdigest()


def _save_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def _save_training(path, model, opt, step, history, elapsed, penalty):
    # Checkpoint de confianza creado localmente. Nunca se incluye en la publicación.
    tmp = path.with_suffix(".tmp")
    torch.save(dict(model=model.state_dict(), optimizer=opt.state_dict(),
                    step=step, history=history, elapsed=elapsed, penalty=penalty,
                    code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()), tmp)
    tmp.replace(path)


def train(directory, *, steps=STEPS, threads=2, resume=True):
    """Dos corridas emparejadas con lotes idénticos. Puede reanudarse en CPU."""
    if type(steps) is not int or not 1 <= steps <= 20000:
        raise ValueError("steps debe estar entre 1 y 20000")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(threads)
    torch.use_deterministic_algorithms(True)
    begin = time.perf_counter()
    x, y = _bank()
    report = dict(preparation_s=time.perf_counter()-begin, train_seed=TRAIN_SEED,
                  scenes=TRAIN_COUNT, patch=PATCH, batch=BATCH, steps=steps,
                  device="cpu", threads=threads, torch=str(torch.__version__), runs={})
    for label, penalty in [("plain", 0.), ("guard", 4.)]:
        torch.manual_seed(TRAIN_SEED)
        net = ResidualRestore().train()
        opt = torch.optim.AdamW(net.parameters(), lr=0.002, weight_decay=0.0001)
        path = root/(label+".pt")
        n, history, elapsed = 0, [], 0.
        if resume and path.exists():
            state = torch.load(path, map_location="cpu", weights_only=True)
            if (state["penalty"] != penalty or state["step"] > steps
                    or state["code"] != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()):
                raise ValueError("Checkpoint incompatible. Usa un directorio nuevo.")
            net.load_state_dict(state["model"])
            opt.load_state_dict(state["optimizer"])
            n, history, elapsed = state["step"], state["history"], state["elapsed"]
        t0 = time.perf_counter()
        for i in range(n, steps):
            # El índice fija el lote incluso si se reanuda una ejecución.
            ids = np.random.default_rng(TRAIN_SEED+i).integers(0, len(x), BATCH)
            batch, target = x[ids], y[ids]
            opt.zero_grad(set_to_none=True)
            pred = net(batch)
            mse = F.mse_loss(pred, target)
            added = preservation_loss(pred, target, batch[:, :3])
            loss = mse + penalty*added
            if not torch.isfinite(loss):
                raise ArithmeticError("Pérdida no finita")
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.)
            opt.step()
            if (i+1) % 100 == 0 or i+1 == steps:
                history.append(dict(step=i+1, batch_mse=mse.item(), new_damage=added.item()))
                _save_training(path, net, opt, i+1, history,
                               elapsed+time.perf_counter()-t0, penalty)
                print(label, i+1, "mse", round(mse.item(), 6), flush=True)
        save_file(net.state_dict(), root/(label+".safetensors"))
        report["runs"][label] = dict(penalty=penalty, count=sum(t.numel() for t in net.parameters()),
                                      seconds=elapsed+time.perf_counter()-t0, checkpoints=history,
                                      state_sha256=_state_digest(net))
    _save_json(root/"training.json", report)
    return report


def load_pair(directory):
    models = []
    for name in ("plain", "guard"):
        model = ResidualRestore().eval()
        model.load_state_dict(load_file(Path(directory)/(name+".safetensors"), device="cpu"))
        models.append(model)
    return models


@torch.inference_mode()
def proposals(obs, params, models):
    xs = experts(obs, params)
    tensor = torch.from_numpy(features(xs, params))[None]
    outputs = [m(tensor)[0].permute(1, 2, 0).numpy() for m in models]
    return np.concatenate([xs, np.stack(outputs)])
