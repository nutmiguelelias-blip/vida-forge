"""Repetición exploratoria independiente por créditos, con dos millones de sorteos."""
from collections import defaultdict
import csv
import json
import unicodedata
from pathlib import Path
from argparse import ArgumentParser
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SEED = 541807
BATCHES = 20
GROUP_SIZE = 100_000


def sample():
    # Este control extrae identificadores individuales en lugar de frecuencias multinomiales.
    meta=json.loads((ROOT/"data/wave-commons.json").read_text(encoding="utf8"))
    authors={r["id"]: "".join(c for c in unicodedata.normalize("NFC", r["author"].casefold())
                             if c.isalnum()) for r in meta["items"]}
    buckets=defaultdict(list)
    with (ROOT/"results/digital/photos.csv").open(encoding="utf8",newline="") as f:
        for row in csv.DictReader(f):
            if row["used"]=="True":
                buckets[authors[row["id"]]].append([float(row[k]) for k in ("edge","wave","full")])
    if sorted(map(len,buckets.values()))!=[1]*46+[2]*17:
        raise ValueError("Se esperaba la muestra completa de 63 créditos y 80 fotos.")
    values=np.array([np.sum(group,axis=0) for group in buckets.values()])
    generator=np.random.default_rng(SEED)
    parts=[]
    for _ in range(BATCHES*GROUP_SIZE//2000):
        idx=generator.integers(len(values),size=(2000,len(values)),dtype=np.int16)
        summed=values[idx].sum(axis=1)
        parts.append(100*(summed[:,0:1]-summed[:,1:])/summed[:,0:1])
    ratios=np.concatenate(parts,axis=0)
    batches=np.percentile(ratios.reshape(BATCHES,GROUP_SIZE,2),2.5,axis=1)
    results={}
    for j,name in enumerate(("wave_vs_edge","full_vs_edge")):
        ci=np.percentile(ratios[:,j],[2.5,97.5])
        results[name]=dict(low=float(ci[0]),high=float(ci[1]),
            lower_by_batch=batches[:,j].tolist(),
            mc_se_lower=float(np.std(batches[:,j],ddof=1)/BATCHES**.5))
    return dict(scope="exploratory author cluster check, after original exam and 100k sensitivity",
                seed=SEED,draws=BATCHES*GROUP_SIZE,credits=len(buckets),batch=GROUP_SIZE,results=results)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    report=sample()
    if a.out:
        with a.out.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for k,v in report["results"].items():
        print(k, v["low"], v["high"], "MC SE",v["mc_se_lower"])
