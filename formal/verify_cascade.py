"""Verifica el suplemento de estabilidad en Lean 4.36.0 sin cambiar los tres módulos previos."""
from pathlib import Path
from argparse import ArgumentParser
from hashlib import sha256
from tempfile import TemporaryDirectory
import json
import os
import shutil
import re

from verify_rounding import ROOT, ALLOWED, BASE, PARTS, KERNELS, run, negative


def verify(lean, extended, control=False, pair=False):
    binary = shutil.which(lean)
    if not binary:
        raise RuntimeError("Se requiere Lean 4.36.0")
    exe=Path(binary).resolve()
    previous=(ROOT/"rounding-axioms.txt").read_text(encoding="utf8")
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        env={**os.environ,"LEAN_PATH":temp,"LEAN_NUM_THREADS":"1"}
        version=run([exe,"--version"],folder,env).strip()
        if "4.36.0" not in version:
            raise ValueError("Versión distinta del ensayo")
        print(version,flush=True)
        names=[]
        modules={**PARTS,"SafeCascade":16}
        if pair:
            modules["RelativePair"]=15
        for part,size in modules.items():
            path=ROOT/(part+".lean")
            raw=path.read_bytes().replace(b"\r\n",b"\n")
            digest=sha256(raw).hexdigest()
            if part in PARTS and digest not in previous:
                raise ValueError("Cambió un archivo de la prueba anterior")
            text=raw.decode("utf8")
            if re.search(r"\b(sorry|admit|native_decide|implemented_by|unsafe|axiom)\b",text):
                raise ValueError("Se debe revisar "+part)
            namespace = "Vida.SafeRound.Pair." if part=="RelativePair" else "Vida.SafeRound."
            wanted=[namespace+n for n in re.findall(r"(?m)^theorem (\w+)",text)]
            if len(wanted)!=size:
                raise ValueError("Número de resultados imprevisto")
            (folder/path.name).write_bytes(raw)
            log=run([exe,"-j1","-o",part+".olean",path.name],folder,env)
            if "warning:" in log or "sorryAx" in log:
                raise ValueError(log)
            found=re.findall(r"'(Vida\.SafeRound\.(?:Pair\.)?\w+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])",log)
            if [n for n,_ in found]!=wanted or any(a and set(a.split(", ")) - set(ALLOWED) for _,a in found):
                raise ValueError("Axiomas no admitidos o incompletos")
            print(path.name,digest,flush=True)
            if part in ("SafeCascade","RelativePair"):
                print(log,end="",flush=True)
            names.extend(wanted)
        if len(set(names))!=sum(modules.values()):raise ValueError("Recuento erróneo")
        print("40 prior + 16 additional public theorems checked" + (" + 15 paired and example results" if pair else ""),flush=True)
        if not extended and not control:return
        prefix=Path(run([exe,"--print-prefix"],folder,env).strip())/"bin"
        suffix=".exe" if os.name=="nt" else ""
        src=folder/"verified.ndjson"
        with src.open("xb") as out:
            run([prefix/("leanexport"+suffix),"SafeCascade",*(["RelativePair"] if pair else []),"--",*names,*ALLOWED,*BASE],
                folder,env,stdout=out)
        print("Export",len(names),sha256(src.read_bytes()).hexdigest(),flush=True)
        cfg=folder/"options.json"
        options=dict(export_file_path=str(src),use_stdin=False,permitted_axioms=list(ALLOWED),
                     unpermitted_axiom_hard_error=True,num_threads=1,
                     nat_extension=True,string_extension=True)
        cfg.write_text(json.dumps(options),encoding="utf8")
        for kernel,args in KERNELS.items():
            target=cfg if kernel=="nanoda_bin" else src
            output=run([prefix/(kernel+suffix),*args,target],folder,env)
            if re.search(r"(?i)\b(sorryAx|panic|rejected|error)\b",output):
                raise RuntimeError(kernel+" emitió una incidencia")
            print(kernel,"OK",flush=True)
        if control:
            negative(prefix,KERNELS,options,src,names,env,suffix)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("lean",nargs="?",default="lean")
    p.add_argument("--kernels",action="store_true")
    p.add_argument("--negative",action="store_true",help="Control con la misma sustitución de prueba que en R38")
    p.add_argument("--pair",action="store_true",help="Incluir los límites relativos de los dos candidatos")
    a=p.parse_args()
    verify(a.lean,a.kernels,a.negative,a.pair)
