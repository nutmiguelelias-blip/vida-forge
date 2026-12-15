"""Cierre de las reconstrucciones sin leer ningún original del examen."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import (SEEDS, read, save, sha, queue, measurement, load_png)
from scripts.window_queries import (ASK, METHODS, STAGES, LOCAL, K, SIZE, check, check_record,
                                    check_questions, query_name)
from vida_forge.window_policy import fixed_clip, constrain, unpack, apply_reply
from vida_forge.window_robust import certify
from vida_forge.window_round import EXTRA


def load_reply(requests,replies,question,packets):
    filename=question.removesuffix(".mask")+".reply"
    p=replies/filename
    data=p.read_bytes()
    check(sha256(data).hexdigest()==packets[filename],"La respuesta cambió")
    check(len(data)==(K*81+7)//8,"Longitud del segundo canal no válida")
    mask=unpack((requests/question).read_bytes(),(SIZE,SIZE),1).astype(bool)
    check(int(mask.sum())==K,"Número de consultas incorrecto")
    return mask,data


def _save(path,arr):
    temp=path.with_suffix(".new")
    with temp.open("wb") as f:
        np.save(f,arr,allow_pickle=False)
    temp.replace(path)
    return sha(path)


def corrections(p,y):
    quantized=constrain(p,y)
    safe,_,_=certify(p,quantized,y)
    return dict(native=p,clip=fixed_clip(p,y),continuous=constrain(p,y,integer=False),
                projected=quantized,certified=safe)


def scene_files(name,rounding):
    for seed in SEEDS:
        for method in METHODS:
            for stage in STAGES:
                yield f"{name}/{seed}/{method}-{stage}.npy"
    if rounding:
        for method in EXTRA:
            for stage in ("native","projected"):
                yield f"{name}/{SEEDS[0]}/{method}-{stage}.npy"


def resolve(inbox,inputs,requests,replies,dest,expected):
    requests_lock=check_questions(inbox,requests,expected)
    reply_path=replies/"reply-lock.json"
    reply_lock=read(reply_path)
    check(reply_lock["requests"]==expected,"El envío no coincide con las preguntas")
    packets=reply_lock["packets"]
    check(set(packets)=={name.removesuffix(".mask")+".reply" for name in requests_lock["masks"]},
          "No hay una y solo una respuesta por pregunta")
    receipt=sha(reply_path)
    target=dest/"output-lock.json"
    check(not target.exists(),"El cierre de predicciones ya existe")
    dest.mkdir(exist_ok=True,parents=True)
    records={}
    times={}
    names=queue(inbox)
    for i,name in enumerate(names):
        scene=dest/name
        record=scene/"checks.json"
        keys=set(scene_files(name,requests_lock["rounding"]))
        if record.exists():
            prior=read(record)
            check(prior["receipts"]==receipt and set(prior["files"])==keys,"Se mezclaron envíos")
            check_record(dest,prior["files"])
            records.update(prior["files"])
            times[name]=prior["timings"]
            continue
        y=measurement(inbox,name)
        output={}
        elapsed={}
        for seed in SEEDS:
            source=inputs/name/str(seed)
            item=requests_lock["records"][name][str(seed)]
            check_record(source,item["logs"])
            directory=scene/str(seed)
            directory.mkdir(exist_ok=True,parents=True)
            costs={}
            for method in METHODS:
                check(sha(source/(method+".png"))==item["outputs"][method],"Imagen nativa cambiada")
                p=load_png(source,method)
                start=perf_counter()
                results=corrections(p,y)
                local_seconds=perf_counter()-start
                check(tuple(results)==LOCAL,"Control local ausente")
                costs[method]={"local":local_seconds}
                for policy in ASK:
                    t=perf_counter()
                    question=query_name(name,method,policy)
                    mask,data=load_reply(requests,replies,question,packets)
                    # Todas las políticas parten de la misma imagen proyectada.
                    # Ninguna corrección parte de las respuestas de otra política.
                    before=results["projected"]
                    after=apply_reply(before,y,mask,data)
                    outside=np.repeat(np.repeat(~mask,2,axis=0),2,axis=1)
                    check(np.array_equal(before[outside],after[outside]),"Cambio fuera de máscara")
                    results[policy]=after
                    costs[method][policy]=perf_counter()-t
                for stage,arr in results.items():
                    file=directory/f"{method}-{stage}.npy"
                    output[file.relative_to(dest).as_posix()]=_save(file,arr)
            if requests_lock["rounding"] and seed==SEEDS[0]:
                for method in EXTRA:
                    check(sha(source/"rounding"/(method+".png"))==item["extra"][method],
                          "Cambió un control adicional")
                    p=load_png(source/"rounding",method)
                    for stage,arr in (("native",p),("projected",constrain(p,y))):
                        file=directory/f"{method}-{stage}.npy"
                        output[file.relative_to(dest).as_posix()]=_save(file,arr)
            elapsed[str(seed)]=costs
        check(set(output)==keys,"Resultado incompleto")
        save(record,dict(receipts=receipt,files=output,timings=elapsed))
        records.update(output)
        times[name]=elapsed
        print("Respuestas",i+1,"/",len(names),flush=True)
    check(sha(reply_path)==receipt,"Registro modificado durante la reconstrucción")
    check_questions(inbox,requests,expected)
    save(dest/"costs.json",times)
    save(target,dict(receipts=receipt,requests=expected,outputs=records,
                     rounding=requests_lock["rounding"],inbox=sha(inbox/"index.json")))
    print(len(records),"imágenes. SHA-256",sha(target))


if __name__=="__main__":
    p=ArgumentParser()
    for k in ("inbox","inputs","requests","replies","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lock",required=True)
    a=p.parse_args()
    resolve(a.inbox,a.inputs,a.requests,a.replies,a.out,a.lock)
