"""Controles propios para edición condicionada. Las referencias son públicas."""
from pathlib import Path
from hashlib import sha256
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

from .patterns import make_chart

BOOKS = ("K2", "R8", "B4", "L7", "X1", "C9", "P5", "N3", "S6", "A0")
SCENE_SEED = 929714


def book_label(code, width, height):
    tile = Image.new("RGB", (width, height), "#fff9eb")
    draw = ImageDraw.Draw(tile)
    font = ImageFont.load_default(size=max(8, round(.54*height)))
    draw.text((width//2, height//2), code, font=font, fill="#181918", anchor="mm")
    return tile


def bookshelf(side=384):
    canvas = Image.new("RGB", (side, side), "#e7e6de")
    draw = ImageDraw.Draw(canvas)
    stride = (side-16)//10
    start = (side-10*stride)//2
    foot = round(side*.8)
    draw.rectangle((0, foot, side-1, foot+side//14), fill="#634735")
    draw.rectangle((0, foot, side-1, foot+5), fill="#a98158")
    rng = np.random.default_rng(SCENE_SEED)
    boxes = []
    for i, code in enumerate(BOOKS):
        x = start+i*stride
        top = int(rng.uniform(.16, .31)*side)
        color = tuple(rng.integers(36, 162, 3).tolist())
        draw.rounded_rectangle((x, top, x+stride-2, foot-1), radius=3, fill=color)
        draw.line((x+2, top+2, x+2, foot-2), fill=tuple(c+40 for c in color))
        for y in [top+12, top+15, foot-20]:
            draw.line((x+1, y, x+stride-3, y), fill="#cfb379")
        w = stride-6
        box = (x+2, side//2, x+2+w, side//2+w)
        canvas.paste(book_label(code, w, w), box)
        boxes.append(box)
    return canvas, boxes


def poster(side=384):
    width = side//64*32
    arr, _ = make_chart(SCENE_SEED, width)
    chart = Image.fromarray(np.rint(255*arr).astype(np.uint8))
    x = (side-width)//2
    canvas = Image.new("RGB", (side, side), "#d3d5d7")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, side*4//5, side, side), fill="#aa805e")
    draw.rectangle((x-6, x-6, x+width+5, x+width+5), fill="white")
    canvas.paste(chart, (x, x))
    return canvas, [(x, x, x+width, x+width)]


def historical(data, side):
    # La fotografía se identifica por huella. Solo sale la observación degradada.
    path = Path(__file__).resolve().parents[1]/"data/manifest.json"
    item = next(x for x in json.loads(path.read_text(encoding="utf8"))["items"] if x["id"] == "earthrise")
    src = Path(data)/item["path"]
    if sha256(src.read_bytes()).hexdigest() != item["sha256"]:
        raise ValueError("Referencia histórica incorrecta")
    with Image.open(src) as image:
        return ImageOps.fit(image.convert("RGB"), (side, side), Image.Resampling.LANCZOS)


def scene_input(case, side, data=None):
    if side < 256 or side % 16:
        raise ValueError("Usa lados de al menos 256 píxeles y múltiplos de 16")
    if case == "shelf_edit":
        return bookshelf(side)
    if case == "poster":
        return poster(side)
    if case == "history":
        import io
        blurred = historical(data, side).filter(ImageFilter.GaussianBlur(1.2))
        file = io.BytesIO()
        blurred.save(file, "JPEG", quality=35, subsampling=2)
        file.seek(0)
        with Image.open(file) as image:
            return image.convert("RGB"), []
    if case not in ("nature", "water", "books", "clock", "cafe"):
        raise KeyError(case)
    return None, []


def protected_mask(size, boxes):
    mask = Image.new("L", size, color=0)
    for box in boxes:
        mask.paste(255, box)
    return mask
