"""Descarga fotos fuera del repositorio y detecta copias entre particiones."""

import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
import urllib.request

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifest.json"


def read_manifest(path=MANIFEST):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != 1 or not data["items"]:
        raise ValueError("Versión desconocida o catálogo vacío")
    items = data["items"]
    groups = {}
    for item in items:
        split = item["split"]
        if split not in ("dev", "external") or not re.fullmatch("[a-z0-9-]+", item["id"]):
            raise ValueError("Partición o identificador inválido")
        if item["path"] not in (f"{split}/{item['id']}.png", f"{split}/{item['id']}.jpg"):
            raise ValueError("Ruta no admitida")
        for field in ("source", "scene"):
            if groups.setdefault((field, item[field]), split) != split:
                raise ValueError(f"Fuga entre particiones por {field}")
        if not re.fullmatch("[a-f0-9]{64}", item["sha256"]):
            raise ValueError("SHA-256 inválido")
        if not 0 < item["bytes"] <= 3_000_000:
            raise ValueError("Tamaño fuera de límite")
        if not re.fullmatch("[a-f0-9]{40}", item["revision"]) or not re.fullmatch(
            r"https://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/"
            + item["revision"] + r"/[\w./-]+\.(png|jpg)", item["url"]
        ):
            raise ValueError("Se exige una fuente fijada por revisión")
    for field in ("id", "sha256", "scene"):
        if len({x[field] for x in items}) != len(items):
            raise ValueError(f"Duplicado exacto por {field}")
    return items


def fingerprints(image):
    # El coseno de baja frecuencia resume la estructura de una miniatura.
    small = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    pixels = np.asarray(small, dtype=np.float64)
    basis = np.cos(np.outer(np.arange(8), (np.arange(32) + 0.5) * np.pi / 32))
    result = []
    for view in (pixels, pixels[:, ::-1]):
        coeff = (basis @ view @ basis.T).ravel()[1:]  # Omitir brillo medio.
        coeff = np.round(coeff, 6)
        result.append(coeff > np.median(coeff))
    return np.stack(result)


def distance(a, b):
    return int(np.count_nonzero(a[:, None] != b[None, :], axis=-1).min())


def verify(raw, item):
    if len(raw) != item["bytes"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError(f"{item['id']}: contenido inesperado (tamaño o SHA-256)")
    with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG"]) as image:
        if image.size != (item["width"], item["height"]):
            raise ValueError(f"{item['id']}: dimensiones inesperadas")
        return fingerprints(ImageOps.exif_transpose(image))


def fetch(dest, split="dev", offline=False, check_thumbnails=False):
    dest = dest.resolve()
    if dest.is_relative_to(ROOT):
        raise ValueError("Guarda las fotos fuera del repositorio")
    signatures = {}
    thumbnail_distances = []
    pair_distances = []
    total = 0
    for item in read_manifest():
        if split != "all" and item["split"] != split:
            continue
        path = (dest / item["path"]).resolve()
        if not path.is_relative_to(dest) or path.is_relative_to(ROOT):
            raise ValueError("Ruta fuera del destino autorizado")
        cached = path.exists()
        if cached or offline:
            with path.open("rb") as handle:
                raw = handle.read(item["bytes"] + 1)
        else:
            with urllib.request.urlopen(item["url"], timeout=30) as handle:
                raw = handle.read(item["bytes"] + 1)
        signatures[item["id"]] = verify(raw, item)
        if check_thumbnails:
            # Control de procedencia en memoria. No guardar derivados de la reserva.
            with Image.open(io.BytesIO(raw)) as image:
                thumb = ImageOps.mirror(ImageOps.exif_transpose(image).convert("RGB"))
                thumb.thumbnail((96, 96))
                buf = io.BytesIO()
                thumb.save(buf, "JPEG", quality=75)
            with Image.open(buf) as recoded:
                thumbnail_distances.append(distance(signatures[item["id"]], fingerprints(recoded)))
        total += len(raw)
        if not cached:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as handle:
                handle.write(raw)
    for a, b in itertools.combinations(signatures, 2):
        delta = distance(signatures[a], signatures[b])
        pair_distances.append(delta)
        if delta <= 9:
            raise ValueError(f"Revisar posible copia: {a}, {b} ({delta}/63)")
    if check_thumbnails:
        print(f"Máx. copia: {max(thumbnail_distances)}/63; mín. entre archivos: "
              f"{min(pair_distances, default='N/A')}/63")
        if max(thumbnail_distances) > 9:
            raise ValueError("No se reconoció alguna miniatura de control")
    return len(signatures), total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", required=True, type=Path)
    parser.add_argument("--split", choices=["dev", "external", "all"], default="dev")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--check-thumbnails", action="store_true")
    args = parser.parse_args()
    count, size = fetch(args.dest, args.split, args.offline, args.check_thumbnails)
    print(f"OK: {count} archivos, {size} bytes, sin alertas de duplicados ({args.split}).")
