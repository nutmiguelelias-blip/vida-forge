"""Adaptadores de FLUX.2 klein Base. Sin red por defecto y sin datos de examen."""

from hashlib import sha256
from importlib.metadata import version
from math import isfinite
from pathlib import Path
from time import perf_counter

from .flux import MODELS
from .patterns import make_chart

PROMPT = ("A square optical test chart, random black and white cells at upper left, "
          "radial star at upper right, spiral, diagonal edge, grain, colored shapes, "
          "six printed characters and two striped targets below.")
TRAIN = tuple(int.from_bytes(sha256(f"forge/lora/train/v1/{i}".encode()).digest()[:8], "big")
              for i in range(8))
TARGETS = ["to_k", "to_q", "to_v", "to_out.0"]


def _chart(i, size):
    import torch

    rgb, _ = make_chart(TRAIN[i], size)
    return torch.from_numpy(rgb).permute(2, 0, 1)[None] * 2 - 1


def _tiny():
    """Solo prueba el cableado. Sustituye el VAE y el texto por datos reducidos."""
    import torch
    from diffusers import Flux2Transformer2DModel

    model = Flux2Transformer2DModel(
        in_channels=12, num_layers=1, num_single_layers=1,
        attention_head_dim=16, num_attention_heads=2, joint_attention_dim=24,
        axes_dims_rope=(4, 4, 4, 4), guidance_embeds=False,
    )
    text = torch.randn(1, 4, 24)
    charts = [torch.nn.functional.pixel_unshuffle(
        torch.nn.functional.avg_pool2d(_chart(i, 128), 16), 2) for i in range(len(TRAIN))]
    return model, text, charts


def _base(download):
    """Carga cada módulo por separado para evitar tener dos redes grandes en GPU."""
    import torch
    from diffusers import AutoencoderKLFlux2, Flux2KleinPipeline, Flux2Transformer2DModel
    from transformers import Qwen2TokenizerFast, Qwen3ForCausalLM

    name, revision, _, _ = MODELS["base"]
    source = dict(revision=revision, token=False, local_files_only=not download)
    weights = dict(**source, use_safetensors=True)
    dtype = torch.bfloat16
    tokenizer = Qwen2TokenizerFast.from_pretrained(name, subfolder="tokenizer", **source)
    encoder = Qwen3ForCausalLM.from_pretrained(
        name, subfolder="text_encoder", dtype=dtype, **weights).eval().to("cuda")
    pipe = Flux2KleinPipeline(scheduler=None, vae=None, text_encoder=encoder,
                              tokenizer=tokenizer, transformer=None)
    with torch.no_grad():
        text, _ = pipe.encode_prompt(PROMPT, device=torch.device("cuda"), max_sequence_length=128)
    del encoder, tokenizer, pipe
    torch.cuda.empty_cache()

    vae = AutoencoderKLFlux2.from_pretrained(
        name, subfolder="vae", torch_dtype=dtype, **weights).eval().to("cuda")
    charts = []
    with torch.no_grad():
        mean = vae.bn.running_mean.float()[None, :, None, None]
        std = (vae.bn.running_var.float() + vae.config.batch_norm_eps).sqrt()[None, :, None, None]
        for i in range(len(TRAIN)):
            latent = vae.encode(_chart(i, 256).to("cuda", dtype)).latent_dist.mode()
            patches = Flux2KleinPipeline._patchify_latents(latent)
            charts.append((patches.float() - mean) / std)
    del vae
    torch.cuda.empty_cache()
    model = Flux2Transformer2DModel.from_pretrained(
        name, subfolder="transformer", torch_dtype=dtype, **weights).to("cuda")
    return model, text, charts


def _attach(model):
    from peft import LoraConfig

    model.requires_grad_(False)
    model.add_adapter(LoraConfig(r=4, lora_alpha=4, target_modules=TARGETS,
                                 init_lora_weights="gaussian", lora_dropout=0.0))
    trainable = {}
    for name, param in model.named_parameters():
        if param.requires_grad:
            if ".lora_" not in name:
                raise RuntimeError(f"Peso base desbloqueado: {name}")
            param.data = param.data.float()
            trainable[name] = param
    if not trainable:
        raise RuntimeError("No se encontró ningún adaptador entrenable")
    model.enable_gradient_checkpointing()
    model.train()
    return trainable


def _restore(params, state):
    import torch

    if state.keys() != params.keys() or any(state[k].shape != v.shape for k, v in params.items()):
        raise ValueError("Adaptador incompatible")
    with torch.no_grad():
        for key, param in params.items():
            param.copy_(state[key])


def apply_adapter(pipe, checkpoint):
    """Añade a una copia recién cargada de Base. No fusiona ni escribe los pesos."""
    import torch

    state = torch.load(checkpoint, weights_only=True, map_location="cpu")
    if (getattr(pipe, "_vida_variant", None) != "base"
            or state["config"]["base"] != MODELS["base"][:2]
            or state["config"]["recipe"] != 1):
        raise ValueError("Solo se admite el adaptador de la misma revisión Base")
    model = pipe.transformer
    _restore(_attach(model), state["adapter"])
    model.disable_gradient_checkpointing()
    model.requires_grad_(False).eval()


def _loss(model, text, clean, step):
    import torch
    from diffusers import Flux2KleinPipeline as Pipeline

    # El índice de paso fija tanto el ruido como el instante al reanudar.
    rng = torch.Generator(device="cpu").manual_seed(81729 + step)
    t = torch.randint(1, 1001, (1,), generator=rng).to(clean.device) / 1000
    noise = torch.randn(clean.shape, generator=rng).to(clean.device)
    noisy = (1 - t) * clean + t * noise
    packed = Pipeline._pack_latents(noisy).to(text.dtype)
    velocity = model(
        hidden_states=packed, timestep=t.to(text.dtype), guidance=None,
        encoder_hidden_states=text,
        txt_ids=Pipeline._prepare_text_ids(text).to(clean.device),
        img_ids=Pipeline._prepare_latent_ids(clean).to(clean.device),
        return_dict=False,
    )[0].float().transpose(1, 2).reshape_as(clean)
    residual = velocity - (noise - clean)
    # Diferencias entre vecinos de la estimación limpia, en espacio latente.
    error = -t * residual
    edges = sum(error.diff(dim=d).square().mean() for d in (-1, -2)) / 2
    return residual.square().mean(), edges


def train(checkpoint, *, steps=2, edge_weight=0.0, base=False, allow_download=False):
    """steps indica el total deseado. Solo reanudar archivos propios de confianza."""
    import torch

    if type(steps) is not int or not 1 <= steps <= 1000:
        raise ValueError("Se permiten de 1 a 1000 pasos")
    if not isfinite(edge_weight) or edge_weight < 0:
        raise ValueError("Peso de fidelidad inválido")
    if type(base) is not bool or type(allow_download) is not bool or (allow_download and not base):
        raise ValueError("Descarga opcional solo para Base")
    if base:
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(including_emulation=False):
            raise RuntimeError("Se requiere CUDA con BF16 nativo")
        torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    path = Path(checkpoint)
    versions = {p: version(p) for p in ("torch", "diffusers", "peft", "transformers",
                                         "accelerate", "numpy", "pillow")}
    config = dict(recipe=1, base=MODELS["base"][:2] if base else "tiny", weight=edge_weight,
                  charts=TRAIN, prompt=PROMPT, versions=versions, rank=4, seed=7261, lr=0.0001)
    saved = torch.load(path, weights_only=True, map_location="cpu") if path.exists() else None
    if saved is not None and (saved["config"] != config or len(saved["history"]) > steps):
        raise ValueError("La configuración o el paso no coinciden con el checkpoint")
    torch.manual_seed(config["seed"])
    model, text, charts = _base(allow_download) if base else _tiny()
    params = _attach(model)
    opt = torch.optim.AdamW(params.values(), lr=config["lr"])
    history = []
    if saved is not None:
        _restore(params, saved["adapter"])
        opt.load_state_dict(saved["optimizer"])
        history = saved["history"]

    path.parent.mkdir(parents=True, exist_ok=True)
    for step in range(len(history), steps):
        opt.zero_grad(set_to_none=True)
        flow, edges = _loss(model, text, charts[step % len(charts)], step)
        loss = flow + edge_weight * edges
        if not torch.isfinite(loss):
            raise FloatingPointError("Pérdida no finita")
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(params.values(), 1.0, error_if_nonfinite=True)
        opt.step()
        history.append(dict(step=step + 1, flow=flow.item(), edges=edges.item(), grad=norm.item()))
        state = dict(config=config, history=history, optimizer=opt.state_dict(),
                     adapter={k: v.detach().cpu() for k, v in params.items()})
        tmp = path.with_name(path.name + ".tmp")
        torch.save(state, tmp)
        tmp.replace(path)
    return dict(history=history, trainable=sum(p.numel() for p in params.values()),
                elapsed_s=perf_counter() - start,
                peak_cuda_bytes=torch.cuda.max_memory_allocated() if base else None)
