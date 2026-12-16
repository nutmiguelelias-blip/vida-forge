"""Reproducir el certificado por regiones, la criba NumPy y el control en Node."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess

from review import dual_regions
from review import dual_sieve, dual_span

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT/"results"/"census"/"weights.json"


def require(cond, what):
    if not cond:
        raise ValueError(what)


def ambiguity(weights, diff):
    """Construir dos bloques legales que llegarían a la misma pareja de lecturas."""
    require(len(weights)==len(diff)==4 and all(type(v) is int for v in weights+diff),
            "Cuatro pesos y cuatro diferencias enteras.")
    first = [max(x,0) for x in diff]
    second = [max(-x,0) for x in diff]
    require(max(first+second)<=255 and first!=second,"Diferencia imposible.")
    def read(x):
        return [sum(x), sum(k*v for k,v in zip(weights,x))]
    a,b = read(first),read(second)
    shared = [(x+y)//2 for x,y in zip(a,b)]
    for r in (a,b):
        require(all(abs(u-v)<=1 for u,v in zip(r,shared)),"No es una colisión.")
    return dict(first=first,second=second,clean=[a,b],common=shared)


def audit(*, full=False, node=False):
    saved = json.loads(FILE.read_text(encoding="utf8"))
    require(dual_regions.certify()==saved["regions"],"Regiones diferentes.")
    require(dual_sieve.bands()==saved["bands"],"Cuentas de puntos diferentes.")
    require(saved["pairs"]==sum(q-5 for q in range(387,3535)),"Pares interiores.")
    require(saved["offsets"]==len(dual_sieve.CASES)==78,"Desplazamientos.")
    require(saved["candidates"]==saved["pairs"]*78,"Número de candidatas.")
    example = ambiguity(saved["negative"],saved["difference"])
    require(example["common"]==saved["common"],"Ejemplo incorrecto.")
    weights = []
    for item in saved["last"]:
        w = item["weights"]
        require(w==sorted(w) and w[-1]<=443522 and w[0]>=3,"Pesos fuera de la caja.")
        ambiguity(w,item["difference"])
        weights.append(w)
    require(len(set(map(tuple,weights)))==len(weights)==saved["after"][1],"Repetición.")
    range_sieve = saved["range_sieve"]
    require(dual_regions.certify_range()==saved["range_geometry"],"Geometría del rango.")
    require(range_sieve["remaining"]==[saved["positive"]],"Revisar máscara de rango mínimo.")
    require(sum(saved["positive"])==446979 and max(saved["positive"])==443523,
            "Objetivos de la máscara incorrectos.")
    if full:
        fresh = dual_sieve.scan()
        require(all(saved[k]==v for k,v in fresh.items()),"Criba distinta.")
        require(fresh["after"][-1]==0,"No se ha demostrado la exclusión.")
        require(dual_span.search()==range_sieve,"Resultado de rango diferente.")
    if node:
        out = subprocess.check_output(["node",str(ROOT/"review"/"dual_check.js")],text=True)
        aux = json.loads(out)
        for k in ("pairs","candidates","after"):
            require(aux[k]==saved[k],"Cifra de Node distinta.")
        require(aux["last"]==weights and aux["after"][-1]==0,"Lista de Node diferente.")
        span = subprocess.check_output(["node",str(ROOT/"review"/"dual_span.js")],text=True)
        require(json.loads(span)==range_sieve,"Segunda verificación del rango diferente.")
    return dict(regions=len(saved["regions"]),witnesses=len(weights),
                range_regions=len(saved["range_geometry"]),linear_levels=255*sum(saved["positive"])+3,
                replay_numpy=full,replay_node=node,example=example)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="Rehacer toda la criba de NumPy.")
    parser.add_argument("--node",action="store_true",help="Rehacer el cálculo modular en Node.")
    args=parser.parse_args()
    print(json.dumps(audit(full=args.full,node=args.node),indent=2))
