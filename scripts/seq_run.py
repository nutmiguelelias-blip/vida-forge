"""G33. Intercambio con el emisor y lectura independiente de sus respuestas."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from scripts.window_input import ROOT, measurement, queue, read, save, sha
from scripts.rate_run import calibration, destination, spec
from scripts.rate_transfer import fixed_mask
from scripts.seq_common import (ALL, HISTORY, POLICIES, check, play, training)
from vida_forge import rates as rr
from vida_forge.sequence import PAID, PER_WORD
from vida_forge.small_channel import repeated
from vida_forge.window_policy import apply_reply, constrain, pack, unpack

GROUPS = {"basket":4, "mineral":4, "bowl":4, "quilt":4, "teapot":4}
FILES = ("data/sequence-sources.json","results/sequence/prediction.md",
         "results/sequence/validation.json","scripts/seq_common.py","scripts/seq_exam.py",
         "scripts/seq_sensor.py","scripts/seq_run.py","scripts/seq_score.py",
         "scripts/seq_validation.py","scripts/fetch_data.py","scripts/rate_transfer.py",
         "scripts/small_report.py","vida_forge/sequence.py","vida_forge/sequence_wire.py",
         "docs/SEQUENCE.md")
DIALOGUES = tuple(x for x in POLICIES if x not in ("prior","plain_prior"))
PAYLOADS = (*DIALOGUES,"return","edge",*HISTORY)


def fingerprint():
    return {**spec(), **{k:sha(ROOT/k) for k in FILES}}


def amount(k):
    if k=="edge":
        return rr.budget("fixed",10)["bytes_extra"]
    if k in HISTORY:
        return rr.budget(k,1)["bytes_extra"]
    if k=="return":
        return (PAID*PER_WORD*34+7)//8
    if k=="paid":
        return PAID*2
    return 2048


def budget(label):
    """Retorno, dirección, respuesta y relleno se expresan por separado."""
    k = label.removeprefix("ctx_")
    if k=="edge" or k in HISTORY or k in ("mean","prior","plain_prior"):
        kind, b = (("fixed",10) if k=="edge" else
                   (k,1) if k in HISTORY else ("none",0))
        z = rr.budget(kind,b)
        return dict(start=z["initial_bits"], forward=z["payload_bits"],
                    reverse=0, alignment=z["alignment_bits"], extra_bytes=z["bytes_extra"],
                    total_bytes=z["wire_bytes"], limit=z["reserved_bits"], spare=z["unused_bits"])
    paid = k=="paid"
    out = 16*PAID if paid else 16384
    reverse = 34*PER_WORD*PAID if paid else 0
    align = (-reverse)%8
    extra = (out+reverse+align)//8
    return dict(start=rr.TOT,forward=out,reverse=reverse,alignment=align,extra_bytes=extra,
                total_bytes=rr.TOT//8+extra,limit=16384,spare=16384-out-reverse)


def build_bank(folder):
    bank = training(folder)
    check(bank.weights.tolist()==read(ROOT/"results/sequence/validation.json")["weights"],
          "Los coeficientes de desarrollo han cambiado")
    return bank


def machine():
    import scipy
    import PIL
    return dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
                pillow=PIL.__version__)


def snapshot(result):
    rgb,stats,v = result
    return dict(rgb=sha256(rgb.tobytes()).hexdigest(),stats=stats,
                scatter=sha256(v.astype("<f8").tobytes()).hexdigest())


def send(exam, folder, school, commitment):
    # La vía inversa e hipótesis se construyen antes de recibir cada tanda.
    from scripts.window_exam import verify_exam
    from scripts.seq_sensor import sender
    stop = destination(folder,"messages.json")
    check(sha(exam/"commitment.json")==commitment, "Examen incorrecto")
    verify_exam(exam)
    frozen = fingerprint()
    check(read(exam/"commitment.json")["files"]==frozen, "Cambió el protocolo")
    start = perf_counter()
    bank = build_bank(school)
    times = dict(training=perf_counter()-start)
    record = {}
    for i,rid in enumerate(queue(exam/"inbox")):
        t = perf_counter()
        sub = folder/rid
        sub.mkdir(exist_ok=True)
        y = measurement(exam/"inbox",rid)
        x = np.load(exam/"vault"/(rid+".npy"),allow_pickle=False)
        proposals, data, logs, elapsed = play(bank,y,oracle=sender(x,y))
        # Los controles de G32 no usan la selección de las preguntas anteriores.
        t0 = perf_counter()
        alphabet = rr.Sender(x,calibration())
        for f in HISTORY:
            data[f] = alphabet.encode(f,1,rid)
        mask = fixed_mask(y,rid)
        aux = unpack((exam/"vault"/(rid+".aux")).read_bytes(),(*rr.SHAPE,3),27)
        data["edge"] = pack(mask,1)+pack(aux[mask],27)
        elapsed["controls"] = perf_counter()-t0
        check(set(data)==set(PAYLOADS) and set(logs)==set(DIALOGUES), "Transcripción incompleta")
        files = {}
        for k, raw in data.items():
            check(len(raw)==amount(k), "Coste de emisión distinto")
            path = sub/(k+".bin")
            path.write_bytes(raw)
            files[k] = sha(path)
        paths = {k:snapshot(v) for k,v in proposals.items()}
        record[rid] = dict(messages=files,requests=logs,expected=paths)
        times[rid] = dict(elapsed=perf_counter()-t,detail=elapsed)
        print(i+1,"/ 20 · emisión guardada",flush=True)
    check(frozen==fingerprint(), "Cambió el código")
    save(folder/"costs.json",dict(runtime=machine(),times=times,wall=perf_counter()-start))
    save(stop,dict(protocol="G33",source=commitment,inbox=sha(exam/"inbox/index.json"),
                   files=frozen,scenes=record))
    print(20*len(PAYLOADS),"archivos · SHA-256",sha(stop),flush=True)


def check_send(inbox, folder, receipt):
    check(sha(folder/"messages.json")==receipt, "Cambió el registro del diálogo")
    meta = read(folder/"messages.json")
    check(meta["protocol"]=="G33" and meta["files"]==fingerprint()
          and meta["inbox"]==sha(inbox/"index.json")
          and set(meta["scenes"])==set(queue(inbox)), "Otro estudio o versión")
    for rid,item in meta["scenes"].items():
        check(set(item["messages"])==set(PAYLOADS) and set(item["requests"])==set(DIALOGUES)
              and set(item["expected"])==set(POLICIES), "Registro incompleto")
        for name,digest in item["messages"].items():
            file = folder/rid/(name+".bin")
            check(file.stat().st_size==amount(name) and sha(file)==digest, "Respuesta alterada")
    return meta


def controls(y, rid, packet, prior):
    base = constrain(repeated(y),y)
    raw = packet("edge")
    mask = unpack(raw[:rr.N//8],rr.SHAPE,1).astype(bool)
    check(np.array_equal(mask,fixed_mask(y,rid)),"Máscara de bordes distinta")
    reply = raw[rr.N//8:]
    answers = {"mean":base,"edge":apply_reply(base,y,mask,reply),
               "ctx_edge":apply_reply(prior,y,mask,reply)}
    order = calibration()
    for f in HISTORY:
        msg = packet(f)
        answers[f] = rr.receive(y,msg,f,1,order)
        if f!="ideal":
            answers["ctx_"+f] = rr.receive(y,msg,f,1,order,prior)
    return answers


def receive(inbox, messages, dest, school, receipt):
    """Este proceso no recibe las rutas del examen reservado ni el sensor."""
    start = perf_counter()
    stop = destination(dest,"predictions.json")
    meta = check_send(inbox,messages,receipt)
    t = perf_counter()
    bank = build_bank(school)
    times = dict(training=perf_counter()-t)
    results, variance, trace = {}, {}, {}
    for i,rid in enumerate(queue(inbox)):
        t = perf_counter()
        (dest/rid).mkdir(exist_ok=True)
        y = measurement(inbox,rid)
        def packet(name):
            return (messages/rid/(name+".bin")).read_bytes()
        proposals, _, logs, elapsed = play(bank,y,packet=packet)
        # Estas comprobaciones se hacen una vez terminada toda la reconstrucción.
        check(logs==meta["scenes"][rid]["requests"] and
              {k:snapshot(v) for k,v in proposals.items()}==meta["scenes"][rid]["expected"],
              "La reproducción independiente cambió la pregunta o la estimación")
        t0 = perf_counter()
        answers = controls(y,rid,packet,proposals["prior"][0])
        elapsed["controls"] = perf_counter()-t0
        trace[rid] = {}
        for k,(x,stat,var) in proposals.items():
            trace[rid][k] = stat
            answers[k] = x
            name = rid+"/"+k+"-variance.npy"
            np.save(dest/name,var.astype("<f8"),allow_pickle=False)
            variance[name] = sha(dest/name)
        check(set(answers)==set(ALL), "Salida incompleta")
        for k,x in answers.items():
            name = rid+"/"+k+".npy"
            np.save(dest/name,x,allow_pickle=False)
            results[name] = sha(dest/name)
        times[rid] = dict(elapsed=perf_counter()-t,detail=elapsed)
        print(i+1,"/ 20 · diálogo reproducido",flush=True)
    check_send(inbox,messages,receipt)
    save(dest/"costs.json",dict(runtime=machine(),times=times,wall=perf_counter()-start))
    save(stop,dict(protocol="G33",receipt=receipt,source=meta["source"],files=fingerprint(),
                   predictions=results,variance=variance,trace=trace))
    print(len(results),"predicciones y",len(variance),"mapas · SHA-256",sha(stop),flush=True)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="stage",required=True)
    for mode in ("send","receive"):
        c = sub.add_parser(mode)
        for k in ("training","messages","exam" if mode=="send" else "inbox"):
            c.add_argument("--"+k,type=Path,required=True)
        if mode=="send":
            c.add_argument("--commitment",required=True)
        else:
            c.add_argument("--receipt",required=True)
            c.add_argument("--out",type=Path,required=True)
    a = cli.parse_args()
    if a.stage=="send":
        send(a.exam,a.messages,a.training,a.commitment)
    else:
        receive(a.inbox,a.messages,a.out,a.training,a.receipt)
