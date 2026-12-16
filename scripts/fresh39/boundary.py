"""Valida la frontera entre el custodio y el generador, sin abrir las reservas."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import re

from scripts.window_input import ROOT, measurement, SEEDS


def h(p):
    return sha256(p.read_bytes()).hexdigest()


def check(b,why):
    if not b:raise ValueError(why)


def load(p):
    return json.loads(p.read_bytes())


def inputs(root,registry,witness):
    check(h(registry)==witness,"Registro alterado")
    prereg=load(registry)
    for name,d in prereg["files"].items():
        folder=ROOT if "/" in name else Path(__file__).parent
        check(h(folder/name)==d,"Fuente alterada "+name)
    record=load(root/"fijado.json")
    inbox=root/"entrada"
    index=load(inbox/"index.json")
    check(record["program"]==prereg["files"]["custodian.py"],"Captura alterada")
    check(h(inbox/"index.json")==record["inbox_sha256"],"Compromiso de entrada distinto")
    check(set(x.name for x in inbox.iterdir())=={"index.json"}|{n+".sum" for n in index},"Material inesperado")
    check(record["n"]==record["authors"]==len(index)==144,"No están las fotos requeridas")
    check(len(record["by_group"])==12 and set(record["by_group"].values())=={12},"Estratos incorrectos")
    check(record["minimum_prior"]>9 and record["minimum_within"]>9 and record["prior"]==184,"Posible repetición")
    for name,d in index.items():
        check(re.fullmatch(r"[0-9a-f]{24}",name),"Identificador incorrecto")
        check(h(inbox/(name+'.sum'))==d and (inbox/(name+'.sum')).stat().st_size==61440,"Lectura incorrecta")
        y=measurement(inbox,name)
        check(y.shape==(128,128,3) and y.min()>=-1 and y.max()<=1021,"Medición inválida")
    return dict(index=record["inbox_sha256"],registration=witness,study=h(root/"fijado.json"),
                images=len(index),seeds_total=len(index)*len(SEEDS),trios=len(index)*len(SEEDS)//3,
                cost=len(index)*61440,previous_record=prereg["baseline"])


if __name__=="__main__":
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("--root",type=Path,required=True)
    c.add_argument("--registry",type=Path,required=True)
    c.add_argument("--witness",required=True)
    args=c.parse_args()
    print(json.dumps(inputs(args.root,args.registry,args.witness), indent=2))
