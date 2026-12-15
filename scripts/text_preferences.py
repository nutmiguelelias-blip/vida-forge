"""Genera una prueba privada A/B de las dos ramas nativas de G28."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets
import shutil

from scripts.blind_review import build
from scripts.window_input import ROOT,read,sha


def prepare(source,report,out):
    lock=read(report/"selection.json")
    record=read(report/"text-report.json")
    if out.exists() or out.resolve().is_relative_to(ROOT) or out.resolve().is_relative_to(source.resolve()):
        raise ValueError("Se necesita un destino privado nuevo y externo")
    if record["lock"]!=sha(report/"selection.json") or len(lock["seeds"])!=6:
        raise ValueError("Faltan cierres")
    seed=int.from_bytes(secrets.token_bytes(32),"big")
    with TemporaryDirectory() as temp:
        directory=Path(temp)
        folders=[directory/"one",directory/"two"]
        for folder,model in zip(folders,("frozen","protected"),strict=True):
            folder.mkdir()
            for i,key in enumerate(lock["seeds"]):
                f=source/str(key)/(model+".png")
                if sha(f)!=lock["records"][str(key)]["outputs"][model]:
                    raise ValueError("La imagen no concuerda con la predicción cerrada")
                shutil.copyfile(f,folder/(str(i+1)+".png"))
        build(*folders,out,seed)
    (out/"order.private.txt").write_text(
        "1 = frozen\n2 = protected\n"+str(lock["seeds"])+"\n"+str(seed)+"\n",encoding="utf8")
    print("Formulario preparado para seis pares. No contiene votos.")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","report","out"):
        cli.add_argument("--"+k,type=Path,required=True)
    prepare(**vars(cli.parse_args()))
