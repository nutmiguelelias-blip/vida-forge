"""Controles de la construcción general y prueba de inversión con ruido entero."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from time import perf_counter

from vida_forge.coded import Probe, certificate, capacity_witness, lower_bound, exact_noiseless


def cases():
    # Toda diferencia admisible con suma constante se reduce a una pareja (b,c).
    for m in [*range(1, 65), 127, 128, 253, 254, 255, 256]:
        for e in (0, 1, 3):
            probe = Probe(m, e)
            W = probe.mask[-1]
            limit = lower_bound(m, e)
            if W != exact_noiseless(m)*(2*e+1) or not limit <= W:
                raise ArithmeticError("Cota incorrecta")
            check = certificate(probe.mask, m, e)
            if not check["valid"]:
                raise ArithmeticError("Máscara con colisión")
            subcritical = (*probe.mask[:3], limit-1)
            witness = capacity_witness(subcritical, m, e)
            if not witness:
                raise ArithmeticError("Testigo ausente")
            yield dict(M=m, e=e, mask=probe.mask, bound=limit, difference_check=check,
                       subcritical=subcritical, witness=witness)


def experiment(n=1_000_000, seed=2435107):
    rng = random.Random(seed)
    probe = Probe(255, 1)
    hist = Counter()
    digest = sha256()
    start = perf_counter()
    errors = 0
    for _ in range(n):
        block = tuple(rng.randbytes(4))
        noise = rng.randrange(-1, 2)
        hist[noise] += 1
        s, z = probe.observe(block)
        estimate = probe.recover(s, z + noise)
        digest.update(bytes(estimate))
        errors += int(estimate != block)
    return dict(seed=seed, blocks=n, mask=probe.mask, noise=dict(hist), errors=errors,
                sha256=digest.hexdigest(), seconds=perf_counter()-start)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = list(cases())
    sample = experiment()
    if sample["errors"]:
        raise ArithmeticError("Invertir la lectura falló")
    report = dict(cases=results, random_check=sample)
    args.out.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8", newline="\n")
    print(len(results), "casos")
    print(sample)
