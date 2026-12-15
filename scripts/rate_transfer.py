"""G32R. Repetición CPU en veinte objetos de cinco categorías del Smithsonian."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter
import re
import secrets
from urllib.parse import urlsplit
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageOps

from scripts.fetch_data import distance, verify
from scripts.window_exam import derive, verify_exam
from scripts.window_input import ROOT, measurement, read, queue, save, sha
from scripts.rate_run import (emit, tag, calibration, receipt_record, message, spec, edge_order,
                              match_receive, require, destination, read_rgb)
from scripts.small_report import measures
from scripts.rate_summary import METRICS, assess, write_rows
from scripts.rate_score import label_check
from vida_forge import rates as rr
from vida_forge.window_policy import SENSOR, apply_reply, constrain, pack, unpack
from vida_forge.small_channel import repeated
from vida_forge.windows import blocks

EXTRA = ("data/rate-transfer.json", "results/windows/transfer/prediction.md",
         "scripts/rate_transfer.py", "scripts/fetch_data.py", "scripts/small_report.py",
         "docs/RATE-TRANSFER.md")
GROUPS = {"basket":4, "mineral":4, "orchid":4, "quilt":4, "teapot":4}


def fingerprint():
    return {**spec(), **{k:sha(ROOT / k) for k in EXTRA}}


def fetch(directory, download=False):
    require(not directory.resolve().is_relative_to(ROOT), "Guarda las fuentes fuera de Git")
    directory.mkdir(parents=True, exist_ok=True)
    items = read(ROOT / "data/rate-transfer.json")["items"]
    require(Counter(x["group"] for x in items) == Counter(GROUPS), "Grupos incompletos")
    for field in ("id","record","media_id","sha256"):
        require(len({x[field] for x in items}) == 20, "Registro duplicado")
    signatures = {}
    photos = {}
    for x in items:
        url = urlsplit(x["url"])
        require(url.scheme == "https" and url.netloc == "ids.si.edu"
                and url.path.startswith("/ids/deliveryService") and x["source_access"] == "CC0"
                and x["license"] == "CC0-1.0" and x["bytes"] <= 3_000_000
                and re.fullmatch(r"rep-[a-z]+-[0-9]{2}", x["id"])
                and x["path"] in (x["id"]+".jpg", x["id"]+".png"), "Ficha de recurso incorrecta")
        path = directory / x["path"]
        if not path.exists() and download:
            with urlopen(x["url"], timeout=45) as source:
                require(urlsplit(source.geturl()).netloc == "ids.si.edu", "Servidor distinto")
                raw = source.read(x["bytes"]+1)
            verify(raw, x)
            path.write_bytes(raw)
        raw = path.read_bytes()
        fp = verify(raw, x)
        require(all(distance(fp, other) > 9 for other in signatures.values()),
                "Miniaturas demasiado próximas")
        signatures[x["id"]] = fp
        with Image.open(BytesIO(raw)) as src:
            pic = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"), (256,256),
                               Image.Resampling.LANCZOS)
            photos[x["id"]] = (x["group"], np.asarray(pic).copy())
    return signatures, photos


def prepare(directory, exam, replay=None, download=False):
    stop = destination(exam, "commitment.json")
    _, photos = fetch(directory, download)
    vault, inbox = exam / "vault", exam / "inbox"
    vault.mkdir(exist_ok=True)
    inbox.mkdir(exist_ok=True)
    pending = vault / "local.json"
    if pending.exists():
        key = read(pending)["key"]
        require(replay is None or replay == key, "Semilla distinta al reanudar")
    else:
        key = replay if replay is not None else secrets.token_hex(32)
        require(bool(re.fullmatch("[a-f0-9]{64}", key)), "La semilla debe tener 32 bytes")
        save(pending, dict(key=key))
    scenes, inputs = {}, {}
    for name, (group, x) in photos.items():
        rid = derive(key, "opaque/"+name)[:24]
        rng = np.random.default_rng(int(derive(key, "noise/"+name),16))
        ref = blocks(x)
        a, b = SENSOR.primary(ref), SENSOR.auxiliary(ref)
        y = a + rng.integers(-1, 2, a.shape)
        answer = b + rng.integers(-1, 2, b.shape)
        q, r, aux = inbox / (rid+".sum"), vault / (rid+".npy"), vault / (rid+".aux")
        q.write_bytes(pack(y+1, 10))
        np.save(r, x, allow_pickle=False)
        aux.write_bytes(pack(answer+1, 27))
        scenes[rid] = dict(name=name, group=group, reference=sha(r), answer=sha(aux))
        inputs[rid] = sha(q)
    save(vault / "key.json", dict(key=key, scenes=dict(sorted(scenes.items()))))
    save(inbox / "index.json", dict(sorted(inputs.items())))
    save(stop, dict(protocol="G32R", scenes=20, shape=[256,256,3], key=sha(vault/"key.json"),
                    inbox=sha(inbox/"index.json"), files=fingerprint()))
    verify_exam(exam)
    print("G32R compromiso · SHA-256", sha(stop))


def fixed_mask(y, rid):
    m = np.zeros(rr.N, bool)
    m[edge_order(y,rid)[:1638]] = True
    return m.reshape(rr.SHAPE)


def send(exam, target, commitment):
    path = destination(target, "transfer.json")
    require(sha(exam / "commitment.json") == commitment, "Compromiso distinto")
    verify_exam(exam)
    require(read(exam / "commitment.json")["files"] == fingerprint(), "Cambió el software")
    if not (target / "messages.json").exists():
        emit(exam, target, commitment)
    basic = sha(target / "messages.json")
    registered = receipt_record(exam / "inbox", target, basic)
    require(registered["source"] == commitment, "Se mezclaron fuentes")
    fixed = {}
    for rid in queue(exam / "inbox"):
        y = measurement(exam / "inbox", rid)
        mask = fixed_mask(y, rid)
        aux = unpack((exam / "vault" / (rid+".aux")).read_bytes(), (*rr.SHAPE,3), 27)
        msg = pack(mask, 1) + pack(aux[mask], 27)
        require(len(msg) == rr.budget("fixed",10)["bytes_extra"], "Coste de control distinto")
        file = target / rid / "fixed.bin"
        file.write_bytes(msg)
        fixed[rid] = sha(file)
    save(path, dict(protocol="G32R", commitment=commitment, files=fingerprint(), basic=basic, fixed=fixed))
    print("760 mensajes · SHA-256", sha(path), flush=True)


def check_send(inbox, messages, receipt):
    require(sha(messages / "transfer.json") == receipt, "Registro de mensajes distinto")
    info = read(messages / "transfer.json")
    require(info["protocol"] == "G32R" and info["files"] == fingerprint(), "Protocolo incorrecto")
    log = receipt_record(inbox, messages, info["basic"])
    require(info["commitment"] == log["source"] and set(info["fixed"]) == set(queue(inbox)),
            "Control incompleto")
    return info, log


def receive(inbox, messages, target, receipt):
    """Este proceso no tiene ningún argumento para leer originales o claves."""
    stop = destination(target, "predictions.json")
    info, body = check_send(inbox, messages, receipt)
    files, times = {}, {}
    alpha = calibration()
    for i, rid in enumerate(queue(inbox)):
        (target / rid).mkdir(exist_ok=True)
        y = measurement(inbox, rid)
        before = constrain(repeated(y), y)
        order = edge_order(y, rid)
        for family, b in rr.ALL:
            t = perf_counter()
            if family == "none":
                result = before
            elif family == "fixed":
                raw = (messages / rid / "fixed.bin").read_bytes()
                require(sha256(raw).hexdigest() == info["fixed"][rid]
                        and len(raw) == rr.budget(family,b)["bytes_extra"], "Control alterado")
                mask = unpack(raw[:rr.N//8], rr.SHAPE, 1).astype(bool)
                require(np.array_equal(mask, fixed_mask(y, rid)), "Posiciones de control distintas")
                result = apply_reply(before, y, mask, raw[rr.N//8:])
            else:
                data = message(messages, body, rid, family, b)
                result = (match_receive(data, order, b, y, before) if family == "matched"
                          else rr.receive(y, data, family, b, alpha))
            name = rid+"/"+tag(family, b)+".npy"
            times[name] = perf_counter()-t
            np.save(target / name, result, allow_pickle=False)
            files[name] = sha(target / name)
        print(i+1, "/ 20 · respuestas", flush=True)
    check_send(inbox, messages, receipt)
    save(target / "timing.json", times)
    save(stop, dict(protocol="G32R", receipt=receipt, source=info["commitment"],
                    files=fingerprint(), predictions=files))
    print(len(files), "predicciones · SHA-256", sha(stop), flush=True)


def crosscheck(source, first):
    """Ejecutar solo tras el cierre del ensayo principal y de la réplica."""
    own, _ = fetch(source)
    old = read(ROOT / "data/window-photos.json")["items"]
    require(len(old) == 16, "Faltan fuentes independientes")
    other = {v["id"]:verify((first/v["path"]).read_bytes(), v) for v in old}
    pairs = {(a,b):distance(u,v) for a,u in own.items() for b,v in other.items()}
    return dict(pairs=len(pairs), minimum=min(pairs.values()),
                near=sorted({a for (a,_),v in pairs.items() if v <= 9}))


def score(exam, messages, dest, source, first, out, lock):
    start = perf_counter()
    report = destination(out, "checks.json")
    meta = dest / "predictions.json"
    require(sha(meta) == lock, "Huella de predicciones incorrecta")
    closing = read(meta)
    require(closing["files"] == fingerprint() and closing["protocol"] == "G32R"
            and sha(exam / "commitment.json") == closing["source"], "Resultados de otro examen")
    info, log = check_send(exam / "inbox", messages, closing["receipt"])
    require(info["commitment"] == closing["source"], "Compromiso distinto")
    key = verify_exam(exam)
    view = crosscheck(source, first)
    scene, data, rows, binary = {}, {}, [], {}
    for rid, item in sorted(key["scenes"].items()):
        scene[rid] = item["group"]
        ref = np.load(exam / "vault" / (rid+".npy"), allow_pickle=False)
        y = measurement(exam / "inbox", rid)
        base = constrain(repeated(y), y)
        pos = fixed_mask(y, rid)
        inbound = {m:message(messages, log, rid, *m) for m in rr.CANDIDATES + rr.MATCHED}
        binary[rid] = label_check(inbound, calibration())
        group = {}
        for family, b in rr.ALL:
            name = rid+"/"+tag(family,b)+".npy"
            x = read_rgb(dest, closing["predictions"], name)
            group[family,b] = x
            stat = measures(x, base, ref, y)
            require(stat["max_increase"] <= 0 and stat["violations"] == 0, "Falla del filtro o la suma")
            row = dict(id=rid, group=scene[rid], branch="mean", scene=item["name"],
                       family=family, b=b, **stat)
            rows.append(row)
            data[rid,"mean",(family,b)] = np.array([stat[v] for v in METRICS])
        fixed = blocks(group["fixed",10])
        require(np.array_equal(fixed[pos], blocks(ref)[pos])
                and np.array_equal(fixed[~pos], blocks(base)[~pos]), "Control distinto")
        for x,y0 in ((group["field",9],group["sparse",9]),(group["field",9],group["group",9]),
                     (group["field",3],group["ideal",1]),(group["field",2],base),(group["none",0],base)):
            require(np.array_equal(x, y0), "Falló una identidad interna")
    require(len(rows) == 780 and Counter(scene.values()) == Counter(GROUPS), "Réplica incompleta")
    write_rows(out / "scenes.csv", rows)
    results, sets = [], {}
    panels = {"transfer":sorted(scene)}
    panels.update({g:[k for k in sorted(scene) if scene[k] == g] for g in sorted(GROUPS)})
    if view["near"]:
        excluded = set(view["near"])
        panels["without_near"] = [rid for rid in sorted(scene) if key["scenes"][rid]["name"] not in excluded]
    for label, ids in panels.items():
        table, summary = assess(ids, scene, data, label, "mean")
        results.extend(table)
        sets[label] = summary
    write_rows(out / "contrasts.csv", results)
    save(out / "summary.json", dict(protocol="G32R", bootstrap_seed=321589, samples=20000,
                                    sets=sets, crosscheck=view, binary=binary))
    save(out / "costs.json", dict(sender=read(messages/"encoder-times.json"),
                                  receiver=read(dest/"timing.json"), grading=perf_counter()-start))
    save(report, dict(protocol="G32R", predictions=lock, key=key["key"], rows=len(rows),
                      hashes={k:sha(out/k) for k in ("scenes.csv","contrasts.csv","summary.json","costs.json")}))
    print(len(rows), "filas · SHA-256", sha(report))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    stages = {"prepare":("data","exam"), "send":("exam","messages"),
              "receive":("inbox","messages","out"),
              "score":("exam","messages","predictions","data","first-data","out")}
    for stage, paths in stages.items():
        child = sub.add_parser(stage)
        for field in paths:
            child.add_argument("--"+field, type=Path, required=True)
        if stage == "prepare":
            child.add_argument("--download", action="store_true")
            child.add_argument("--replay")
        else:
            arg = {"send":"commitment","receive":"receipt","score":"lock"}[stage]
            child.add_argument("--"+arg, required=True)
    a = parser.parse_args()
    if a.stage == "prepare":
        prepare(a.data, a.exam, a.replay, a.download)
    elif a.stage == "send":
        send(a.exam, a.messages, a.commitment)
    elif a.stage == "receive":
        receive(a.inbox, a.messages, a.out, a.receipt)
    else:
        score(a.exam, a.messages, a.predictions, a.data, a.first_data, a.out, a.lock)
