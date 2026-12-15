"""Compara el coste total de recuperar doce archivos tras una corrección local."""
from argparse import ArgumentParser
import json
from pathlib import Path
from time import perf_counter

from PIL import Image, features, __version__
import numpy as np

from vida_forge.sidecar import make_ticket, inspect_ticket, restore


CASES = {"books": 12595, "clock": 12583, "poster": 12643, "shelf_edit": 12607}


def must_refuse(image, ticket):
    try:
        restore(image, ticket)
    except ValueError:
        return
    raise ArithmeticError("Se aceptó un control negativo")


def run(initial, corrections):
    rows = []
    for tag, first in CASES.items():
        for seed in range(first, first + 3):
            name = f"{tag}-{seed}"
            f = initial/(name + ".png")
            g = corrections/(name + "-after.png")
            original, edited = f.read_bytes(), g.read_bytes()
            sizes = {}
            start = perf_counter()
            t = make_ticket(original, edited, png=True, sizes=sizes)
            encoded = perf_counter() - start
            start = perf_counter()
            if restore(edited, t) != original:
                raise ArithmeticError("Original diferente")
            recovered = perf_counter() - start
            portable = make_ticket(original, edited)
            if restore(edited, portable) != original:
                raise ArithmeticError("Fallo en modo portátil")
            for ticket in (t, portable):
                must_refuse(edited, ticket[:-1])
                must_refuse(edited, ticket[:-1] + bytes([ticket[-1] ^ 1]))
                must_refuse(edited[:-1] + bytes([edited[-1] ^ 1]), ticket)
            with Image.open(f) as x, Image.open(g) as y:
                changed = int((np.asarray(x) != np.asarray(y)).any(axis=2).sum())
            rows.append(dict(case=name, changed_pixels=changed, **inspect_ticket(t),
                             portable_bytes=len(portable), sizes=sizes, encode_verify_s=encoded,
                             restore_s=recovered))
    changed = [r for r in rows if r["changed_pixels"]]
    totals = {k:sum(r[k] for r in changed) for k in ("original_bytes", "edited_bytes",
              "portable_bytes", "ticket_bytes", "saved_bytes", "encode_verify_s", "restore_s")}
    totals["xor_deflate"] = sum(r["sizes"]["xor-deflate"] for r in changed)
    totals["deflate"] = sum(r["sizes"]["deflate"] for r in changed)
    totals["saving_fraction"] = totals["saved_bytes"]/totals["original_bytes"]
    totals["saving_including_edited"] = totals["saved_bytes"]/(totals["original_bytes"] +
                                                             totals["edited_bytes"])
    return dict(pillow=__version__, zlib_pillow=features.version("zlib"),
                zlib_ng=features.version("zlib_ng"), pairs=len(rows), changed_pairs=len(changed),
                verified_roundtrips=2*len(rows), refused_negative_controls=6*len(rows),
                changed_only=totals, rows=rows)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--initial", type=Path, required=True)
    p.add_argument("--corrections", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = run(args.initial, args.corrections)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(report["changed_only"], indent=2))
