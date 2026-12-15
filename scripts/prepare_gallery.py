"""Exporta solo salidas sintéticas aprobadas y los datos necesarios para el visor."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter

from vida_forge.registration import pilot_mask
from vida_forge.scenes import poster, bookshelf, SCENE_SEED
from scripts.registration_check import bits

ROOT = Path(__file__).resolve().parents[1]
CASES = ("clock", "poster", "books", "shelf_edit", "cafe", "water", "nature")


def errors(photo, x, y, sx, sy):
    gray = np.asarray(photo, np.float32).mean(2)/255
    column = np.rint(x+(np.arange(16)+.5)*sx-.5).astype(int)
    row = np.rint(y+(np.arange(16)+.5)*sy-.5).astype(int)
    readings = uniform_filter(gray,3)[np.ix_(row,column)] < .5
    mistakes = np.argwhere((readings != bits(SCENE_SEED)) & ~pilot_mask())
    return [[int(column[j]), int(row[i])] for i,j in mistakes]


def make_export(images, corrections, simulation):
    public = ROOT/"docs/figures"
    public.mkdir(exist_ok=True, parents=True)
    report = json.loads((corrections/"readout.json").read_text(encoding="utf-8"))
    alignment = json.loads((ROOT/"results/registration.json").read_text(encoding="utf-8"))
    payload = {label:[] for label in CASES}
    for stem, record in report["cases"].items():
        source = record["generation"]
        case = source["case"]
        if case not in payload:
            continue
        if stem != case+"-"+str(source["seed"]):
            raise ValueError("Nombre inesperado")
        files = [(images/(stem+".png"), source["sha256"])]
        adjusted = record["corrected_file_sha256"]
        has_change = adjusted is not None and adjusted != source["sha256"]
        if has_change:
            files.append((corrections/(stem+"-after.png"), adjusted))
        for path, digest in files:
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Una figura no coincide con el registro")
            with Image.open(path) as im:
                if im.size != (384,384) or im.mode != "RGB":
                    raise ValueError("Formato de imagen inesperado")
            shutil.copyfile(path, public/path.name)
        info = dict(id=stem, seed=source["seed"], after=has_change, s=round(source["generative_s"],1),
                    diagnosis=record["diagnosis"])
        if case == "poster":
            a = alignment["generated"][stem]
            photo = Image.open(images/(stem+".png"))
            before = errors(photo, 96,96,6,6)
            after = errors(photo, a["x"],a["y"],a["pitch_x"],a["pitch_y"])
            if len(before) != a["initial_wrong"] or len(after) != a["aligned_wrong"]:
                raise ValueError("No cuadran los contadores de registro")
            info.update(original=before, aligned=after, grid=[a["x"],a["y"],a["pitch_x"],a["pitch_y"]])
        payload[case].append(info)
    poster()[0].save(public/"poster-source.png")
    bookshelf()[0].save(public/"shelf_edit-source.png")
    shutil.copyfile(simulation/"reflection-reference.png", public/"reflection-reference.png")
    shutil.copyfile(corrections/"readout.json", ROOT/"results/generation.json")
    (ROOT/"web/gallery-data.js").write_text("window.gallery = "+json.dumps(
        payload,ensure_ascii=False,separators=(",",":"))+";\n", encoding="utf8", newline="\n")
    print({k:len(v) for k,v in payload.items()})


if __name__ == "__main__":
    parser = ArgumentParser()
    for name in ("images","corrections","simulation"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    make_export(args.images,args.corrections,args.simulation)
