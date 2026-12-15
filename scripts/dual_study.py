"""Ensayo complementario R26. Compara escalado con búsqueda entera acotada."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import random
from time import perf_counter

import numpy as np

from vida_forge.coded import Probe, certificate, lower_bound
from vida_forge.dual_reading import DualProbe, direct_collision
from vida_forge.probes import differences


def one_error(m, e):
    """Descarta por diferencias todas las máscaras normalizadas en el intervalo."""
    if not 1 <= m <= 31 or not 0 <= e <= 4:
        raise ValueError("Fuera del presupuesto y del rango numérico de este estudio")
    g = 2*e+1
    a = lower_bound(m, e)
    upper = Probe(m,e).mask[-1]
    attempts = []
    for w in range(a, upper+1):
        # Los huecos menores que g ya fallan en los vectores unitarios.
        p, q = np.triu_indices(w-2*g+1, k=g)
        p, q = p+g, q+g
        n = len(p)
        for b,c,d in differences(m):
            matches = np.abs(p*b + q*c + w*d) >= g
            p, q = p[matches], q[matches]
            if len(p) == 0:
                break
        masks = [(0,int(i),int(j),w) for i,j in zip(p,q)]
        attempts.append(dict(W=w, tested=n, valid=len(masks)))
        if masks:
            for mask in masks:
                if not certificate(mask, m, e)["valid"]:
                    raise ArithmeticError("Certificado fallido")
            return dict(M=m, r=0, e=e, lower=a, scaled=upper, optimum=w, masks=masks,
                        counts=attempts)
    raise ArithmeticError("Fallo de la construcción")


def binary():
    """Cuando las dos lecturas admiten error no podemos restar un peso común."""
    start, end = 3, DualProbe(1).mask[-1]
    counts = []
    for w in range(4*start, end+1):
        valid = []
        tested = 0
        for p,q,s in combinations(range(start,w), 3):
            if min(q-p,s-q,w-s) < start:
                continue
            tested += 1
            mask = p,q,s,w
            if direct_collision(mask,1,1,1) is None:
                valid.append(mask)
        counts.append(dict(W=w, tested=tested, valid=len(valid)))
        if valid:
            return dict(M=1, r=1, e=1, optimum=w, scaled=end, masks=valid, counts=counts)
    raise ArithmeticError("Búsqueda incompleta")


def experiment(count=1_000_000, seed=2644201):
    probe = DualProbe()
    mask = probe.mask
    rng = random.Random(seed)
    pairs = list(product(range(-1,2), repeat=2))
    hist = Counter()
    digest = sha256()
    start = perf_counter()
    errors = 0
    for i in range(count):
        block = tuple(rng.randbytes(4))
        r, e = pairs[i%9]
        hist[str(r)+","+str(e)] += 1
        # El emisor calcula directamente las lecturas sin pasar por la inversa.
        s, y = probe.observe(block)
        answer = probe.recover(s+r,y+e)
        errors += int(answer != block)
        digest.update(bytes(answer))
    return dict(seed=seed, blocks=count, noise_pairs=hist, error_count=errors,
                mask=mask, widths=probe.widths, sha256=digest.hexdigest(),
                seconds=perf_counter()-start)


if __name__ == "__main__":
    parser=ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args=parser.parse_args()
    rows=[one_error(m,e) for m,e in ((5,0),(5,1),(9,1),(5,2))]
    rows.append(binary())
    for r in rows:
        print(r["M"],r["r"],r["e"],r["optimum"],r["masks"][:2],flush=True)
    sample=experiment()
    print(sample)
    report=dict(search=rows, sample=sample)
    args.out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")
