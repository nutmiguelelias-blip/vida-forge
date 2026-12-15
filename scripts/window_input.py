"""Solo recibe el buzón de observaciones de 10 bits y parámetros públicos."""
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image

from vida_forge.window_policy import named_seed, unpack

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"data/window-reconstruction.json"
CONTRACT=json.loads(CONFIG.read_text(encoding="utf8"))
SEEDS=tuple(CONTRACT["seeds"])
PROMPT=CONTRACT["conditioning_prompt"]
BASE=("frozen","plain","protected","uniform","volume","shuffle")
GENERATORS=(*BASE,"fast","tiny")
CONTROLS=("nearest","classic","net","guard","draw")


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def save(p, x):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+".new")
    tmp.write_text(json.dumps(x,indent=2)+"\n",encoding="utf8",newline="\n")
    tmp.replace(p)


def queue(inbox):
    index=read(inbox/"index.json")
    if len(index)!=20 or not all(re.fullmatch("[a-f0-9]{24}",k) for k in index):
        raise ValueError("Índice inválido")
    return list(sorted(index))


def measurement(inbox, name):
    index=read(inbox/"index.json")
    if name not in index or not re.fullmatch("[a-f0-9]{24}",name):
        raise ValueError("Escena inválida")
    path=inbox/(name+".sum")
    if sha(path)!=index[name]:
        raise ValueError("Lectura alterada")
    y=unpack(path.read_bytes(),(128,128,3),10)-1
    if y.min() < -1 or y.max() > 1021:
        raise ValueError("Suma fuera del rango instrumental")
    return y


def condition(y):
    """La referencia de entrada a todos los generadores se deriva solo de la suma recibida."""
    rgb=np.clip(np.rint(y/4),0,255).astype(np.uint8)
    return Image.fromarray(rgb).resize((256,256),Image.Resampling.BICUBIC)


def effective_seed(name, nominal):
    return named_seed("seed-"+str(nominal),name)%(2**31)


def run_dir(folder, name, seed):
    if seed not in SEEDS or not re.fullmatch("[a-f0-9]{24}",name):
        raise ValueError("Encargo desconocido")
    d=folder/name/str(seed)
    d.mkdir(parents=True,exist_ok=True)
    return d


def write_png(folder, tag, rgb):
    if rgb.shape!=(256,256,3) or rgb.dtype!=np.uint8:
        raise ValueError("Cada respuesta debe ser RGB de 256 por 256")
    path=folder/(tag+".png")
    tmp=path.with_suffix(".tmp")
    Image.fromarray(rgb).save(tmp,format="PNG")
    tmp.replace(path)
    return sha(path)


def load_png(folder, tag):
    with Image.open(folder/(tag+".png"),formats=["PNG"]) as im:
        if im.size!=(256,256) or im.mode!="RGB":
            raise ValueError("Imagen de respuesta imprevista")
        return np.asarray(im).copy()
