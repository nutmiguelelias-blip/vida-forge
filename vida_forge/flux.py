"""Inferencia local opcional. Importar este módulo no descarga ni carga modelos."""

from hashlib import sha256
from math import isfinite
from time import perf_counter

from PIL import Image

MODELS = {
    "fast": ("black-forest-labs/FLUX.2-klein-4B", "e7b7dc27f91deacad38e78976d1f2b499d76a294", 4, 1.0),
    "base": ("black-forest-labs/FLUX.2-klein-base-4B", "a3b4f4849157f664bdbc776fd7453c2783562f4d", 50, 4.0),
}


def _spec(variant):
    if variant not in MODELS:
        raise ValueError("Se admite 'fast' o 'base'.")
    return MODELS[variant]


def load_pipeline(variant="fast", *, allow_download=False, offload=True):
    """Carga desde caché por defecto. Requiere GPU CUDA con bfloat16 nativo."""
    name, revision, _, _ = _spec(variant)
    import torch
    from diffusers import Flux2KleinPipeline

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(including_emulation=False):
        raise RuntimeError("Esta ruta requiere CUDA con bfloat16 nativo.")
    pipe = Flux2KleinPipeline.from_pretrained(
        name, revision=revision, torch_dtype=torch.bfloat16, use_safetensors=True,
        local_files_only=not allow_download, token=False,
    )
    if offload:
        pipe.enable_model_cpu_offload()
    else:
        pipe.to("cuda")
    pipe._vida_variant = variant
    return pipe


def _generator(seed):
    import torch
    return torch.Generator(device="cpu").manual_seed(seed)


def _validate_size(image, mask, width, height):
    if image is not None and (not isinstance(image, Image.Image) or image.mode != "RGB"):
        raise ValueError("La referencia debe ser una imagen PIL RGB.")
    if width is None:
        width = image.width if image is not None else 1024
    if height is None:
        height = image.height if image is not None else 1024
    size = (width, height)
    if any(type(n) is not int or n < 64 or n % 16 for n in size):
        raise ValueError("Usa lados de al menos 64 píxeles y múltiplos de 16.")
    if max(size) > 8 * min(size) or width * height > 1024**2:
        raise ValueError("Límite del ensayo de 8:1 y 1 048 576 píxeles.")
    if image is not None and image.size != size:
        raise ValueError("La referencia y la salida deben medir lo mismo.")
    if mask is not None:
        if image is None or not isinstance(mask, Image.Image) or mask.mode != "L" or mask.size != size:
            raise ValueError("La máscara PIL L necesita una referencia del mismo tamaño.")
        if any(mask.histogram()[1:255]) or mask.getbbox() is None:
            raise ValueError("La máscara solo admite 0 y 255, con alguna región editable.")
    return size


def _digest(image):
    return sha256(image.tobytes()).hexdigest() if image is not None else None


def generate(pipe, prompt, *, seed, variant="fast", count=1, width=None, height=None,
             image=None, mask=None, steps=None, guidance=None):
    """Devuelve imágenes PIL RGB y registros JSON. El blanco permite cambios."""
    name, revision, default_steps, default_guidance = _spec(variant)
    loaded = getattr(pipe, "_vida_variant", None)
    if loaded is not None and loaded != variant:
        raise ValueError("La variante solicitada difiere de la cargada.")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Falta la descripción.")
    if type(count) is not int or not 1 <= count <= 8:
        raise ValueError("Elige entre 1 y 8 propuestas por llamada.")
    if type(seed) is not int or not 0 <= seed <= 2**63 - count:
        raise ValueError("Las semillas deben caber en 63 bits sin signo.")
    width, height = _validate_size(image, mask, width, height)
    steps = default_steps if steps is None else steps
    guidance = default_guidance if guidance is None else guidance
    if type(steps) is not int or not 1 <= steps <= 100:
        raise ValueError("Elige de 1 a 100 pasos.")
    if type(guidance) not in (float, int) or not isfinite(guidance) or guidance < 1:
        raise ValueError("La guía debe ser finita y al menos 1.")
    if variant == "fast" and guidance != 1:
        raise ValueError("La variante rápida solo usa guía 1.")

    params = dict(width=width, height=height, num_inference_steps=steps, guidance_scale=guidance)
    common = dict(**params, model=name, revision=revision, variant=variant,
                  pipeline_source="loader" if loaded else "injected",
                  task="edit" if image is not None else "generate",
                  prompt_sha256=sha256(prompt.encode()).hexdigest(),
                  input_sha256=_digest(image), mask_sha256=_digest(mask))
    images, records = [], []
    # Una propuesta a la vez limita la memoria y permite repetir una semilla aislada.
    for current in range(seed, seed + count):
        generator = _generator(current)
        reference = image.copy() if image is not None else None
        start = perf_counter()
        result = pipe(**params, prompt=prompt, generator=generator, image=reference,
                      num_images_per_prompt=1, output_type="pil")
        elapsed = perf_counter() - start
        if len(result.images) != 1:
            raise ValueError("Se esperaba exactamente una propuesta.")
        candidate = result.images[0]
        if not isinstance(candidate, Image.Image) or candidate.size != (width, height) or candidate.mode != "RGB":
            raise ValueError("El modelo cambió las dimensiones o el modo RGB.")
        # Klein procesa la imagen completa. La garantía se logra al componer después.
        output = Image.composite(candidate, image, mask) if mask is not None else candidate
        images.append(output)
        records.append(dict(**common, seed=current, pipeline_seconds=elapsed,
                            candidate_sha256=_digest(candidate), output_sha256=_digest(output)))
    return images, records
