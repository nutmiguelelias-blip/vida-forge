"""Q39. Cotejo por terceros de lectura, semilla, latentes y matrices ya conocidas."""
from pathlib import Path
import numpy as np
from scripts.window_input import ROOT,read,sha,save,SEEDS
import json,sys
d=Path(sys.argv[1])
old=Path('window-recon')
truth=read(ROOT/'results/windows/outputs.json')['outputs']
assert sha(old/'output-lock.json')==sha(ROOT/'results/windows/outputs.json')
control=sorted(read(Path("windows-G28/inbox/index.json")))
seq=[(k,s) for k in control for s in SEEDS][:3]
trace=read(d/'complete.json')
rows=[]
for name,sig in trace['batches'].items():
 rec=read(d/name/'complete.json')
 assert sha(d/name/'complete.json')==sig
 for r in rec['identity']['rows']:
  k,t=r['id'],r['nominal']
  path=d/name/f"{k}-{t}.npy"
  archive=f"{k}/{t}/protected-native.npy"
  assert truth[archive]==sha(old/archive)
  x=np.load(old/archive,allow_pickle=False)
  y=np.load(path,allow_pickle=False)
  assert x.dtype==y.dtype==np.uint8 and x.shape==y.shape==(256,256,3)
  prior=read(Path("window-out")/k/str(t)/"base.json")["params"]
  match={a:prior[a]==r[a] for a in ('anchor_tensor','noise','seed','input_hash')}
  match.update({a:prior[a]==rec['identity'][a] for a in ['text','times','sigmas']})
  match['adapter']=prior['fit_digest']==trace['fit']
  diff=abs(x.astype(int)-y)
  rows.append(dict(id=k,seed=t,matching=match,changed=int((diff>0).sum()),maximum=int(diff.max()),
                   previous=sha(old/archive),repeated=sha(path),peak=rec['peak'],
                   seconds=sum(a["seconds"] for a in rec['history'])))
assert seq==[(r['id'],r['seed']) for r in rows]
res=dict(status=all(all(r["matching"].values()) and r['changed']==0 for r in rows),
             peak=max(r['peak'] for r in rows),rows=rows)
save(d.parent/(d.name+"-check.json"),res)
print(res['status'],res['peak'])
for r in rows:print(r['changed'],r['maximum'],r['matching'],r['seconds'])
