"""Auditar la reducción a las dos cajas finitas con Lean Core 4.36.0."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import subprocess

ROOT = Path(__file__).resolve().parent
MODULES = ("DualBand","BandTools","BandRegions","BandMaximum","BandSum","BandCertificate")


def run(lean):
    version = subprocess.check_output([lean,"--version"],text=True).strip()
    print(version,flush=True)
    if "4.36.0" not in version:
        raise RuntimeError("Versión de Lean distinta de la utilizada en este estudio.")
    base = ROOT/"conexiones"
    deps = json.loads((base/"verified.json").read_text(encoding="utf8"))["modules"]
    expected = []
    with TemporaryDirectory() as d:
        dst = Path(d)
        env = {**os.environ,"LEAN_PATH":d}
        for module in (*deps,*MODULES):
            if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",module):
                raise ValueError(module)
            name = module+".lean"
            folder = ROOT if module in MODULES or module=="MeasuredBlock" else base
            raw = (folder/name).read_bytes().replace(b"\r\n",b"\n")
            fingerprint = sha256(raw).hexdigest()
            if module in deps and fingerprint!=deps[module]:
                raise ValueError("Dependencia alterada "+name)
            if module in MODULES:
                print(name,fingerprint,flush=True)
                expected += re.findall(r"(?m)^theorem (\w+)",raw.decode())
            (dst/name).write_bytes(raw)
            proc = subprocess.run([lean,"-j1","-o",module+".olean",name],cwd=dst,
                                  env=env,capture_output=True,encoding="utf8")
            log = proc.stdout+proc.stderr
            if proc.returncode or "warning:" in log or "sorryAx" in log:
                print(log)
                raise RuntimeError("No se pudo verificar "+name)
        print(log,end="")
        reported = re.findall(r"'Vida\.BandaDoble\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])",log)
        if [key for key,_ in reported]!=expected or len(expected)!=47 or len(set(expected))!=47:
            raise ValueError("Faltan resultados de la auditoría.")
        for key,axioms in reported:
            if axioms and set(axioms.split(", ")) - {"propext","Classical.choice","Quot.sound"}:
                raise ValueError("Axiomas adicionales en "+key)
    print("47 declaraciones comprobadas. Las dos cribas permanecen como hipótesis explícitas.")


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("lean",nargs="?",default="lean")
    run(p.parse_args().lean)
