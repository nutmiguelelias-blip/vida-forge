"""Descripción posterior de una terna generativa. No existe un original objetivo."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from itertools import combinations

from PIL import Image
import numpy as np
from skimage.metrics import structural_similarity


def patch_stats(img):
    """ROI y periodo elegidos tras observar la terna. No es una prueba de azar."""
    cells = img[12:112, 12:130].mean(axis=-1) > 127.5
    def rates(a):
        return {str(dx):float(np.mean(a[:, dx:] != a[:, :-dx])) for dx in (13, 26)}
    return dict(white_fraction=float(cells.mean()), horizontal_disagreement=rates(cells),
                vertical_disagreement=rates(cells.T))


def run(folder, info):
    images = {}
    stats = {}
    for label, expected in info["sha256"].items():
        if label not in ("frozen", "plain", "protected"):
            raise ValueError("Variante inválida")
        p = folder/("base-"+label+".png")
        if sha256(p.read_bytes()).hexdigest() != expected:
            raise ValueError("El archivo cambió")
        with Image.open(p) as img:
            if img.size != (256,256) or img.mode != "RGB":
                raise ValueError("Formato inesperado")
            x = np.asarray(img)
        images[label] = x.astype(float)/255
        stats[label] = patch_stats(x)
    distances = {}
    for a,b in combinations(images, 2):
        u, v = images[a], images[b]
        distances[a+"--"+b] = dict(mae=float(np.mean(abs(u-v))),
            ssim=float(structural_similarity(u, v, data_range=1, channel_axis=-1)),
            any_channel_changed=float(np.mean(np.any(u!=v,axis=-1))))
    return dict(post_hoc=True, x_range=[12,130], y_range=[12,112], end_exclusive=True,
                threshold=127.5, paired_differences=distances, patch=stats,
                seconds_in_50_steps=sum(row["seconds"] for row in info["history"]),
                max_step_allocated_bytes=max(row["peak_cuda_bytes"] for row in info["history"]))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--folder",type=Path,default=Path("docs/figures"))
    p.add_argument("--manifest",type=Path,default=Path("results/head/generation.json"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=run(args.folder,json.loads(args.manifest.read_text(encoding="utf8")))
    args.out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")
    print(report["patch"])
    print(report["paired_differences"])
