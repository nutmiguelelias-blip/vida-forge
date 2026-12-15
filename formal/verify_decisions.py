"""Comprobación secuencial de los certificados de decisión en Lean Core."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess
import sys
import os
import re

ROOT=Path(__file__).resolve().parent
MODULES={"CertifiedChange":5,"CutWitness":5,"AskLargest":3,"SmallChannel":6,"Mask16":9}


def check(lean):
    version=subprocess.check_output([lean,"--version"],text=True).strip()
    if "4.36.0" not in version:
        raise RuntimeError("Se requiere Lean 4.36.0")
    print(version)
    with TemporaryDirectory() as temp:
        d=Path(temp)
        env={**os.environ,"LEAN_PATH":str(d)}
        for mod,n in MODULES.items():
            name=mod+".lean"
            content=(ROOT/name).read_bytes().replace(b"\r\n",b"\n")
            (d/name).write_bytes(content)
            print(name,sha256(content).hexdigest(),flush=True)
            command=[lean,"-j1",name]
            if mod=="CertifiedChange":
                command.extend(["-o",mod+".olean"])
            proc=subprocess.run(command,cwd=d,env=env,capture_output=True,encoding="utf-8")
            out=proc.stdout+proc.stderr
            print(out,end="",flush=True)
            if (proc.returncode or "sorryAx" in out or "warning:" in out
                    or out.count("depends on axioms:")!=n):
                raise RuntimeError("Comprobación incompleta de "+mod)
            for axioms in re.findall(r"depends on axioms: \[([^]]+)\]",out):
                if set(axioms.split(", ")) - {"propext","Classical.choice","Quot.sound"}:
                    raise RuntimeError("Dependencias adicionales")


if __name__=="__main__":
    check(sys.argv[1] if len(sys.argv)>1 else "lean")
