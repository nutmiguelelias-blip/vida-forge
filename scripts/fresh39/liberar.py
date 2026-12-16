"""Preparar una copia divulgable. Nunca incorpora imágenes ni llaves de la reserva."""
from pathlib import Path
from argparse import ArgumentParser
import json
import re
from inputs_a import unique, read, sha, check, ROOT
from comprobar import verify
from resumen import table

PUBLIC=ROOT/"results/fresh39"
PREVIOUS=("commitment.json","sample.json","reference-check.json","decisions.json","readers.json",
          "closed.json","native.json","rank.json","emitted.json","sealed.json","small-domains.json","example-seven.json")
FROM_WORK={
    "insumos/entrada-A/claves.json":"aliases.json",
    "insumos/entrega-C/costes.json":"guard.json",
    "cifras/metrics.csv":"metrics.csv",
    "cifras/decomposition.csv":"decomposition.csv",
    "cifras/cascade.csv":"cascade.csv",
    "cifras/tabla.csv":"anonymous.csv",
    "cifras/audit.json":"audit.json",
    "cifras/bounds.json":"bounds.json",
    "resultados/summary.json":"summary.json",
    "resultados/sources.json":"sources.json",
    "resultados/other.json":"other.json",
    "resultados/photos.csv":"photos.csv"
}


def prepare(root,dest):
    check(not dest.resolve().is_relative_to(ROOT),"Primero verificar en una carpeta separada")
    originals={PUBLIC/name:name for name in PREVIOUS}
    originals.update({root/file:name for file,name in FROM_WORK.items()})
    for f,name in originals.items():
        raw=f.read_bytes()
        check(len(raw)<4_960_000 and name.endswith((".csv",".json")),"Archivo no autorizado")
        check(b"\r" not in raw, "Se requieren finales de línea reproducibles")
        check(not re.search(rb"(?i)@(?:gmail|hotmail|outlook|protonmail)\.com|[a-z]:[\\/]users|[a-z]:[\\/]vf-cajas|[a-z]:[\\/]documents|127\.0\.0\.1|-----BEGIN |sk-ant-|hf_[a-zA-Z0-9]{17,}|bearer [a-z0-9]{10}",raw),
              "Dato sensible en "+name)
        if name.endswith(".csv"):
            check(all(not value.lstrip().startswith(("=","+","@")) for row in table(f) for value in row.values()),
                  "Celda insegura")
        elif name.endswith(".json"):
            read(f)
        unique(dest/name,raw)
    record=read(dest/"sealed.json")["hashes"]
    for k,file in dict(native="native.json",choices="closed.json",estimates="emitted.json",
                       secondary="guard.json",bounds="bounds.json",rank="rank.json").items():
        check(record[k]==sha(dest/file), "Registro previo roto "+k)
    result=verify(dest,ROOT/"results")
    result["scope"]="Public sources and tables. No source photo, training weight, noise pad or private account is included."
    result["external_reader"]=read(dest/"other.json")["agreement"]
    check(result["external_reader"] is True,"Cálculos no coincidentes")
    unique(dest/"recalculation.json",(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
    report=dict(images=result["photos"],rows=result["measured_rows"],resamples=result["paired_draws"])
    print(json.dumps(report,indent=2))
    print("Integridad confirmada",len(originals)+1,"archivos")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--dest",type=Path,required=True)
    a=p.parse_args()
    prepare(a.root,a.dest)
