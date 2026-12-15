"""Lectura opcional con Tesseract y corrección de etiquetas blancas frontales."""
import hashlib
from pathlib import Path
import re
import unicodedata
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import label, find_objects

from .scenes import BOOKS, protected_mask

REV = "87416418657359cb625c412a48b6e1d6d41c29bd"
LANGS = {"eng":"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
         "spa":"6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464"}


def check_languages(folder, download=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for lang, digest in LANGS.items():
        path = folder/(lang+".traineddata")
        if download and not path.exists():
            url = f"https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/{REV}/{path.name}"
            with urllib.request.urlopen(url, timeout=60) as r:
                blob = r.read(7_000_000)
            if hashlib.sha256(blob).hexdigest() != digest:
                raise ValueError("Descarga de idioma incorrecta")
            path.write_bytes(blob)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Idioma inesperado")


def _clean(s):
    return " ".join(unicodedata.normalize("NFC",s.upper()).split())


def levenshtein(a, b):
    costs = list(range(len(b)+1))
    for i, c in enumerate(a):
        tmp = [i+1]
        for j, d in enumerate(b):
            tmp.append(min(tmp[-1]+1, costs[j+1]+1, costs[j]+(c != d)))
        costs = tmp
    return costs[-1]


def read_sign(image, languages):
    import tesserocr
    expected = "CAFÉ MIGUEL"
    measurements = {}
    # La ventana fija se definió mirando la primera generación, antes de las réplicas.
    box = tuple(round(k*image.width/384) for k in (47, 42, 330, 210))
    for name, region, mode in [("whole", image, 11), ("fixed", image.crop(box), 6)]:
        with tesserocr.PyTessBaseAPI(path=str(languages), lang="spa+eng", psm=mode) as ocr:
            ocr.SetImage(region.resize((2*region.width, 2*region.height)))
            text = _clean(ocr.GetUTF8Text())
            measurements[name] = dict(text=text, expected=expected,
                                      cer=levenshtein(expected, text)/len(expected),
                                      confidence=ocr.MeanTextConf())
    return measurements


def find_labels(image):
    rgb = np.asarray(image.convert("RGB"))
    height, width = rgb.shape[:2]
    components, _ = label(rgb.min(-1) > 200)
    boxes = []
    for h, w in find_objects(components):
        a, b = (w.stop-w.start)/width, (h.stop-h.start)/height
        if .038 < a < .14 and .18 < b < .65 and b > 2.3*a:
            boxes.append((w.start, h.start, w.stop, h.stop))
    boxes.sort()
    if len(boxes) != len(BOOKS) or any(a[2] > b[0] for a,b in zip(boxes, boxes[1:])):
        return []
    return boxes


def read_codes(image, boxes, languages):
    """Se recorta tinta, se normaliza el brillo y se lee sin conocer la respuesta."""
    import tesserocr
    decoded = []
    confidence = []
    with tesserocr.PyTessBaseAPI(path=str(languages), lang="eng", psm=8) as ocr:
        ocr.SetVariable("tessedit_char_whitelist","ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        for box in boxes:
            tile = image.crop(box).convert("L")
            if tile.width >= 14 and tile.height >= 14:
                tile = tile.crop((2,2,tile.width-2,tile.height-2))
            tile = ImageOps.autocontrast(tile, cutoff=2)
            bounds = tile.point(lambda x: 255 if x < 112 else 0).getbbox()
            if not bounds:
                decoded.append("")
                confidence.append(0)
                continue
            tile = tile.crop(bounds)
            if tile.height > 1.45*tile.width:
                tile = tile.transpose(Image.Transpose.ROTATE_270)
            scale = min(96/max(1, tile.height), 200/max(1, tile.width))
            tile = tile.resize((max(1,round(tile.width*scale)), max(1,round(tile.height*scale))),
                               Image.Resampling.LANCZOS)
            tile = ImageOps.expand(tile, border=22, fill=255)
            ocr.SetImage(tile)
            decoded.append(re.sub("[^A-Z0-9]","",_clean(ocr.GetUTF8Text())))
            confidence.append(ocr.MeanTextConf())
    if len(decoded) != len(BOOKS):
        return dict(readable=False, exact_codes=0, cer=None)
    return dict(readable=True, decoded=decoded, confidence=confidence,
                exact_codes=sum(a == b for a,b in zip(BOOKS, decoded)),
                cer=sum(levenshtein(a,b) for a,b in zip(BOOKS, decoded))/sum(map(len,BOOKS)))


def _label_proposal(image, boxes, scale=1.0):
    result = image.copy()
    for box, code in zip(boxes, BOOKS):
        tile = image.crop(box)
        w, h = tile.size
        rgb = np.asarray(tile)
        # Estimamos el papel por columna a partir de la mayor parte de la etiqueta.
        paper = np.percentile(rgb, 70, axis=0).astype(np.uint8)
        background = np.broadcast_to(paper[None], rgb.shape).copy()
        patch = Image.fromarray(background).resize((3*w, 3*h), Image.Resampling.BICUBIC)
        writer = ImageDraw.Draw(patch)
        font = ImageFont.load_default(size=max(24,round(3*(w-4)*.67*scale)))
        writer.text((3*w//2, 3*h//2), code, font=font, fill=(12, 17, 27), anchor="mm")
        result.paste(patch.resize((w,h), Image.Resampling.LANCZOS), box)
    return result


def correct_labels(image, languages):
    """Propone dos tamaños. Conserva solo si baja el CER y no pierde códigos exactos."""
    boxes = find_labels(image)
    if not boxes:
        return image.copy(), dict(reason="no_ten_labels", accepted=False)
    before = read_codes(image, boxes, languages)
    best, best_score = image.copy(), before
    mask = np.asarray(protected_mask(image.size, boxes)) > 0
    outside = np.asarray(image)[~mask]
    history = []
    for k in (1., .87):
        trial = _label_proposal(image, boxes, k)
        if not np.array_equal(np.asarray(trial)[~mask], outside):
            raise ValueError("La edición excedió la máscara permitida")
        read = read_codes(trial, boxes, languages)
        better = read["cer"] < best_score["cer"] and read["exact_codes"] >= best_score["exact_codes"]
        history.append(dict(font_scale=k, score=read, accepted=better))
        if better:
            best, best_score = trial, read
        if best_score["cer"] == 0:
            break
    return best, dict(reason="evaluated", boxes=boxes, accepted=best_score != before,
                      before=before, after=best_score, history=history, outside_unchanged=True)
