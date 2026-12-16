"""Reconstruir la prueba de las dos lecturas en Lean Core, sin tocar los originales."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import os
import re
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "conexiones"
NAMES = ["casos", "separa", "cantidad", "minimo36", "grupo",
         "cinco_en_22_bytes", "lineal", "niveles_y_archivo"]


def check(lean, *, band=False):
    file = "DualBand.lean" if band else "JointArchive.lean"
    names = ["sin_colision","huecos","acota","identidad","empaque",
             "identidad_corta","empaque_corto","triangular","tres","gira",
             "tres_lados","bajar_uno"] if band else NAMES
    namespace = "BandaDoble" if band else "Archivo"
    version = subprocess.check_output([lean, "--version"], text=True).strip()
    print(version)
    if "4.36.0" not in version:
        raise RuntimeError("Se comprobó con Lean 4.36.0.")
    modules = json.loads((SOURCE/"verified.json").read_text(encoding="utf8"))["modules"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        env = {**os.environ,"LEAN_PATH":str(work)}
        for name, digest in modules.items():
            if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name):
                raise ValueError("Nombre de dependencia no válido.")
            base = ROOT if name == "MeasuredBlock" else SOURCE
            raw = (base/(name+".lean")).read_bytes().replace(b"\r\n",b"\n")
            if sha256(raw).hexdigest() != digest:
                raise ValueError("Ha cambiado la dependencia "+name)
            (work/(name+".lean")).write_bytes(raw)
            subprocess.run([lean,"-j1","-o",name+".olean",name+".lean"],
                           env=env,cwd=work,check=True,stdout=subprocess.DEVNULL)
        raw = (ROOT/file).read_bytes().replace(b"\r\n",b"\n")
        print(file,sha256(raw).hexdigest(),flush=True)
        (work/file).write_bytes(raw)
        proc = subprocess.run([lean,"-j1",file],cwd=work,env=env,
                              encoding="utf8",capture_output=True)
        out = proc.stdout+proc.stderr
        print(out,end="")
        if proc.returncode or "warning:" in out or "sorryAx" in out:
            raise RuntimeError("Falló la verificación.")
        deps = re.findall(rf"'Vida\.{namespace}\.(\w+)' depends on axioms: \[([^\]]*)\]",out)
        if [name for name,_ in deps] != names:
            raise RuntimeError("No figuran todos los resultados esperados.")
        for _, axioms in deps:
            if set(axioms.split(", ")) - {"propext", "Classical.choice", "Quot.sound"}:
                raise RuntimeError("La prueba requiere axiomas adicionales.")


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("lean", nargs="?", default="lean")
    parser.add_argument("--band", action="store_true", help="Comprobar el lema de la banda.")
    args = parser.parse_args()
    check(args.lean,band=args.band)
