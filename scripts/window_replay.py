"""Recalcular la comparación por parejas con las tablas, sin pesos ni imágenes."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from scripts.window_compare import run, write_csv
from scripts.window_input import read, sha, ROOT


def repeat(source,target):
    if target.resolve().is_relative_to(ROOT):
        raise ValueError("Guarda el nuevo análisis fuera del repositorio")
    target.mkdir(parents=True,exist_ok=False)
    report=read(source/"evaluation.json")
    summary=read(source/"summary.json")
    rows=[]
    for group in ("gb82","bowl","seashell","synthetic"):
        with (source/("rows-"+group+".csv")).open(encoding="utf8",newline="") as stream:
            section=list(csv.DictReader(stream))
        if any(row["group"]!=group for row in section):
            raise ValueError("Fila asignada al grupo equivocado")
        rows.extend(section)
    rows.sort(key=lambda row:row["id"])
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        write_csv(folder/"rows.csv",rows)
        for name in ("costs.csv","evaluation.json"):
            shutil.copyfile(source/name,folder/name)
        if sha(folder/"rows.csv")!=report["rows"]:
            raise ValueError("Las filas reconstruidas no coinciden con el informe")
        run(folder,target)
    new=read(target/"summary.json")
    # Las bibliotecas BLAS pueden diferir en las últimas cifras decimales.
    import numpy as np
    for name in ("means.csv","paired.csv"):
        def table(folder):
            with (folder/name).open(encoding="utf8",newline="") as f:
                return list(csv.DictReader(f))
        a,b=table(source),table(target)
        if len(a)!=len(b):
            raise ValueError("Número de filas distinto")
        for row,repeated in zip(a,b):
            if row.keys()!=repeated.keys():
                raise ValueError("Columnas diferentes")
            for k,x in row.items():
                y=repeated[k]
                if x!=y:
                    if not np.isclose(float(x),float(y),rtol=1e-9,atol=1e-9):
                        raise ValueError("Una cifra difiere más de lo esperado")
    exact=all(summary[k]==new[k] for k in ("scores_sha256","deltas_sha256"))
    print("Mismas filas de entrada y cifras compatibles. Tablas idénticas en bytes",exact)
    return exact


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    repeat(a.source,a.out)
