"""Ruta de inferencia de poca VRAM para Klein 4B rápido, sin fusionar pesos.

La memoria de cada parámetro se materializa solo durante la operación que lo usa.
Requiere exactamente la versión de Diffusers y Transformers del proyecto.
"""
from contextlib import contextmanager
from pathlib import Path
import gc
import json

import torch
from torch import nn
from accelerate import init_empty_weights
from safetensors import safe_open


class TensorStore:
    """Índice local de archivos safetensors. Nunca ejecuta código del repositorio."""
    def __init__(self, directory):
        self.files = {}
        for path in sorted(Path(directory).glob("*.safetensors")):
            with safe_open(path, framework="pt", device="cpu") as f:
                for name in f.keys():
                    if name in self.files:
                        raise ValueError(f"Peso duplicado {name}")
                    self.files[name] = path

    def get(self, name, device, rows=None):
        with safe_open(self.files[name], framework="pt", device="cpu") as f:
            w = f.get_tensor(name)
            if rows is not None:
                # Esta tabla completa podría ocupar más de 1 GiB. Solo necesitamos las palabras del texto.
                w = torch.nn.functional.embedding(rows.cpu(), w)
            return w.to(device=device).float()


class RowEmbedding(nn.Module):
    def __init__(self, store, name, device):
        super().__init__()
        self.store, self.name, self.device = store, name, device

    def forward(self, ids):
        return self.store.get(self.name, self.device, ids)


def _hooks(module, store, keys, device):
    skeleton = dict(module.named_parameters(recurse=False))

    def enter(layer, inputs):
        for name, key in keys.items():
            tensor = store.get(key, device)
            if tensor.shape != skeleton[name].shape:
                raise ValueError(f"Dimensiones incorrectas en {key}")
            setattr(layer, name, nn.Parameter(tensor, requires_grad=False))

    def leave(layer, inputs, result):
        for name, placeholder in skeleton.items():
            setattr(layer, name, placeholder)

    module.register_forward_pre_hook(enter)
    module.register_forward_hook(leave, always_call=True)


def stream_modules(model, store, device, prefix=""):
    """Instala ganchos en una red vacía. Solo se admite inferencia secuencial."""
    model.eval()
    for module_name, module in model.named_modules():
        for name, value in module.named_buffers(recurse=False):
            if value.is_meta:
                raise ValueError(f"No se puede inicializar el búfer {name}")
            setattr(module, name, value.to(device))
        keys = {}
        for name, param in module.named_parameters(recurse=False):
            if not param.is_meta or param.dtype != torch.float32:
                raise ValueError("Se requiere una estructura vacía en float32.")
            key = prefix + (module_name+"." if module_name else "") + name
            if key not in store.files:
                raise KeyError(key)
            keys[name] = key
        if keys:
            _hooks(module, store, keys, device)
    return model


@torch.inference_mode()
def embed_prompts(folder, prompts, device="cuda", max_length=512):
    """Usa las capas 9, 18 y 27 de Qwen3 según Diffusers. Devuelve tensores en CPU."""
    from diffusers import Flux2KleinPipeline
    from transformers import Qwen3Config, Qwen3Model, Qwen2TokenizerFast

    root = Path(folder)
    if not isinstance(prompts, list) or not prompts or not all(isinstance(s, str) and s for s in prompts):
        raise ValueError("Se requiere una lista de descripciones no vacías")
    tok = Qwen2TokenizerFast.from_pretrained(root/"tokenizer", local_files_only=True)
    config = Qwen3Config.from_pretrained(root/"text_encoder", local_files_only=True)
    if config.num_hidden_layers < 28:
        raise ValueError("Este codificador no es el esperado")
    # La última salida se normaliza. Conservamos una capa extra para que 27 quede intacta.
    config.num_hidden_layers = 28
    config.layer_types = config.layer_types[:28]
    config._attn_implementation = "sdpa"
    with init_empty_weights(include_buffers=False):
        model = Qwen3Model(config)
    store = TensorStore(root/"text_encoder")
    model.embed_tokens = RowEmbedding(store, "model.embed_tokens.weight", device)
    stream_modules(model, store, device, "model.")
    tensor = Flux2KleinPipeline._get_qwen3_prompt_embeds(
        model, tok, prompts, dtype=torch.float32,
        device=torch.device(device), max_sequence_length=max_length)
    if not torch.isfinite(tensor).all() or tensor.shape != (len(prompts), max_length, 7680):
        raise ArithmeticError("Codificación de texto inválida")
    return tensor.cpu()


@contextmanager
def low_memory_pipeline(folder, device="cuda"):
    """Crea el pipeline oficial. Los textos ya codificados se pasan como prompt_embeds."""
    from diffusers import (AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler,
                           Flux2KleinPipeline, Flux2Transformer2DModel)
    root = Path(folder)
    if json.loads((root/"model_index.json").read_text(encoding="utf-8")).get("is_distilled") is not True:
        raise ValueError("Esta ruta está limitada al modelo rápido")

    class StreamPipeline(Flux2KleinPipeline):
        @property
        def _execution_device(self):
            return torch.device(device)

    config = Flux2Transformer2DModel.load_config(root/"transformer", local_files_only=True)
    with init_empty_weights(include_buffers=False):
        transformer = Flux2Transformer2DModel.from_config(config)
    stream_modules(transformer, TensorStore(root/"transformer"), device)
    vae = AutoencoderKLFlux2.from_pretrained(root/"vae", torch_dtype=torch.float32,
                                            use_safetensors=True, local_files_only=True)
    vae.eval().to(device)
    vae.enable_slicing()
    scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(root/"scheduler", local_files_only=True)
    pipe = StreamPipeline(scheduler, vae, None, None, transformer, is_distilled=True)
    pipe.set_progress_bar_config(disable=True)
    try:
        yield pipe
    finally:
        del pipe, transformer, vae
        gc.collect()
        if torch.device(device).type == "cuda":
            torch.cuda.empty_cache()
