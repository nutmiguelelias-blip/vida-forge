"""G31. Tres invocaciones separadas para emitir, decodificar y calificar."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import ROOT, SEEDS, save, read, sha, queue, measurement
from vida_forge import small_channel as codec
from vida_forge.window_policy import named_seed

SCHEMES = ("axis", "axis_checked", "multi", "multi_checked")
MESSAGE_BYTES = 18432
PAD_BYTES = 201  # 1 606 bits de reserva y 2 de alineación del último byte.
SPEC = ("vida_forge/small_channel.py", "vida_forge/window_policy.py", "vida_forge/windows.py",
        "scripts/window_input.py", "scripts/small_channel.py", "scripts/small_report.py",
        "scripts/window_exam.py", "data/window-reconstruction.json", "docs/SMALL-CHANNEL.md",
        "results/windows/small/prediction.md")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fingerprint():
    return {name: sha(ROOT / name) for name in SPEC}


def destination(folder, filename):
    require(not folder.resolve().is_relative_to(ROOT), "Elige una carpeta de trabajo fuera de Git")
    path = folder / filename
    require(not path.exists(), "La etapa ya se cerró")
    folder.mkdir(parents=True, exist_ok=True)
    return path


def table_hashes():
    return {k: sha256(codec.words(k).astype("<i8").tobytes()).hexdigest()
            for k in ("axis", "multi")}


def emit(exam, target, commitment):
    """El emisor simula un sensor con acceso al original sin usar la propuesta de la IA."""
    from scripts.window_exam import verify_exam
    require(sha(exam / "commitment.json") == commitment, "Examen distinto")
    verify_exam(exam)
    path = destination(target, "messages.json")
    names = queue(exam / "inbox")
    tags, times = {}, {}
    for rid in names:
        x = np.load(exam / "vault" / (rid + ".npy"), allow_pickle=False)
        noise = np.random.default_rng(named_seed("g31", rid)).integers(-1, 2, (128, 128))
        for kind in SCHEMES:
            t = perf_counter()
            data = codec.encode(x, noise, kind.split("_")[0], kind.endswith("_checked"))
            times[rid + "/" + kind] = perf_counter() - t
            require(len(data) == MESSAGE_BYTES, "Longitud de carga errónea")
            name = rid + "-" + kind + ".bin"
            (target / name).write_bytes(data + bytes(PAD_BYTES))
            tags[name] = sha(target / name)
    save(target / "timing-sender.json", times)
    save(path, dict(protocol="G31", source=commitment, inbox=sha(exam / "inbox/index.json"),
                    spec=fingerprint(), tables=table_hashes(), messages=tags))
    print("80 mensajes · SHA-256", sha(path), flush=True)


def check_messages(inbox, messages, receipt):
    path = messages / "messages.json"
    require(sha(path) == receipt, "Cambió el registro del emisor")
    log = read(path)
    require(log["protocol"] == "G31" and log["spec"] == fingerprint()
            and log["tables"] == table_hashes(), "La implementación difiere de la emisión")
    require(log["inbox"] == sha(inbox / "index.json"), "Examen diferente")
    require(set(log["messages"]) == {rid+"-"+k+".bin" for rid in queue(inbox) for k in SCHEMES},
            "Registro incompleto")
    return log


def read_message(messages, log, rid, kind):
    name = rid + "-" + kind + ".bin"
    data = (messages / name).read_bytes()
    require(sha256(data).hexdigest() == log["messages"][name], "Cambió el mensaje")
    require(len(data) == MESSAGE_BYTES + PAD_BYTES and not any(data[MESSAGE_BYTES:]),
            "Presupuesto alterado o relleno no nulo")
    return data[:MESSAGE_BYTES]


def read_rgb(folder, record, name):
    p = folder / name
    require(sha(p) == record[name], "Cambió una imagen del cierre")
    img = np.load(p, allow_pickle=False)
    require(img.shape == (256, 256, 3) and img.dtype == np.uint8, "Imagen incompatible")
    return img


def base_record(inbox, recon, original_lock):
    path = recon / "output-lock.json"
    require(sha(path) == original_lock, "Cambió el cierre G28")
    lock = read(path)
    require(lock["inbox"] == sha(inbox / "index.json"), "El cierre no corresponde al buzón")
    return lock["outputs"]


def decode(inbox, messages, recon, target, receipt, original_lock):
    """Lecturas, un solo mensaje por alternativa y las propuestas Base sin lecturas extra."""
    path = destination(target, "predictions.json")
    log = check_messages(inbox, messages, receipt)
    originals = base_record(inbox, recon, original_lock)
    times, outputs = {}, {}

    def predict(name, kind, prior=None):
        start = perf_counter()
        result = codec.decode(y, data, kind, prior=prior)
        times[name] = perf_counter() - start
        np.save(target / name, result, allow_pickle=False)
        outputs[name] = sha(target / name)

    for rid in queue(inbox):
        y = measurement(inbox, rid)
        for tag in SCHEMES:
            data = read_message(messages, log, rid, tag)
            predict(rid + "-" + tag + ".npy", tag.split("_")[0])
            if tag == "multi_checked":
                for seed in SEEDS:
                    prior = read_rgb(recon, originals, f"{rid}/{seed}/protected-projected.npy")
                    predict(f"{rid}-guided-{seed}.npy", "multi", prior)

    check_messages(inbox, messages, receipt)
    save(target / "timing-receiver.json", times)
    save(path, dict(protocol="G31", spec=fingerprint(), carrier=original_lock,
                    receipt=receipt, predictions=outputs))
    print(len(outputs), "predicciones · SHA-256", sha(path), flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="step", required=True)
    plans = {"emit": ("exam", "out"),
             "decode": ("inbox", "messages", "recon", "out"),
             "grade": ("exam", "messages", "recon", "predictions", "out")}
    for command, fields in plans.items():
        cli = sub.add_parser(command)
        for name in fields:
            cli.add_argument("--" + name, type=Path, required=True)
        if command == "emit":
            cli.add_argument("--commitment", required=True)
        elif command == "decode":
            cli.add_argument("--receipt", required=True)
            cli.add_argument("--base-lock", required=True)
        else:
            cli.add_argument("--lock", required=True)
    a = parser.parse_args()
    if a.step == "emit":
        emit(a.exam, a.out, a.commitment)
    elif a.step == "decode":
        decode(a.inbox, a.messages, a.recon, a.out, a.receipt, a.base_lock)
    else:
        from scripts.small_report import grade
        grade(a.exam, a.messages, a.recon, a.predictions, a.out, a.lock)


if __name__ == "__main__":
    main()
