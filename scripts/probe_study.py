"""Dos instrumentos para identificar un bloque. Datos de tamaño pequeño y controles."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path

from vida_forge.probes import first_conflict, minimum, observe, query, recover, subsets, weights


def check_examples(m, e, masks):
    inputs = tuple(product(range(m+1), repeat=4))
    for w in masks:
        readings = set()
        for x in inputs:
            v = sum(a*b for a,b in zip(x, w))
            for error in range(-e, e+1):
                pair = (sum(x), v+error)
                if pair in readings:
                    raise AssertionError("Dos entradas comparten lectura")
                readings.add(pair)
    for x in inputs:
        s, v = observe(x, m, e)
        for noise in range(-e, e+1):
            if recover(s, v+noise, m, e) != x:
                raise AssertionError("Fallo de inversión")
    return len(inputs)*(2*e+1)


def run():
    table = []
    for m, e in [(1, i) for i in range(4)] + [(j, 0) for j in range(2, 8)]:
        row = minimum(m, e)
        row["readings_per_mask"] = check_examples(m, e, row["masks"])
        row["simple_weights"] = weights(m, e)
        row["negative_control"] = first_conflict((0, 1, 2, 3), m, e)
        table.append(row)
    summary = subsets()
    counts = []
    for block in product(range(2), repeat=4):
        y, steps = query(block, summary["policy"])
        if y != block:
            raise AssertionError("Árbol incorrecto")
        counts.append(steps)
    if sum(counts) != summary["total"] or max(counts) != summary["worst"]:
        raise AssertionError("Costes sin reproducir")
    summary["replay"] = counts
    return dict(instrument_A=table, instrument_B=summary)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    print([(row["M"], row["e"], row["W"]) for row in result["instrument_A"]])
