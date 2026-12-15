"""Operadores de medición y restauradores clásicos sin acceso a la referencia."""

from io import BytesIO

import numpy as np
from PIL import Image
from scipy import fft, ndimage

KINDS = ("blur", "jpeg", "down2", "noise", "motion", "exposure", "missing", "distort")
METHODS = ("simple", "weak", "classic", "strong")


def _rgb(x, height=None, width=None):
    if (x.ndim != 3 or x.shape[-1] != 3 or min(x.shape[:2]) < 1
            or x.dtype != np.float32):
        raise ValueError("Expected nonempty RGB HWC float32")
    if height is not None and x.shape[:2] != (height, width):
        raise ValueError("Unexpected spatial dimensions")
    if not (x.min() >= 0 and x.max() <= 1):
        raise ValueError("Pixels must be finite and in [0,1]")


def _output(x):
    return np.ascontiguousarray(np.clip(x, 0, 1), dtype=np.float32)


def _transfer(params):
    # Con bordes reflejados, estos filtros son diagonales en la base de cosenos.
    h, w = params["height"], params["width"]
    u = np.arange(w) * np.pi / w
    if params["kind"] == "motion":
        t = u / (2 * np.pi)
        f = np.sinc(params["length"] * t) / np.sinc(t)
    else:
        v = np.arange(h)[:, None] * np.pi / h
        f = np.exp(params["sigma"] ** 2 * (np.cos(u) + np.cos(v) - 2))
    return f.astype(np.float32)[..., None]


def _filter(x, params, penalty=None):
    f = _transfer(params)
    if penalty is not None:
        # Inversa regularizada con ganancia unitaria para el color constante.
        f = (1 + penalty) * f / (f * f + penalty)
    axes = (1,) if params["kind"] == "motion" else (0, 1)
    coeff = fft.dctn(x, axes=axes, norm="ortho")
    return fft.idctn(coeff * f, axes=axes, norm="ortho")


def _sample(x, y, z, order):
    return np.stack([
        ndimage.map_coordinates(channel, (y, z), order=order, mode="reflect")
        for channel in x.transpose(2, 0, 1)
    ], axis=-1)


def _warp(x, k, inverse=False, order=1):
    h, w = x.shape[:2]
    cy, cx = (h - 1) / 2, (w - 1) / 2
    y, z = np.ogrid[:h, :w]
    a = k * ((y - cy) ** 2 + (z - cx) ** 2) / max(cy**2 + cx**2, 1)
    scale = 1 + a
    if inverse:
        # Newton resuelve s + a*s³ = 1 para cada radio.
        for _ in range(4):
            scale -= (scale + a * scale**3 - 1) / (1 + 3 * a * scale**2)
    return _sample(x, cy + (y - cy) * scale, cx + (z - cx) * scale, order)


def forward(image, params):
    """Predicción determinista sin añadir ruido a la medición."""
    _rgb(image, params["height"], params["width"])
    kind = params["kind"]
    if kind in ("blur", "motion"):
        return _output(_filter(image, params))
    if kind == "jpeg":
        buf = BytesIO()
        pixels = np.rint(image * 255).astype(np.uint8)
        Image.fromarray(pixels).save(buf, "JPEG", quality=params["quality"], subsampling=2)
        buf.seek(0)
        with Image.open(buf) as decoded:
            return np.array(decoded, dtype=np.float32) / 255
    if kind == "down2":
        h, w = image.shape[:2]
        if h % 2 or w % 2:
            raise ValueError("down2 requires even dimensions")
        blocks = image.reshape(h // 2, 2, w // 2, 2, 3)
        return blocks.mean(axis=(1, 3), dtype=np.float64).astype(np.float32)
    if kind == "noise":
        return image.copy()
    if kind == "exposure":
        return _output(image * params["gain"])
    if kind == "missing":
        y0, x0, y1, x1 = params["rect"]
        result = image.copy()
        result[y0:y1, x0:x1] = 0
        return result
    if kind == "distort":
        return _output(_warp(image, params["k"]))
    raise ValueError(f"Unknown operator: {kind}")


def degrade(reference, kind, seed):
    """Entrega únicamente observación y metadatos públicos del operador."""
    _rgb(reference)
    h, w = reference.shape[:2]
    params = dict(height=h, width=w, kind=kind)
    if kind == "missing":
        if min(h, w) < 3:
            raise ValueError("missing requires at least 3x3")
        dy, dx = max(1, 3 * h // 8), max(1, 3 * w // 8)
        params["rect"] = [dy, dx, h - dy, w - dx]
    elif kind == "blur":
        params["sigma"] = 1.2
    elif kind == "motion":
        params["length"] = 7
    elif kind == "noise":
        params["sigma"] = 0.05
    elif kind == "exposure":
        params["gain"] = 1.6
    elif kind == "jpeg":
        params["quality"] = 35
    elif kind == "distort":
        params["k"] = 0.15
    obs = forward(reference, params)
    if kind == "noise":
        rng = np.random.default_rng(seed)
        obs = _output(obs + rng.standard_normal(obs.shape, dtype=np.float32) * params["sigma"])
    return obs, params


def _fill(x, rect, level):
    y0, x0, y1, x1 = rect
    # Interpolación lineal desde el contorno visible en cada dirección.
    u = np.arange(1, x1 - x0 + 1)[None, :, None] / (x1 - x0 + 1)
    v = np.arange(1, y1 - y0 + 1)[:, None, None] / (y1 - y0 + 1)
    horizontal = (1 - u) * x[y0:y1, x0-1:x0] + u * x[y0:y1, x1:x1+1]
    vertical = (1 - v) * x[y0-1:y0, x0:x1] + v * x[y1:y1+1, x0:x1]
    result = x.copy()
    result[y0:y1, x0:x1] = (horizontal, (horizontal + vertical) / 2, vertical)[level]
    return result


def baseline(observed, params, method="simple"):
    """Reconstruye en la malla original. Ningún método recibe la respuesta."""
    kind = params["kind"]
    h, w = params["height"], params["width"]
    if method not in METHODS or kind not in KINDS:
        raise ValueError("Unknown method or operator")
    small = kind == "down2"
    _rgb(observed, h // 2 if small else h, w // 2 if small else w)
    x = observed
    if method == "simple":
        return x.repeat(2, 0).repeat(2, 1) if small else x.copy()
    level = ("weak", "classic", "strong").index(method)
    if kind in ("blur", "motion"):
        penalty = (0.03, 0.003, 0.0003)[level]
        return _output(_filter(x, params, penalty))
    if small:
        y, z = np.indices((h, w), dtype=np.float32) / 2 - 0.25
        return _output(_sample(x, y, z, (1, 3, 5)[level]))
    if kind in ("noise", "jpeg"):
        # Wiener local. Para JPEG la escala es heurística.
        sigma = params["sigma"] if kind == "noise" else 0.025
        variance = sigma**2 * (0.5, 1.0, 2.0)[level]
        mean = ndimage.uniform_filter(x, size=(5, 5, 1))
        local = ndimage.uniform_filter(x * x, size=(5, 5, 1)) - mean * mean
        return _output(x + (mean - x) * (variance / np.maximum(local, variance)))
    if kind == "exposure":
        low = x / params["gain"]
        return _output(np.where(x >= 1, low + (1 - low) * (level / 2), low))
    if kind == "missing":
        return _fill(x, params["rect"], level)
    return _output(_warp(x, params["k"], inverse=True, order=(0, 1, 3)[level]))
