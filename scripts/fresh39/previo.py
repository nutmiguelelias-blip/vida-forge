"""Control de identidad del programa con la edición anterior, sin datos de R39."""
from argparse import ArgumentParser
from pathlib import Path
import json
import numpy as np

from inputs_a import ROOT, read, sha, H, check, encoded, unique, SEEDS
from emisor import choices
from contraste import table
from scripts.window_input import measurement
from scripts.window_grade import checked_image


def check_case(old, destination):
    windows=ROOT / "results/windows"
    rounds=ROOT / "results/rounding-safe"
    limits=ROOT / "results/rounding-band"
    expected=read(windows/"outputs.json")["outputs"]
    first=read(rounds/"lock.json")["outputs"]
    second=read(limits/"lock.json")["outputs"]
    exam=old/"windows-G28"
    recon=old/"window-recon"
    meta=read(windows/"tables/evaluation.json")["scene_map"]
    check(sha(exam/"commitment.json")==sha(windows/"commitment.json"),"Compromiso anterior")
    check(sha(recon/"output-lock.json")==sha(windows/"outputs.json"),"Tramas previas")
    ledger={(r["id"],int(r["seed"]),r["stage"]):r for folder in (rounds,limits)
            for r in table(folder/"cases.csv") if r["method"]=="protected"}
    versions=("native","certified","projected","common","hybrid","balanced","forced","prudent","classic")
    rgb_matches={k:0 for k in versions}
    sse={k:0 for k in versions}
    cases=0
    compared=0
    for rid,labels in sorted(meta.items()):
        if labels["group"]=="synthetic":continue
        path=exam/"vault"/(rid+".npy")
        check(sha(path)==labels["reference"],"Referencia previa")
        x=np.load(path,allow_pickle=False)
        y=measurement(exam/"inbox",rid)
        for seed in SEEDS:
            p=checked_image(recon,expected,rid,seed,"protected","native")
            answers=choices(p,y)
            for k in versions:
                a=answers[k]
                if k in ("native","certified","projected","classic"):
                    branch=("classic","native") if k=="classic" else ("protected",k)
                    prev=checked_image(recon,expected,rid,seed,*branch)
                    check(np.array_equal(a,prev),"Discrepancia de control "+k)
                else:
                    label=f"{rid}-{seed}-protected"
                    regs=second if k in ("prudent","forced") else first
                    check(H(a.tobytes())==regs[label][k],"Corrección previa "+k)
                rgb_matches[k]+=1
                loss=int(((x.astype(int)-a)**2).sum(dtype=np.int64))
                sse[k]+=loss
                if k!="classic":
                    check(abs(float(ledger[(rid,seed,k)]["mse"])-loss/x.size)<1e-10,"Pérdida alterada")
                    compared+=1
            cases+=1
    check(cases==32 and all(n==32 for n in rgb_matches.values()),"Quedaron casos")
    pct=100*(1-sse["prudent"]/sse["certified"])
    previous=float(read(limits/"summary.json")["samples"]["photos"]["protected"]["paired"]["prudent-certified"]["pct"])
    check(abs(pct-previous)<1e-10,"No se reproduce la referencia")
    result=dict(known_photos=16,proposals=cases,matching_images=rgb_matches,compared_losses=compared,
                protected_sse=sse,old_pct=pct,old_reference=previous,
                worker=sha(Path(__file__).with_name("emisor.py")),unchanged=True)
    unique(destination,encoded(result))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--lab",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    check_case(a.lab,a.out)
