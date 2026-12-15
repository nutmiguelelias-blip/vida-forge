"""Calibración sin acceso al examen. Incluye la enumeración separada de las máscaras."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from scripts.window_input import ROOT, read, save, sha
from vida_forge import rate16, rates
from vida_forge.windows import blocks


def controls():
    masks, _ = rate16.catalog()
    possible = np.arange(65_536)
    # Comprobación numérica adicional. Costes repetidos obligan a resolver empates.
    scores = ((possible[:, None] * 7 + np.arange(16)*47) % 37).astype(np.int64)
    chosen = rate16.choose_mask(possible, scores)
    obtained = masks[chosen]
    mismatch = possible ^ obtained
    if (np.any(mismatch & (mismatch - 1)) or np.any(obtained & ~possible)):
        raise ArithmeticError("Cambio no permitido")
    words = set(map(int, masks))
    for n, code in enumerate(obtained):
        if n in words:
            expected = n
        else:
            candidates = [(int(scores[n, j]), j, n-(1 << j)) for j in range(16)
                          if (n >> j) & 1 and n-(1 << j) in words]
            if not candidates:
                raise ArithmeticError("Máscara sin vecino")
            expected = min(candidates)[-1]
        if code != expected:
            raise ArithmeticError("Se perdió una decisión de mayor valor")
    for noise in (-1, 0, 1):
        transmitted = 3*chosen + 1 + noise
        if (transmitted.min() < 0 or transmitted.max() > 65535
                or not np.array_equal(masks[transmitted//3], obtained)):
            raise ArithmeticError("Decodificación incorrecta")
    return dict(table=sha256(masks.astype("<u2").tobytes()).hexdigest(),
                masks=len(possible), exact=int((mismatch == 0).sum()),
                dropped=int((mismatch != 0).sum()), false_activations=0,
                errors_checked=3*len(possible), largest_index=int(chosen.max()),
                largest_reading=int(3*chosen.max()+2))


def verify_greedy(images, order, marginal):
    """Recalcular cada paso directamente desde una tabla de ganancias agregada."""
    from vida_forge.small_channel import words
    # Combina vectores de igual contraste para limitar la memoria del verificador.
    x = np.vstack([blocks(v).reshape(-1, 3, 4) for v in images]).sum(1).astype(np.int64)
    u, count = np.unique(x-x[:, :1], axis=0, return_counts=True)
    w = words()
    gain = (2 * u @ w.T - 3*(w*w).sum(axis=1)).astype(np.int32)
    best = np.zeros(len(u), np.int32)
    used = [0]
    for j, idx in enumerate(order[1:], 1):
        means = count @ np.maximum(0, gain-best[:, None])
        means[used] = -1
        if int(np.argmax(means)) != idx or int(means[idx]) != marginal[j]:
            raise ArithmeticError("El orden voraz difiere del cálculo exhaustivo")
        used.append(idx)
        best = np.maximum(best, gain[:, idx])


def run(source, dest):
    manifest = ROOT / "data/manifest.json"
    dev = [r for r in read(manifest)["items"] if r["split"] == "dev"]
    if len(dev) != 7 or any(v["source"] != "scikit-image" for v in dev):
        raise ValueError("Calibración predefinida ausente")
    images = []
    for v in dev:
        p = source / v["path"]
        if sha(p) != v["sha256"]:
            raise ValueError("Cambió la imagen de calibración")
        with Image.open(p) as f:
            img = ImageOps.fit(ImageOps.exif_transpose(f).convert("RGB"), (256, 256),
                               Image.Resampling.LANCZOS)
            images.append(np.asarray(img).copy())
    order, gain = rates.calibrate(images)
    verify_greedy(images, order, gain)
    checks = controls()
    record = dict(version="G32", manifest=sha(manifest),
                  input_ids=[r["id"] for r in dev], blocks=len(images)*rates.N,
                  order=order, marginal=gain, enumeration=checks,
                  capacity={str(b): rates.capacity(b) for b in range(9, 0, -1)},
                  costs=[dict(family=f, b=b, **rates.budget(f, b)) for f, b in rates.ALL])
    if dest.exists():
        if read(dest) != record:
            raise ValueError("El registro ya existe con un resultado diferente")
    else:
        save(dest, record)
    print("G32", sha(dest), checks, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.out)
