"""G33. Preparación y custodia independiente, sin abrir G28 ni G32R."""
from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
from pathlib import Path
import re
import secrets
from urllib.parse import urlsplit
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageOps

from scripts.fetch_data import distance, verify
from scripts.window_exam import derive, verify_exam
from scripts.window_input import ROOT, read, save, sha
from scripts.small_channel import destination, require
from scripts.seq_run import fingerprint, GROUPS
from vida_forge.window_policy import SENSOR, pack
from vida_forge.windows import blocks


def fetch(directory, download=False):
    require(not directory.resolve().is_relative_to(ROOT), "Guarda las fuentes fuera de Git")
    directory.mkdir(parents=True, exist_ok=True)
    items = read(ROOT / "data/sequence-sources.json")["items"]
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
                and re.fullmatch(r"seq-[a-z]+-[0-9]{2}", x["id"])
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
    save(stop, dict(protocol="G33", scenes=20, shape=[256,256,3], key=sha(vault/"key.json"),
                    inbox=sha(inbox/"index.json"), files=fingerprint()))
    verify_exam(exam)
    print("G33 compromiso · SHA-256", sha(stop))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--data",type=Path,required=True)
    cli.add_argument("--exam",type=Path,required=True)
    cli.add_argument("--download",action="store_true")
    cli.add_argument("--replay")
    a = cli.parse_args()
    prepare(a.data,a.exam,a.replay,a.download)
