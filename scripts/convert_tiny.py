"""Verificación y conversión local de pesos. No ejecuta código del modelo."""
import argparse
import gc
from hashlib import file_digest
from pathlib import Path

import psutil
from safetensors import safe_open
from safetensors.torch import save_file
import torch

from scripts.fetch_tiny import ROOT, SPEC, verify
from scripts.window_input import read, save

RENAMES={
    "text_encoder/pytorch_model.bin":"text_encoder/model.safetensors",
    "unet/diffusion_pytorch_model.bin":"unet/diffusion_pytorch_model.safetensors",
    "vae/diffusion_pytorch_model.bin":"vae/diffusion_pytorch_model.safetensors"
}


def digest(p):
    with p.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def validate(dest):
    manifest=read(dest/"manifest.json")
    cfg=read(SPEC)
    expected={RENAMES.get(f["path"],f["path"]) for f in cfg["files"]}
    files={p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
    if (manifest["source"]!=digest(SPEC) or manifest["revision"]!=cfg["revision"]
            or set(manifest["outputs"])!=expected or files!=expected|{"manifest.json"}):
        raise ValueError("Manifiesto o conjunto de archivos incorrecto")
    for name,sha in manifest["outputs"].items():
        p=dest/name
        if not p.resolve().is_relative_to(dest.resolve()) or digest(p)!=sha:
            raise ValueError("Cambió un archivo convertido")
    return manifest


def convert_weights(source, target):
    """Carga restringida seguida de comparación tensor a tensor tras escribir."""
    state=torch.load(source,weights_only=True,map_location="cpu")
    if (not isinstance(state,dict) or not state or
            not all(isinstance(k,str) and type(v) is torch.Tensor and v.layout==torch.strided for k,v in state.items())):
        raise ValueError("El archivo no es un diccionario de tensores densos")
    # Los filtros de convolución pueden venir ordenados por canal al final.
    # Solo se reorganiza la memoria, sin cambiar valores ni dimensiones.
    if not target.exists():
        contiguous={k:v.contiguous() for k,v in state.items()}
        tmp=target.with_suffix(".tmp")
        save_file(contiguous,tmp,metadata={"format":"pt"})
        tmp.replace(target)
        del contiguous
    with safe_open(target,framework="pt",device="cpu") as reader:
        assert set(reader.keys())==set(state)
        for name,expected in state.items():
            v=reader.get_tensor(name)
            if v.dtype!=expected.dtype or not torch.equal(v,expected) or not torch.isfinite(v).all():
                raise ValueError("Conversión de pesos no idéntica")
    return sum(v.numel() for v in state.values())


def convert(source,dest):
    source,dest=source.resolve(),dest.resolve()
    if (dest.is_relative_to(ROOT) or dest.is_relative_to(source) or source.is_relative_to(dest)):
        raise ValueError("Se necesitan carpetas separadas fuera del repositorio")
    config=verify(source,download=False)
    if (dest/"manifest.json").exists():
        return validate(dest)
    dest.mkdir(parents=True,exist_ok=True)
    allowed={RENAMES.get(f["path"],f["path"]) for f in config["files"]}
    for item in dest.rglob("*"):
        if item.is_symlink() or (item.is_file() and item.relative_to(dest).as_posix() not in allowed):
            raise ValueError("Hay archivos ajenos a esta conversión")
    counts={}
    outputs={}
    for item in config["files"]:
        name=item["path"]
        outname=RENAMES.get(name,name)
        path=dest/outname
        path.parent.mkdir(exist_ok=True)
        if name in RENAMES:
            counts[name]=convert_weights(source/name,path)
            gc.collect()
            print("Tensores cotejados",name,counts[name],flush=True)
        else:
            if name.endswith(".bin"):
                raise ValueError("Archivo de pesos fuera del plan")
            content=(source/name).read_bytes()
            if path.exists() and content!=path.read_bytes():
                raise ValueError("Configuración local diferente")
            if not path.exists():
                path.write_bytes(content)
        outputs[outname]=digest(path)
    save(dest/"manifest.json",dict(source=digest(SPEC),revision=config["revision"],
         tensors=counts,outputs=outputs))
    return validate(dest)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if hasattr(psutil,"BELOW_NORMAL_PRIORITY_CLASS"):
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(1)
    result=convert(a.model,a.out)
    print("Archivos verificados",len(result["outputs"]))
