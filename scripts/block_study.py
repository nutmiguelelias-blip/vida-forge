"""Contrasta la enumeración de bloques con las cuentas analíticas, sin datos externos."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
import json
from math import comb, sqrt, prod
from pathlib import Path
from random import Random
from statistics import mean, stdev

from vida_forge.ticket import FiberCodec, bits


def sum_size(s, m):
    # Inclusión-exclusión, calculada sin las tablas del codificador.
    return sum((-1)**j * comb(4, j) * comb(s - j * (m + 1) + 3, 3)
               for j in range(5) if s >= j * (m + 1))


def sample(lots=1024, seed=4751001):
    rng, codec = Random(seed), FiberCodec("C")
    lengths = []
    for _ in range(lots):
        xs = tuple(tuple(rng.randrange(256) for _ in range(4)) for _ in range(64))
        ys, data = codec.pack(xs)
        if codec.unpack(ys, data) != xs:
            raise ArithmeticError("No se recuperó el original")
        individual, joint = codec.lengths(ys)
        n = prod(codec.count(y) for y in ys)
        for bad in (n, 1 << joint):
            try:
                codec.unpack(ys, bad.to_bytes((bad.bit_length() + 7) // 8, "big"))
            except ValueError:
                continue
            raise ArithmeticError("Se aceptó un índice prohibido")
        lengths.append((individual, joint, individual - joint, len(data)))
    return dict(seed=seed, lots=lots, blocks_per_lot=64, errors=0,
                **{name: dict(mean=mean(values), standard_error=stdev(values)/sqrt(lots),
                              minimum=min(values), maximum=max(values))
                   for name, values in zip(("independent_bits", "joint_bits", "saving_bits",
                                            "joint_bytes"), zip(*lengths))})


def run():
    exhaustive = {}
    for m in (1, 2, 3, 7):
        out = {}
        for k in "SRCDQ":
            codec = FiberCodec(k, m)
            counts = Counter()
            for block in product(range(m + 1), repeat=4):
                y, n, i = codec.rank(block)
                if codec.unrank(y, i) != block:
                    raise ArithmeticError("Fallo de inversión")
                counts[y] += 1
            if any(n != codec.count(y) for y, n in counts.items()):
                raise ArithmeticError("Tamaño de fibra incorrecto")
            out[k] = dict(measurements=len(counts), maximum=max(counts.values()))
        exhaustive[str(m)] = out

    maxima = {}
    for k, values, public_width in (("S", range(1021), 10), ("Q", range(256), 8)):
        codec = FiberCodec(k, 255)
        counts = [codec.count((v,)) for v in values]
        for v, n in zip(values, counts):
            sums = [v] if k == "S" else range(4 * v, 4 * v + 4)
            if n != sum(sum_size(s, 255) for s in sums):
                raise ArithmeticError("Discrepancia con la fórmula combinatoria")
        if sum(counts) != 256**4:
            raise ArithmeticError("Faltan o sobran bloques")
        maximum = max(counts)
        maxima[k] = dict(signatures=[i for i, n in enumerate(counts) if n == maximum],
                          maximum=maximum, separate_bits=bits(maximum) * 64,
                          joint_bits=bits(maximum**64), public_bits=public_width * 64,
                          total_bits=bits(maximum**64) + public_width * 64, original_bits=2048)
    return dict(exhaustive=exhaustive, worst_8bit=maxima, sample_C=sample(),
                binary_64=dict(possibilities=6**64, independent_bits=bits(6)*64,
                               joint_bits=bits(6**64), byte_aligned_size=21))


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    report = json.dumps(run(), indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(report + "\n", encoding="utf8", newline="\n")
    print(report)
