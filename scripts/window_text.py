"""Selección de dibujos y calificación G28. No se entrega al modelo una clave de bits."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.window_input import ROOT, CONTRACT, BASE, load_png, read, save, sha, write_png
from scripts.window_integrity import verify_text, verify_cohort
from vida_forge.window_chart import BOXES, layout, overlay
from vida_forge.window_policy import named_seed

TAGS=(*BASE[:3],"fast","tiny")
SEEDS=tuple(CONTRACT["text_seed"])
FILES=("data/window-generation.json","data/window-reconstruction.json",
       "scripts/window_text.py","scripts/window_integrity.py","scripts/window_input.py",
       "vida_forge/window_chart.py","vida_forge/window_read.py","vida_forge/window_registration.py",
       "vida_forge/typography.py","vida_forge/window_policy.py","scripts/window_stats.py")


def _files():
    return {k:sha(ROOT/k) for k in FILES}


def _regions():
    shape=(256,256)
    mask=np.zeros(shape,bool)
    for name,(x0,y0,x1,y1) in BOXES.items():
        if name!="matrix":
            mask[y0:y1,x0:x1]=True
    # Solo geometría y palabra especificadas. Se excluye la matriz completa.
    ink=layout(0)[0][mask].mean(axis=1)
    return mask,ink-ink.mean()


def similarity(rgb,mask,target):
    """Correlación con la plantilla, sin OCR, recuento espectral o bits de matriz."""
    x=rgb[mask].mean(axis=1)
    x=x-x.mean()
    denominator=np.sqrt(np.sum(x*x)*np.sum(target*target))
    return float((x*target).sum()/denominator) if denominator else -1.


def choose(values):
    # Dos grupos consecutivos de tres. El índice menor rompe los empates.
    if len(values)!=6 or not np.isfinite(values).all():
        raise ValueError("Se esperan seis correlaciones finitas")
    return [i+int(np.argmax(values[i:i+3])) for i in (0,3)]


def lock(folder,target):
    if (target/"selection.json").exists():
        raise FileExistsError("La selección ya está registrada")
    records={}
    folders=[folder/str(seed) for seed in SEEDS]
    for seed,d in zip(SEEDS,folders):
        hashes=verify_text(d,seed)
        records[str(seed)]=dict(outputs=hashes,logs={n:sha(d/n) for n in
                              ("fast.json","generation.json","tiny.json")})
    verify_cohort([],folders)
    text_digests={}
    prompt=read(ROOT/"data/window-generation.json")["prompt"]
    for tag in ("fast","base"):
        f=folder/(tag+"-text")
        data=read(f/"text.json")
        h=sha(f/"text.safetensors")
        if data["prompt"]!=prompt or h!=data["sha256"]:
            raise ValueError("La representación del texto fue alterada")
        text_digests[tag]=h
    if text_digests["base"]!=text_digests["fast"]:
        raise ValueError("Difieren las representaciones de texto de Klein")
    mask,values=_regions()
    scores={}
    for tag in TAGS:
        start=perf_counter()
        proxy=[similarity(load_png(d,tag),mask,values) for d in folders]
        scores[tag]=dict(correlation=proxy,picked=[SEEDS[i] for i in choose(proxy)],
                         seconds=perf_counter()-start)
    path=target/"selection.json"
    save(path,dict(files=_files(),seeds=list(SEEDS),records=records,
                   selection=scores,embeddings=text_digests))
    print("Selección cerrada",sha(path))


def _cost(folder,seed):
    d=folder/str(seed)
    base,fast,tiny=[read(d/n) for n in ("generation.json","fast.json","tiny.json")]
    return dict(seed=seed,shared_base_s=sum(r["seconds"] for r in base["history"]),
        peak_base_bytes=max([base["peak_cuda_bytes"]]+[r["peak_cuda_bytes"] for r in base["history"]]),
        fast_s=fast["seconds"],peak_fast_bytes=fast["peak_cuda_bytes"],
        tiny_s=tiny["seconds"],peak_tiny_bytes=tiny["peak_cuda_bytes"],
        base_joint_steps=sum(1 for r in base["history"] if r["joint_cfg"]))


def grade(folder,target,expected,languages):
    from scripts.window_stats import interval
    from vida_forge.window_read import GATES, inspect, reader
    from vida_forge.window_registration import find_star, symmetry

    path=target/"selection.json"
    if not expected or sha(path)!=expected:
        raise ValueError("Se exige la huella anterior a la calificación")
    pred=read(path)
    if pred["files"]!=_files() or pred["seeds"]!=list(SEEDS):
        raise ValueError("El protocolo cambió después de la selección")
    for seed in SEEDS:
        item=pred["records"][str(seed)]
        d=folder/str(seed)
        if item["outputs"]!=verify_text(d,seed) or any(sha(d/k)!=v for k,v in item["logs"].items()):
            raise ValueError("Resultados cambiados tras la selección")
    verify_cohort([],[folder/str(s) for s in SEEDS])
    rows=[]
    fields=(*GATES,"all_five","readable72","cross","cer","aligned_star","grid_checked","periodic")
    with reader(languages) as ocr:
        for tag in TAGS:
            for seed in SEEDS:
                raw=load_png(folder/str(seed),tag)
                overlay_seed=named_seed("overlay",str(seed))
                begin=perf_counter()
                patch,mask=overlay(raw,overlay_seed)
                elapsed=perf_counter()-begin
                assert not np.any(patch[~mask]!=raw[~mask])
                for mode,arr in (("native",raw),("overlay",patch)):
                    result=inspect(arr,ocr)
                    diag=result["details"]
                    alignment=find_star(arr)
                    symmetry_test=symmetry(arr)
                    scores=dict(**result["gates"],all_five=result["all_five"],
                                readable72=diag["radial"]["ok"],cross=diag["cross"]["ok"],
                                cer=diag["word"]["cer"],aligned_star=alignment["ok"],
                                grid_checked=symmetry_test["ok"],
                                periodic=diag["matrix"]["status"]=="periodic")
                    change=np.any(raw!=arr,axis=-1)
                    if mode=="overlay":
                        target_dir=target/"patch"/str(seed)
                        target_dir.mkdir(parents=True,exist_ok=True)
                        digest=write_png(target_dir,tag,arr)
                    else:
                        digest=pred["records"][str(seed)]["outputs"][tag]
                    rows.append(dict(model=tag,seed=seed,mode=mode,
                         picked=seed in pred["selection"][tag]["picked"],scores=scores,
                         details=diag,symmetry=symmetry_test,alignment=alignment,sha256=digest,
                         changed=int(change.sum()),changes_outside=int(change[~mask].sum()),
                         allowed_pixels=int(mask.sum()) if mode=="overlay" else 0,
                         patch_seed=overlay_seed if mode=="overlay" else None,
                         patch_seconds=elapsed if mode=="overlay" else 0.))
    summary={}
    groups=["text"]*len(SEEDS)
    def group(method,mode):
        return [r for r in rows if r["model"]==method and r["mode"]==mode]
    def metric(rr,field):
        return np.array([r["scores"][field] for r in rr],float)
    def aggregate(rr):
        return dict(n=len(rr),means={k:float(metric(rr,k).mean()) for k in fields},
                    matrix_status=dict(Counter(r["details"]["matrix"]["status"] for r in rr)))
    for tag in TAGS:
        before=group(tag,"native")
        after=group(tag,"overlay")
        summary[tag]=dict(native=aggregate(before),overlay=aggregate(after),
            selected=aggregate([r for r in before if r["picked"]]),
            sets=[[SEEDS[j] for j in range(i,i+3)] for i in (0,3)],
            selected_vs_first={f:float(metric([r for r in before if r["picked"]],f).mean()
                                  -metric(before[::3],f).mean()) for f in fields},
            overlay_minus_native={f:interval(metric(after,f)-metric(before,f),groups) for f in fields})
        if tag in ("plain","protected"):
            summary[tag]["native_minus_frozen"]={f:interval(metric(before,f)-metric(group("frozen","native"),f),groups)
                                                   for f in fields}
    spread=[]
    for tag in TAGS:
        for mode in ("native","overlay"):
            source=folder if mode=="native" else target/"patch"
            xs=[load_png(source/str(s),tag).astype(float) for s in SEEDS]
            for a,b in combinations(range(len(xs)),2):
                dif=np.abs(xs[a]-xs[b])
                spread.append(dict(model=tag,mode=mode,a=SEEDS[a],b=SEEDS[b],
                                   mae=float(dif.mean()),matrix_mae=float(dif[16:112,16:112].mean())))
    results=dict(lock=expected,rows=rows,summary=summary,spread=spread,
                 costs=[_cost(folder,s) for s in SEEDS],
                 embedding_seconds={k:read(folder/(k+"-text")/"text.json")["seconds"] for k in ("fast","base")})
    dest=target/"text-report.json"
    save(dest,results)
    print("Gen",len(rows),"rows",sha(dest))


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("command",choices=("lock","grade"))
    for key in ("inputs","out"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--lock")
    parser.add_argument("--languages",type=Path)
    a=parser.parse_args()
    if a.command=="lock":
        lock(a.inputs,a.out)
    else:
        grade(a.inputs,a.out,a.lock,a.languages)
