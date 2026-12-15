"""Ruta de inferencia de poca VRAM para Klein 4B, sin fusionar pesos.

La memoria de cada parámetro se materializa solo durante la operación que lo usa.
Requiere exactamente la versión de Diffusers y Transformers del proyecto.
"""
from contextlib import contextmanager
from pathlib import Path
import gc
import json
import math
import struct

import torch
from torch import nn
from accelerate import init_empty_weights
from safetensors import safe_open


class TensorStore:
    """Valida el índice con safetensors y lee cada bloque en memoria propia.

    Esto evita abrir y cerrar cientos de mapeos de más de 4 GiB en Windows.
    El formato de disco se consulta únicamente después de validar la cabecera.
    """
    types = {"BF16": torch.bfloat16, "F16": torch.float16, "F32": torch.float32}

    def __init__(self, directory):
        self.files = {}
        for path in sorted(Path(directory).glob("*.safetensors")):
            with safe_open(path, framework="pt", device="cpu") as f, path.open("rb") as fp:
                length = struct.unpack("<Q", fp.read(8))[0]
                if length > 100_000_000:
                    raise ValueError("Cabecera excesiva")
                metadata = json.loads(fp.read(length))
                for name in f.keys():
                    if name in self.files:
                        raise ValueError(f"Peso duplicado {name}")
                    record = metadata[name]
                    dtype = self.types[record["dtype"]]
                    shape = tuple(record["shape"])
                    first, end = record["data_offsets"]
                    if (tuple(f.get_slice(name).get_shape()) != shape or
                            f.get_slice(name).get_dtype() != record["dtype"] or
                            end-first != math.prod(shape)*dtype.itemsize or
                            not 0 <= first <= end <= path.stat().st_size-8-length):
                        raise ValueError("Índice de tensor incoherente")
                    self.files[name] = (path, 8+length+first, dtype, shape)

    @staticmethod
    def _copy(handle, offset, destination):
        # El búfer pertenece a torch, incluso si el archivo se cierra de inmediato.
        handle.seek(offset)
        view = memoryview(destination.view(torch.uint8).numpy()).cast("B")
        while view:
            size = handle.readinto(view)
            if not size:
                raise EOFError("Faltan datos en el tensor")
            view = view[size:]

    def get(self, name, device, rows=None):
        path, offset, dtype, shape = self.files[name]
        with path.open("rb", buffering=0) as fp:
            if rows is None:
                w = torch.empty(shape, dtype=dtype, device="cpu")
                self._copy(fp, offset, w)
            else:
                # En la tabla de vocabulario solo se leen las palabras que aparecen en el texto.
                index, reverse = torch.unique(rows.cpu(), sorted=True, return_inverse=True)
                if len(shape) != 2 or index.min() < 0 or index.max() >= shape[0]:
                    raise IndexError("Índice fuera del vocabulario")
                size = shape[1]*dtype.itemsize
                table = torch.empty((len(index), shape[1]), dtype=dtype, device="cpu")
                for dest, source in enumerate(index.tolist()):
                    self._copy(fp, offset+size*source, table[dest])
                w = table[reverse]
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
    if not isinstance(prompts, list) or not prompts or not all(isinstance(s, str) for s in prompts):
        raise ValueError("Se requiere una lista de textos")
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
def low_memory_pipeline(folder, device="cuda", *, variant="fast"):
    """Crea el pipeline oficial. Los textos ya codificados se pasan como prompt_embeds."""
    from diffusers import (AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler,
                           Flux2KleinPipeline, Flux2Transformer2DModel)
    root = Path(folder)
    meta = json.loads((root/"model_index.json").read_text(encoding="utf-8"))
    distilled = bool(meta.get("is_distilled", False))
    if variant not in ("fast", "base") or distilled != (variant == "fast"):
        raise ValueError("La variante solicitada no coincide con los archivos")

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
    pipe = StreamPipeline(scheduler, vae, None, None, transformer, is_distilled=distilled)
    pipe.set_progress_bar_config(disable=True)
    try:
        yield pipe
    finally:
        del pipe, transformer, vae
        gc.collect()
        if torch.device(device).type == "cuda":
            torch.cuda.empty_cache()
