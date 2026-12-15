"""Obtiene únicamente los archivos del manifiesto, o los comprueba sin red."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import time

from vida_forge.flux import MODELS


def verify_files(dest, allow_download=False, variant="fast", reuse=None):
    if variant not in MODELS:
        raise ValueError("Variante desconocida")
    manifest = Path(__file__).resolve().parents[1]/"data"/(variant+"-files.json")
    spec = json.loads(manifest.read_text(encoding="utf-8"))
    repo, rev, _, _ = MODELS[variant]
    if spec["revision"] != rev or spec["source"] != "https://huggingface.co/"+repo:
        raise ValueError("Revisión inesperada")
    dest.mkdir(parents=True, exist_ok=True)
    files = spec["files"]
    if any(not (dest/f["path"]).resolve().is_relative_to(dest.resolve()) for f in files):
        raise ValueError("Ruta fuera del destino")
    if reuse is not None:
        import os
        if variant != "base":
            raise ValueError("La reutilización solo se admite desde fast hacia base")
        verify_files(reuse)
        fast = json.loads(manifest.with_name("fast-files.json").read_text(encoding="utf-8"))
        common = [r for r in files if r in fast["files"]]
        for record in common:
            p = dest/record["path"]
            if not p.exists():
                p.parent.mkdir(exist_ok=True, parents=True)
                os.link(reuse/record["path"],p)
    if allow_download:
        from huggingface_hub import snapshot_download
        size = sum(f["bytes"] for f in files if not (dest/f["path"]).is_file())
        if shutil.disk_usage(dest).free < size+2*1024**3:
            raise OSError("Espacio libre insuficiente")
        if size:
            snapshot_download(repo, revision=rev, local_dir=str(dest), token=False,
                          max_workers=1, allow_patterns=[entry["path"] for entry in files
                                                        if not (dest/entry["path"]).is_file()])
    records = {}
    for item in files:
        p = dest/item["path"]
        if p.stat().st_size != item["bytes"]:
            raise ValueError(f"Tamaño incorrecto en {item['path']}")
        with p.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if "sha256" in item:
            ok = sha == item["sha256"]
        else:
            # Para archivos pequeños el catálogo publica el identificador de objeto de Git.
            blob = f"blob {p.stat().st_size}\0".encode()+p.read_bytes()
            ok = hashlib.sha1(blob).hexdigest() == item["git_blob_sha1"]
        if not ok:
            raise ValueError(f"Huella incorrecta en {item['path']}")
        records[item["path"]] = sha
        print("OK", item["path"], flush=True)
    return dict(repo=repo, revision=rev, total_bytes=sum(f["bytes"] for f in files), sha256=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--record", type=Path)
    parser.add_argument("--variant", choices=("fast", "base"), default="fast")
    parser.add_argument("--reuse-fast", type=Path)
    args = parser.parse_args()
    t = time.perf_counter()
    data = verify_files(args.model, args.download, args.variant, args.reuse_fast)
    if args.record:
        args.record.write_text(json.dumps(data, indent=2)+"\n", encoding="utf8", newline="\n")
    print(len(data["sha256"]), "files", round(time.perf_counter()-t, 2), "s")
