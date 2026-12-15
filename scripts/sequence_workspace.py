"""Regenerar la calibración de G33 fuera de Git sin publicar parámetros de ajuste."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile

from scripts.seq_common import training
from scripts.window_input import ROOT, read, sha

SHEET = "results/sequence/validation.json"
CONTROL = ROOT/"results/sequence/commitment.json"
SUPPLEMENT = ROOT/"results/sequence/rounding/lock.json"


def original_table(folder):
    doc=read(ROOT/SHEET)
    if "weights" in doc:
        raise ValueError("Usa la versión pública que solo contiene huellas")
    fitted=training(folder).weights.astype("<i8")
    if sha256(fitted.tobytes()).hexdigest()!=doc.pop("weights_sha256_le_i64"):
        raise ValueError("Los siete originales no reprodujeron la calibración numérica")
    doc["weights"]=fitted.tolist()
    data=(json.dumps(doc,indent=2)+"\n").encode("utf8")
    if sha256(data).hexdigest()!=read(CONTROL)["files"][SHEET]:
        raise ValueError("La tabla reconstruida no coincide con el registro inicial")
    return data


def rebuild(folder, output):
    target=output.resolve()
    if target.is_relative_to(ROOT) or target.exists():
        raise ValueError("Usa un directorio nuevo de trabajo fuera del repositorio")
    if any((x/".git").exists() for x in target.parents):
        raise ValueError("La carpeta de trabajo no debe estar en otro repositorio")
    body=original_table(folder)
    expected=read(SUPPLEMENT)["files"]
    if not read(CONTROL)["files"].items()<=expected.items():
        raise ValueError("Los dos periodos del estudio no coinciden")
    names=set(expected)
    for part in ("vida_forge","scripts","review"):
        names.update(str(f.relative_to(ROOT).as_posix()) for f in (ROOT/part).glob("*.py"))
    names.update((str(CONTROL.relative_to(ROOT).as_posix()), str(SUPPLEMENT.relative_to(ROOT).as_posix())))
    for name in sorted(names):
        f=ROOT/name
        dest=target/name
        if not f.resolve().is_relative_to(ROOT) or not dest.resolve().is_relative_to(target):
            raise ValueError("Ruta externa")
        dest.parent.mkdir(exist_ok=True,parents=True)
        if name==SHEET:
            dest.write_bytes(body)
        else:
            copyfile(f,dest)
        if name in expected and sha(dest)!=expected[name]:
            raise ValueError("Huella distinta "+name)
    (target/".gitignore").write_text("*\n",encoding="utf8")
    print("Archivos fijados y cotejados",len(expected))
    print("Tabla regenerada SHA-256",sha(target/SHEET))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--training",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    rebuild(a.training,a.out)
