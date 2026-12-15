"""Control post hoc con alineación solo por perímetro y puntuación del interior."""
import argparse
from hashlib import sha256
from pathlib import Path
import json

from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter

from vida_forge.scenes import SCENE_SEED
from vida_forge.patterns import make_chart
from vida_forge.registration import assess_lattice, register_pilots


def bits(seed):
    _, key = make_chart(int(seed), 192)
    return np.array([list(map(int,row)) for row in key["binary"]["bits"]])


def controls(n=32, seed=712603):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        gold = bits(seed+i)
        # Estiramiento anisótropo, pequeña desalineación y fotometría variables.
        width,height = rng.integers(78, 117, 2).tolist()
        x,y = rng.integers(76, 117, 2).tolist()
        patch = Image.fromarray(((1-gold)*255).astype(np.uint8))
        scene = Image.new("L",(240,240),180)
        scene.paste(patch.resize((width,height),Image.Resampling.NEAREST), (x,y))
        z = np.asarray(scene,np.float32)/255
        z = gaussian_filter(z, rng.uniform(.2,.85))
        z = np.clip(.06+.84*z+rng.normal(0,.035,z.shape),0,1)
        photo = np.repeat(z[...,None],3,-1).astype(np.float32)
        result = assess_lattice(photo,gold,96,96,6)
        wrong_key = rng.integers(0,2,112)
        negative, _ = register_pilots(photo,wrong_key,96,96,6)
        rows.append(dict(seed=seed+i, width=width, height=height, true_x=x, true_y=y,
                         negative_accepted=negative["accepted"], **result))
    return dict(seed=seed, scenes=n, accepted=sum(r["accepted"] for r in rows),
                negatives_accepted=sum(r["negative_accepted"] for r in rows),
                total_initial_wrong=sum(r["initial_wrong"] for r in rows),
                total_aligned_wrong_accepted=sum(r["aligned_wrong"] for r in rows if r["accepted"]),
                total_initial_wrong_accepted=sum(r["initial_wrong"] for r in rows if r["accepted"]), rows=rows)


def real(folder):
    target = bits(SCENE_SEED)
    scores = {}
    for path in sorted(folder.glob("poster-*.png")):
        data = np.asarray(Image.open(path).convert("RGB"),np.float32)/255
        if data.shape != (384,384,3):
            raise ValueError("Se requieren fotogramas completos de 384×384")
        score = assess_lattice(data,target,96,96,6)
        scores[path.stem] = dict(sha256=sha256(path.read_bytes()).hexdigest(),**score)
    return scores


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--images", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    summary = dict(post_hoc=True, generated=real(args.images), controls=controls())
    args.out.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in summary["controls"].items() if k != "rows"})
