"""Fuente fijada para un control local de otra arquitectura. Sin inferencia remota."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
SPEC=ROOT/"data/tiny-files.json"


def check_file(path,item):
    if path.stat().st_size!=item["bytes"]:
        raise ValueError("Tamaño cambiado en "+item["path"])
    if "sha256" in item:
        with path.open("rb") as f:
            actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=item["sha256"]:
            raise ValueError("Huella de pesos no válida")
    else:
        content=path.read_bytes()
        header=f"blob {len(content)}\0".encode()
        if hashlib.sha1(header+content).hexdigest()!=item["git_blob_sha1"]:
            raise ValueError("Huella de configuración no válida")


def verify(folder,download=False):
    root=folder.resolve()
    if root.is_relative_to(ROOT):
        raise ValueError("Los pesos deben mantenerse fuera del repositorio")
    root.mkdir(parents=True,exist_ok=True)
    config=json.loads(SPEC.read_text(encoding="utf8"))
    if config["repo"]!="segmind/tiny-sd" or config["revision"]!="cad0bd7495fa6c4bcca01b19a723dc91627fe84f":
        raise ValueError("Origen inesperado")
    for item in config["files"]:
        name=item["path"]
        path=(root/name).resolve()
        if (not re.fullmatch(r"[a-z0-9_.-]+(/[a-z0-9_.-]+)?",name) or not path.is_relative_to(root)
                or path.suffix not in (".json",".txt",".bin") or item["bytes"]>700000000):
            raise ValueError("Ruta o tamaño inválido")
        if not path.is_file() and download:
            if shutil.disk_usage(root).free < item["bytes"]+2_000_000_000:
                raise OSError("Falta espacio para la descarga")
            path.parent.mkdir(exist_ok=True,parents=True)
            url=f"https://huggingface.co/{config['repo']}/resolve/{config['revision']}/{name}"
            temp=path.with_suffix(path.suffix+".part")
            if temp.is_symlink():
                raise ValueError("Destino inválido")
            with urllib.request.urlopen(url, timeout=120) as response, temp.open("wb") as f:
                remaining=item["bytes"]
                while True:
                    data=response.read(min(remaining+1,1024*1024))
                    if not data:
                        break
                    remaining-=len(data)
                    if remaining<0:
                        raise ValueError("La descarga excede el tamaño esperado")
                    f.write(data)
            check_file(temp,item)
            temp.replace(path)
        check_file(path,item)
        print("OK",name,item["bytes"],flush=True)
    return config


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    verify(a.model,a.download)
