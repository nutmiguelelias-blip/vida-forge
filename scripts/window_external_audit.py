"""Auditoría posterior a la calificación G28–G30. Solo requiere NumPy.

La huella suministrada debe proceder del cierre previo a abrir la reserva.
Se contrastan predicciones y medidas, sin reproducir la inferencia ni certificar
el orden temporal de los cierres. No se exportan claves, nombres ni rutas.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

import numpy as np


SCENES, SIDE, BUDGET = 20, 128, 1638
SEEDS = ("708093", "527681")
METHODS = ("frozen", "plain", "protected", "uniform", "volume", "shuffle",
           "fast", "tiny", "nearest", "classic", "net", "guard", "draw")
EXTRA = ("rounded", "brightness", "edge_rank")
LOCAL = ("native", "clip", "continuous", "projected", "certified")
ASK = ("random", "spread", "volume", "edge", "edge_volume", "disagreement",
       "minimax", "rounded_volume")
METRICS = ("mse", "mae", "violation")


class Invalid(ValueError):
    """Solo mensajes fijos que se pueden publicar."""


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, "hash_" + path.suffix.lstrip("."))
    return data


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate_json_key")
    return result


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def decode(data, shape, width):
    count = math.prod(shape) * width
    require(len(data) == (count + 7) // 8, "packet_size")
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8), bitorder="big")
    require(not bits[count:].any(), "packet_padding")
    fields = bits[:count].reshape(-1, width)
    values = np.zeros(len(fields), dtype=np.int32)
    for column in fields.T:
        values = 2 * values + column
    return values.reshape(shape)


def pixels(data, continuous=False):
    x = np.load(io.BytesIO(data), allow_pickle=False)
    require(x.shape == (2 * SIDE, 2 * SIDE, 3), "image_shape")
    require(x.dtype == (np.float64 if continuous else np.uint8), "image_type")
    require(x.min() >= 0 and x.max() <= 255, "image_range")
    return x.astype(np.float64)


def sums(x):
    # Cuatro esquinas por canal, sin reordenar los canales de color.
    return x[::2, ::2] + x[::2, 1::2] + x[1::2, ::2] + x[1::2, 1::2]


def measure(x, truth, y):
    error = x.astype(np.float64) - truth
    squared = error ** 2
    violations = np.abs(sums(x.astype(np.float64, copy=False)) - y) > 1 + 1e-7
    return (squared.mean(), np.abs(error).mean(), violations.mean()), sums(squared)


def read_scores(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    fields = reader.fieldnames
    require(fields and len(fields) == len(set(fields)), "csv_header")
    result = {}
    for row in reader:
        key = tuple(row[k] for k in ("id", "seed", "method", "stage"))
        require(key not in result, "duplicate_row")
        values = tuple(float(row[k]) for k in METRICS)
        require(all(map(math.isfinite, values)), "nonfinite_score")
        result[key] = values
    return result


def plan(names, rounding):
    for name in names:
        for seed in SEEDS:
            for method in METHODS:
                yield name, seed, method, LOCAL + ASK
            if rounding and seed == SEEDS[0]:
                for method in EXTRA:
                    yield name, seed, method, ("native", "projected")


def audit(exam, requests, recon, rows, lock, report):
    # Primera operación sobre disco. Ninguna lectura de la reserva antes de esto.
    output = parse(checked(recon / "output-lock.json", lock))
    request = parse(checked(requests / "request-lock.json", output["requests"]))
    index = parse(checked(exam / "inbox/index.json", output["inbox"]))
    require(request["protocol"] == "G28+G29+G30" and request["k"] == BUDGET
            and request["inbox"] == output["inbox"], "protocol")
    rounding = output["rounding"]
    require(type(rounding) is bool and rounding is request["rounding"], "rounding")
    require(len(index) == SCENES and all(re.fullmatch("[0-9a-f]{24}", n) for n in index),
            "scene_index")
    groups = list(plan(sorted(index), rounding))
    expected = {(n, s, m, a): f"{n}/{s}/{m}-{a}.npy"
                for n, s, m, stages in groups for a in stages}
    masks = {f"{n}-{m}-{a}.mask" for n in index for m in METHODS for a in ASK}
    require(set(request["masks"]) == masks == {p.name for p in requests.glob("*.mask")},
            "mask_coverage")
    require(set(output["outputs"]) == set(expected.values()) ==
            {p.relative_to(recon).as_posix() for p in recon.rglob("*.npy")}, "output_coverage")
    csv_data = rows.read_bytes()
    scores = read_scores(csv_data)
    require(scores.keys() == expected.keys(), "row_coverage")
    commitment = parse((exam / "commitment.json").read_bytes())
    require(commitment["protocol"] == "G28" and commitment["inbox"] == output["inbox"]
            and commitment["scenes"] == SCENES and commitment["shape"] == [2*SIDE, 2*SIDE, 3],
            "exam_commitment")
    vault = exam / "vault"
    catalog = parse(checked(vault / "key.json", commitment["key"]))["scenes"]
    require(catalog.keys() == index.keys(), "catalog")
    report.update(output_sha256=lock, rows_sha256=digest(csv_data), rounding=rounding)
    counts = report["counts"]
    errors = report["discrepancies"]
    maxima = report["max_absolute_difference"]
    previous = None
    for name, seed, method, stages in groups:
        if previous != name:
            entry = catalog[name]
            truth = pixels(checked(vault / (name + ".npy"), entry["reference"]))
            checked(vault / (name + ".aux"), entry["answer"])
            packet = checked(exam / "inbox" / (name + ".sum"), index[name])
            y = decode(packet, (SIDE, SIDE, 3), 10) - 1
            require(np.all(np.abs(sums(truth) - y) <= 1), "incompatible_truth")
            questions = {}
            for m in METHODS:
                for a in ASK:
                    filename = f"{name}-{m}-{a}.mask"
                    raw = checked(requests / filename, request["masks"][filename])
                    mask = decode(raw, (SIDE, SIDE), 1).astype(bool)
                    require(mask.sum() == BUDGET, "mask_budget")
                    questions[m, a] = mask
                    counts["masks"] += 1
            previous = name
            counts["scenes"] += 1
        for stage in stages:
            key = name, seed, method, stage
            path = expected[key]
            x = pixels(checked(recon / path, output["outputs"][path]), stage == "continuous")
            values, sse = measure(x, truth, y)
            counts["rows"] += 1
            for field, observed, stated in zip(METRICS, values, scores[key]):
                delta = abs(float(observed) - stated)
                maxima[field] = max(maxima[field], delta)
                errors[field] += int(delta > 1e-8)
            if stage == "native":
                native_sse = sse
            elif stage == "projected":
                projected = x
            elif stage == "certified":
                counts["certified_groups"] += sse.size
                errors["sse_increases"] += int(np.count_nonzero(sse > native_sse))
            elif stage in ASK:
                selected = questions[method, stage].repeat(2, 0).repeat(2, 1)
                counts["queried_blocks"] += BUDGET
                errors["inside_channels"] += int(np.count_nonzero((x != truth) & selected[..., None]))
                errors["outside_channels"] += int(np.count_nonzero((x != projected) & ~selected[..., None]))


def verify(**paths):
    report = dict(ok=False, counts=dict(scenes=0, rows=0, masks=0, queried_blocks=0,
                                       certified_groups=0),
                  discrepancies=dict(mse=0, mae=0, violation=0, inside_channels=0,
                                     outside_channels=0, sse_increases=0),
                  max_absolute_difference=dict.fromkeys(METRICS, 0.0), absolute_tolerance=1e-8)
    try:
        audit(**paths, report=report)
        report["ok"] = not any(report["discrepancies"].values())
    except Invalid as exc:
        report["failure"] = str(exc)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError, csv.Error) as exc:
        report["failure"] = type(exc).__name__
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("exam", "requests", "recon", "rows", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--lock", required=True)
    args = vars(parser.parse_args())
    target = args.pop("out")
    result = verify(**args)
    # Nunca sobrescribir entradas ni informes anteriores.
    with target.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
