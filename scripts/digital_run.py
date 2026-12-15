"""G35. Control digital adicional, aislado del examen de conteos."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import features

from scripts.wave_run import (ROOT,read,save,sha,check,seal,key_rgb,catalog,registry,y_only,
                              Protocol,learn,source,fingerprint,outside,check_item,write_item,
                              machine,blocks)
from scripts.digital_validation import KINDS,transmit,receive

SPEC=("scripts/digital_run.py","scripts/digital_score.py","scripts/digital_validation.py",
      "scripts/digital_pilot.py","vida_forge/digital.py","vida_forge/codec_baselines.py",
      "review/digital_decode.py","docs/DIGITAL-TEST.md","results/digital/prediction.md")


def fixed():
    return {**fingerprint(),**{k:sha(ROOT/k) for k in SPEC}}


def check_closed(path,signature,stage):
    check(sha(path)==signature,"Cierre del control diferente")
    doc=read(path)
    check(doc["stage"]==stage and doc["protocol"]=="G35" and doc["files"]==fixed()
          and set(doc["items"])==set(p["id"] for p in catalog()),"Reglas distintas")
    return doc


def run(training,messages,lock,*,exam=None,inbox=None,out=None):
    encoding=exam is not None
    suffix=".bin" if encoding else ".npy"
    action="emit" if encoding else "decode"
    start=perf_counter()
    if encoding:
        original=registry(exam,lock)
        root=messages
        inbox=exam/"inbox"
        origin=lock
    else:
        ref=check_closed(messages/"messages.json",lock,"emit")
        check(ref["inbox"]==sha(inbox/"index.json"),"Buzón de otra muestra")
        root=out
        origin=ref["source"]
    outside(root)
    stop=root/("messages.json" if encoding else "outputs.json")
    check(not stop.exists(),"Estudio cerrado")
    program=fixed()
    _,cal=learn(training)
    catalog_seconds=perf_counter()-start
    state,elapsed={},{}
    for i,record in enumerate(catalog()):
        rid=record["id"]
        directory=root/rid
        directory.mkdir(exist_ok=True)
        path=directory/"checkpoint.json"
        ticket=seal((program,action,rid,lock))
        if path.exists():
            log=read(path)
            check(log["ticket"]==ticket,"Cambio de condición al reanudar")
            check_item(root,rid,log["item"],suffix)
            state[rid],elapsed[rid]=log["item"],log["timing"]
            print(action,i+1,"verificado",flush=True)
            continue
        t=perf_counter()
        y=y_only(inbox,rid)
        common=Protocol(y,cal)
        times=dict(context_s=perf_counter()-t)
        if encoding:
            x,_=source(exam,rid,original)
        else:
            check_item(messages,rid,ref["items"][rid],".bin")
        files,hashes={},{}
        for k in KINDS:
            trial=perf_counter()
            if encoding:
                raw,stats=transmit(x,common,cal,rid,k)
                check(len(raw)==2048,"Coste incorrecto")
                files[k]=raw
                times[k]=dict(proposal=stats)
            else:
                raw=(messages/rid/(k+".bin")).read_bytes()
                times[k]={}
            # La copia del emisor se coteja después de la recepción independiente.
            answer=receive(raw,common,cal,k,verify_direct=not encoding)
            check(np.max(abs(blocks(answer).astype(int).sum(-1)-y))<=1,"Suma incompatible")
            if not encoding:
                files[k]=answer
            hashes[k]=key_rgb(answer)
            times[k]["seconds"]=perf_counter()-trial
        expected=seal(hashes)
        if not encoding:
            check(ref["items"][rid]["expected"]==expected,"Discrepancia entre codificador y lector")
        state[rid]=dict(hashes=write_item(root,rid,files,suffix),expected=expected)
        elapsed[rid]=dict(total=perf_counter()-t,details=times)
        save(path,dict(ticket=ticket,item=state[rid],timing=elapsed[rid]))
        print(action,i+1,"/ 80",round(elapsed[rid]["total"],2),"s",flush=True)
    for rid,v in state.items():
        check_item(root,rid,v,suffix)
    check(program==fixed(),"Intervención durante el ensayo")
    save(root/"costs.json",dict(runtime=machine(),codecs={k:features.version(k) for k in
          ("jpg","libjpeg_turbo","webp")},training=catalog_seconds,elapsed=elapsed,
          last_session=perf_counter()-start))
    save(stop,dict(protocol="G35",files=program,stage=action,lock=lock,source=origin,
                   inbox=sha(inbox/"index.json"),items=state))
    print(action,len(state)*len(KINDS),"SHA-256",sha(stop),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="stage",required=True)
    for mode,fields in (("emit",("exam","messages","training")),
                        ("decode",("inbox","messages","out","training"))):
        cmd=sub.add_parser(mode)
        cmd.add_argument("--lock",required=True)
        for key in fields:
            cmd.add_argument("--"+key,type=Path,required=True)
    a=vars(cli.parse_args())
    a.pop("stage")
    run(**a)
