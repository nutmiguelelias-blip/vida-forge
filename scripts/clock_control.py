"""Ensayo de transferencia y segundo lector de agujas, separado del corrector."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label

from vida_forge.clockface import angles, correct_time, distance, read_clock


def independent_read(image, geometry):
    """Componentes conexas y eje principal en una corona. No usa el buscador angular."""
    cx, cy, radius = geometry
    pixels = np.asarray(image.convert("L"))
    y, x = np.indices(pixels.shape)
    scaled = np.hypot(x-cx, y-cy)/radius
    binary = (pixels < 110) & (scaled >= .16) & (scaled <= .614)
    regions, count = label(binary, structure=np.ones((3, 3)))
    hands = []
    for j in range(1, count+1):
        mask = regions == j
        if mask.sum() < .003*radius**2 or scaled[mask].min() > .21 or scaled[mask].max() < .32:
            continue
        coords = np.stack([x[mask]-cx, y[mask]-cy], axis=1)
        values, vectors = np.linalg.eigh(coords.T@coords)
        if values[1] < 15*values[0]:
            continue
        direction = vectors[:, 1]
        if np.dot(direction, coords.mean(0)) < 0:
            direction = -direction
        theta = math.degrees(math.atan2(direction[0], -direction[1])) % 360
        hands.append((float(scaled[mask].max()), theta))
    if len(hands) != 2:
        return None
    a, b = sorted(hands)
    return (a[1], b[1]) if b[0]-a[0] > .04 else None


def render(seed, hour, minute, count=2):
    """Esfera construida por separado con segmentos y tipografía de Pillow."""
    rng = np.random.default_rng(seed)
    size = int(rng.choice([256, 320, 384, 448]))
    x, y = (size//2+rng.integers(-size//36, size//36+1, 2)).tolist()
    radius = int(rng.uniform(.36, .44)*size)
    paper = int(rng.integers(225, 255))
    background = int(rng.integers(90, 168))
    image = Image.new("RGB", (size, size), (background,)*3)
    ink = (23, 25, 33)
    draw = ImageDraw.Draw(image)
    draw.ellipse((x-radius, y-radius, x+radius, y+radius), (paper,)*3, outline=ink, width=4)
    font = ImageFont.load_default(size=int(radius*.17))

    def point(deg, ratio):
        return (round(x+math.sin(math.radians(deg))*ratio*radius),
                round(y-math.cos(math.radians(deg))*ratio*radius))

    for i in range(1, 61):
        draw.line((point(i*6, .88 if i%5 == 0 else .92), point(i*6, .94)), fill=ink, width=2)
        if i%5 == 0:
            draw.text(point(i*6, .758), str(i//5), fill=ink, font=font, anchor="mm")
    for i, (deg, ratio, width) in enumerate([(hour*30+minute/2, .45, .046),
                                            (minute*6, .595, .032), (177, .56, .032)]):
        if i < count:
            draw.line(((x,y), point(deg, ratio)), fill=ink, width=max(3, int(radius*width)))
    draw.ellipse((x-4, y-4, x+4, y+4), fill=ink)
    return image, (x, y, radius)


def check_transfer(n=48, seed=198273):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        while True:
            h, m = int(rng.integers(0, 12)), int(rng.integers(0, 60))
            if distance(*angles(h, m)) >= 35:
                break
        image, geometry = render(seed+i, h, m)
        before = read_clock(image)
        after, proof = correct_time(image)
        check = independent_read(after, geometry)
        deviation = max(distance(a,b) for a,b in zip(angles(10,37), check)) if check else None
        rows.append(dict(id=i, hour=h, minute=m, read=before is not None,
                         max_before_error=max(before.errors(h,m).values()) if before else None,
                         accepted=proof["accepted"], reason=proof["reason"],
                         independent_error=deviation,
                         confirmed=bool(proof["accepted"] and deviation is not None and deviation <= 3)))
    negatives = []
    for i in range(6):
        for count in (0, 1, 3):
            image, _ = render(seed+100+i, 10, 10, count=count)
            _, proof = correct_time(image)
            negatives.append(dict(count=count, accepted=proof["accepted"]))
    return dict(seed=seed, total=n, read=sum(r["read"] for r in rows),
                accepted=sum(r["accepted"] for r in rows),
                confirmed=sum(r["confirmed"] for r in rows),
                negatives=len(negatives), false_edits=sum(r["accepted"] for r in negatives),
                rows=rows, controls=negatives)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = check_transfer()
    args.out.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8", newline="\n")
    print({k:v for k,v in result.items() if k not in ("rows","controls")})
