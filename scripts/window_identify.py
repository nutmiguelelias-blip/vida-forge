"""Reutiliza la ficha pública solo si los dos adaptadores reentrenados son idénticos."""
from argparse import ArgumentParser
from pathlib import Path
import shutil

from scripts.window_input import ROOT, sha, read, save


def identify(source,target,*,reference=ROOT/"results/head/fit.json"):
    base=read(reference)
    local=read(source/"fit.json")
    previous=read(ROOT/"results/head/generation.json")["params"]["fit_digest"]
    if sha(reference)!=previous:
        raise ValueError("El registro público no corresponde al experimento registrado")
    if source.resolve()==target.resolve() or target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Usa una carpeta nueva fuera del repositorio")
    for key in ("times","train_key","scenes","prompt","feature_hashes"):
        if local[key]!=base[key]:
            raise ValueError("El ajuste o sus entradas cambiaron. Registra una réplica independiente")
    for k in ("plain","protected"):
        name=k+".safetensors"
        file=source/name
        if sha(file)!=base["variants"][k]["sha256"] or sha(file)!=local["variants"][k]["sha256"]:
            raise ValueError("El modelo local tiene otros pesos. No se puede usar la identidad original")
        for param in ("rank","parameters","coefficient","seed","steps"):
            if local["variants"][k][param]!=base["variants"][k][param]:
                raise ValueError("La receta de entrenamiento difiere")
    target.mkdir(exist_ok=False,parents=True)
    for variant in ("plain","protected"):
        p=variant+".safetensors"
        shutil.copyfile(source/p,target/p)
        if sha(target/p)!=base["variants"][variant]["sha256"]:
            raise ValueError("Fallo de copia de los pesos")
    # El ID público incluye cronometraje. Se atribuye ese archivo al ensayo publicado.
    # La copia de la corrida local mantiene la duración y el resto de su registro real.
    shutil.copyfile(reference,target/"fit.json")
    shutil.copyfile(source/"fit.json",target/"local-training.json")
    save(target/"provenance.json",dict(public_manifest=previous,local_manifest=sha(target/"local-training.json"),
         note="fit.json identifies the published weights. Use local-training.json for local run timings."))
    return previous


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--trained",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    print("Identidad de los dos adaptadores",identify(args.trained,args.out))
