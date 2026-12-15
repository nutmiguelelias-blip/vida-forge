"""G32. El emisor, el receptor y el calificador se ejecutan en procesos distintos."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import ROOT, SEEDS, queue, measurement, sha, read, save
from scripts.small_channel import require, destination, read_rgb, base_record
from vida_forge import rates as rr
from vida_forge.window_policy import (edge_energy, named_seed, apply_reply, pack, unpack,
                                       constrain)
from vida_forge.small_channel import repeated

META = ROOT / "results/windows/rates"
REGISTERED = ("results/windows/rates/prediction.md", "results/windows/rates/calibration.json",
              "data/manifest.json", "data/window-reconstruction.json", "scripts/window_input.py",
              "scripts/window_exam.py", "scripts/rate_calibrate.py", "scripts/rate_run.py",
              "scripts/rate_score.py", "scripts/rate_summary.py", "scripts/small_channel.py",
              "vida_forge/small_channel.py", "vida_forge/rate16.py", "vida_forge/rates.py",
              "vida_forge/window_policy.py", "vida_forge/windows.py", "review/ratecheck.py",
              "docs/RATES.md")
SCHEMES = rr.CANDIDATES + rr.MATCHED
SEED_BRANCHES = (("mean", 0), *(("flux", s) for s in SEEDS))


def spec():
    return {path: sha(ROOT / path) for path in REGISTERED}


def calibration():
    path = META / "calibration.json"
    require(sha(path) == "55f3400f3496f222bbfe662d9c2268f36ea28e5a6066658fe4f4b9e4257c63ca",
            "Calibración modificada")
    return read(path)["order"]


def tag(family, b):
    return f"{family}-{b}"


def packets(rid):
    return {rid+"/"+tag(*m)+".bin" for m in SCHEMES}


def expected(rid):
    return {f"{rid}/{branch}-{s}-{tag(*m)}.npy" for branch, s in SEED_BRANCHES for m in SCHEMES}


def edge_order(y, rid):
    # La máscara solo depende de la primera lectura y del desempate público de G28.
    tie = np.random.default_rng(named_seed("tie", rid)).random(rr.N)
    return np.lexsort((tie, -edge_energy(y).ravel()))


def edge_mask(order, b):
    mask = np.zeros(rr.N, bool)
    mask[order[:rr.edge_count(b)]] = True
    return mask.reshape(rr.SHAPE)


def match_send(auxiliary, order, b):
    if not rr.edge_count(b):
        return b""
    mask = edge_mask(order, b)
    return pack(mask, 1) + pack(auxiliary[mask], 27)


def match_receive(data, order, b, y, base):
    require(len(data) == rr.budget("matched", b)["bytes_extra"], "Envío de bordes inválido")
    if not rr.edge_count(b):
        return base.copy()
    mask = unpack(data[:rr.N//8], rr.SHAPE, 1).astype(bool)
    require(np.array_equal(mask, edge_mask(order, b)), "La máscara no sigue el orden prefijado")
    return apply_reply(base, y, mask, data[rr.N//8:])


def emit(exam, dest, commitment):
    """Solo esta etapa dispone de los colores del emisor y del sensor auxiliar."""
    from scripts.window_exam import verify_exam
    require(sha(exam / "commitment.json") == commitment, "Examen incorrecto")
    verify_exam(exam)
    names = queue(exam / "inbox")
    stop = destination(dest, "messages.json")
    resources, times, files = spec(), {}, {}
    alpha = calibration()
    for i, rid in enumerate(names):
        folder = dest / rid
        folder.mkdir(exist_ok=True)
        rgb = np.load(exam / "vault" / (rid+".npy"), allow_pickle=False)
        aux = unpack((exam / "vault" / (rid+".aux")).read_bytes(), (*rr.SHAPE, 3), 27)
        order = edge_order(measurement(exam / "inbox", rid), rid)
        source = rr.Sender(rgb, alpha)
        for family, b in SCHEMES:
            start = perf_counter()
            data = (match_send(aux, order, b) if family == "matched"
                    else source.encode(family, b, rid))
            name = rid+"/"+tag(family, b)+".bin"
            times[name] = perf_counter()-start
            require(len(data) == rr.budget(family, b)["bytes_extra"], "Longitud inconsistente")
            (dest / name).write_bytes(data)
            files[name] = sha(dest / name)
        print(i+1, "/", len(names), "paquetes preparados", flush=True)
    require(set(files) == set.union(*(packets(n) for n in names)) and resources == spec(),
            "Emisión incompleta o cambiaron las reglas")
    save(dest / "encoder-times.json", times)
    save(stop, dict(protocol="G32", source=commitment, inbox=sha(exam / "inbox/index.json"),
                    spec=resources, messages=files))
    print(len(files), "paquetes · SHA-256", sha(stop), flush=True)


def receipt_record(inbox, folder, receipt):
    path = folder / "messages.json"
    require(sha(path) == receipt, "Cambió el envío")
    log = read(path)
    require(log["spec"] == spec() and log["protocol"] == "G32"
            and log["inbox"] == sha(inbox / "index.json"), "Reglas o buzón distintos")
    names = queue(inbox)
    require(set(log["messages"]) == set.union(*(packets(r) for r in names)), "Faltan paquetes")
    return log


def message(folder, log, rid, family, b):
    name = rid+"/"+tag(family, b)+".bin"
    data = (folder / name).read_bytes()
    require(sha256(data).hexdigest() == log["messages"][name]
            and len(data) == rr.budget(family, b)["bytes_extra"], "Mensaje inválido")
    return data


def decode(inbox, messages, recon, dest, receipt, original_lock):
    """Usar cada paquete por separado. Ningún receptor accede al original."""
    stop = destination(dest, "predictions.json")
    log = receipt_record(inbox, messages, receipt)
    original = base_record(inbox, recon, original_lock)
    names = queue(inbox)
    alpha = calibration()
    files, times = {}, {}
    for i, rid in enumerate(names):
        folder = dest / rid
        folder.mkdir(exist_ok=True)
        y = measurement(inbox, rid)
        order = edge_order(y, rid)
        for branch, s in SEED_BRANCHES:
            base = (constrain(repeated(y), y) if branch == "mean"
                    else read_rgb(recon, original, f"{rid}/{s}/protected-projected.npy"))
            for family, b in SCHEMES:
                name = f"{rid}/{branch}-{s}-{tag(family, b)}.npy"
                data = message(messages, log, rid, family, b)
                start = perf_counter()
                if family == "matched":
                    result = match_receive(data, order, b, y, base)
                else:
                    prior = base if branch == "flux" else None
                    result = rr.receive(y, data, family, b, alpha, prior)
                times[name] = perf_counter()-start
                np.save(dest / name, result, allow_pickle=False)
                files[name] = sha(dest / name)
        print(i+1, "/", len(names), "respuestas cerradas", flush=True)
    require(set(files) == set.union(*(expected(n) for n in names)), "Faltan respuestas")
    receipt_record(inbox, messages, receipt)
    save(dest / "decoder-times.json", times)
    save(stop, dict(protocol="G32", receipt=receipt, carrier=original_lock,
                    spec=log["spec"], predictions=files))
    print(len(files), "predicciones · SHA-256", sha(stop), flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    plans = {"emit": ("exam", "out"), "decode": ("inbox", "messages", "recon", "out"),
             "score": ("exam", "messages", "recon", "predictions", "small", "out")}
    for step, fields in plans.items():
        cli = sub.add_parser(step)
        for f in fields:
            cli.add_argument("--" + f, type=Path, required=True)
        flags = {"emit": ("commitment",), "decode": ("receipt", "base-lock"),
                 "score": ("lock", "small-lock")}[step]
        for f in flags:
            cli.add_argument("--" + f, required=True)
    a = parser.parse_args()
    if a.mode == "emit":
        emit(a.exam, a.out, a.commitment)
    elif a.mode == "decode":
        decode(a.inbox, a.messages, a.recon, a.out, a.receipt, a.base_lock)
    else:
        from scripts.rate_score import score
        score(a.exam, a.messages, a.recon, a.predictions, a.small, a.out, a.lock, a.small_lock)


if __name__ == "__main__":
    main()
