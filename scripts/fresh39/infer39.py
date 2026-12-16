"""Réplica del candidato protegido de G28. No se cargan los originales de la prueba."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import gc
import hashlib
import json
import os
import sys
import numpy as np
import psutil
import torch
from safetensors.torch import load_file

from scripts.window_input import (ROOT, SEEDS, PROMPT, condition, effective_seed, measurement, read, save, sha)
from scripts.window_condition import (fingerprint, protected_hook, predict_group, schedule, TAIL, START,
                                      SIDE, STEPS, GUIDANCE, safe_write)
from scripts.generate_base import delta_hook
from vida_forge.flux import MODELS
from vida_forge.stream import low_memory_pipeline
from vida_forge.head import assemble, decode, read_heads

FIT = "0c51a2fa745345cbc4d26e46225350847e285a34dfbf93be03dc26f04427bbd5"
TEXT = "11f29563fc3d05287b54bcf71b67d22932c92fbd4ca9e7cbca263441a2c7c38b"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for v in iter(lambda: f.read(4 * 2**20), b''):
            h.update(v)
    return h.hexdigest()


def model_check(base, heads, text):
    check(sha(heads/'fit.json') == FIT and sha(text) == TEXT, 'Ajuste o texto distinto')
    rec = read(ROOT/'data/base-files.json')
    check(rec['revision']==MODELS["base"][1] and (STEPS, START, TAIL, SIDE, GUIDANCE)==(50,44,6,256,4.),'Modelo fuera de protocolo')
    for item in rec['files']:
        f = item['path']
        if not f.startswith(('transformer/','vae/','scheduler/','model_index')):
            continue
        path = base/f
        check(path.stat().st_size==item['bytes'],f)
        if 'sha256' in item:
            check(digest(path)==item['sha256'],f)
        elif 'git_blob_sha1' in item:
            b = path.read_bytes()
            check(hashlib.sha1(f'blob {len(b)}'.encode()+bytes([0])+b).hexdigest()==item['git_blob_sha1'], f)
    return rec['revision']


@torch.inference_mode()
def trio(pipe, heads, embeds, inbox, pairs, folder, single=False):
    # Al conservar la dimensión de tres muestras, cada fila tiene la forma original.
    # Con single=True, se ejecuta la terna congelada, simple y protegida por cada lectura.
    ids_all, row, state0 = [], [], []
    device=torch.device('cuda')
    times=schedule(pipe,256,STEPS,device)
    scales=pipe.scheduler.sigmas[START:STEPS].to(device)
    check(len(pairs)==(1 if single else 3), 'Tamaño de lote no previsto')
    t0=perf_counter()
    torch.cuda.reset_peak_memory_stats()
    for rid,nominal in pairs:
        seed=effective_seed(rid,nominal)
        rgb=condition(measurement(inbox,rid))
        z,_=assemble(pipe.vae,np.asarray(rgb,np.float32)/255,[0.],seed)
        anchor=pipe._pack_latents(z)
        noise,ids=pipe.prepare_latents(1,pipe.transformer.config.in_channels//4,SIDE,SIDE,
                               torch.float32,device,torch.Generator(device='cpu').manual_seed(seed))
        check(anchor.shape==noise.shape==(1,256,128),'Forma latente inesperada')
        state0.append((1-scales[0])*anchor+scales[0]*noise)
        ids_all.append(ids)
        row.append(dict(id=rid,nominal=nominal,seed=seed,anchor_tensor=fingerprint(anchor),
                       noise=fingerprint(noise),input_hash=sha(inbox/(rid+'.sum'))))
    state=torch.cat(state0*3 if single else state0,0)
    ids=torch.cat(ids_all*3 if single else ids_all,0).contiguous()
    hook=delta_hook(heads) if single else protected_hook(heads['protected'])
    identity=dict(rows=row,single=single,fit=FIT,text=TEXT,model=MODELS['base'][1],
                  sigmas=scales.tolist(),times=times[START:].tolist(),input=fingerprint(state))
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/'step.json'
    history=[]
    if file.exists():
        rec=read(file)
        check(identity==rec['identity'] and digest(folder/rec['file'])==rec['sha256'],'Checkpoint distinto')
        state=load_file(folder/rec['file'])['state'].to(device)
        history=rec['history']
    pipe.scheduler.set_begin_index(START+len(history))
    setup=perf_counter()-t0
    for i in range(START+len(history),STEPS):
        t1=perf_counter()
        v=predict_group(pipe,hook,state,*embeds,ids,times[i],True)
        state=pipe.scheduler.step(v,times[i],state,return_dict=False)[0]
        check(torch.isfinite(state).all().item(),'Estado no finito')
        slot=folder/f"step-{i%2}.safetensors"
        safe_write(slot,{'state':state})
        history.append(dict(step=i,seconds=perf_counter()-t1,peak=torch.cuda.max_memory_allocated()))
        save(file,dict(identity=identity,file=slot.name,sha256=sha(slot),history=history))
        print('Paso',i+1-START,'de',TAIL,'segundos',round(history[-1]['seconds'],2),flush=True)
    t1=perf_counter()
    decoded=decode(pipe.vae,state)
    if single:
        decoded=decoded[2:3]
    images={}
    for entry, rgb in zip(row, decoded,strict=True):
        arr=np.rint(255*rgb).astype(np.uint8)
        key=entry['id']+'-'+str(entry['nominal'])
        target=folder/(key+'.npy')
        if not target.exists():
            tmp=target.with_suffix('.tmp')
            with tmp.open('wb') as f:np.save(f,arr,allow_pickle=False)
            tmp.replace(target)
        check(np.array_equal(arr,np.load(target,allow_pickle=False)),'No se repitió una salida')
        images[key]=dict(file=sha(target),rgb=hashlib.sha256(arr.tobytes()).hexdigest())
    report=dict(identity=identity,images=images,history=history,setup_s=setup,
                decode_s=perf_counter()-t1,peak=torch.cuda.max_memory_allocated(),
                reserved=torch.cuda.max_memory_reserved(),rss=psutil.Process().memory_info().rss)
    save(folder/'complete.json',report)
    return report


def run(a):
    inbox, out = a.inbox, a.out
    out.mkdir(parents=True,exist_ok=True)
    check(not (out/'complete.json').exists(),"Ya está cerrada la tanda")
    names=sorted(read(inbox/'index.json'))
    pairs=[(x,y) for x in names for y in SEEDS]
    if a.control:pairs=pairs[:3]
    width=1 if a.single else 3
    check(len(pairs)%width==0 and len(pairs)>0,'El plan necesita ternas completas')
    text=a.context/'text.safetensors'
    revision=model_check(a.base,a.heads,text)
    vec=load_file(text)
    embeddings=[vec[k].to("cuda").expand(3,-1,-1).contiguous() for k in ("text","empty")]
    heads={k:v.to("cuda") for k,v in read_heads(a.heads).items()}
    gc.collect()
    batches={}
    with low_memory_pipeline(a.base,variant="base") as pipe:
        for i in range(0,len(pairs),width):
            number=i//width
            f=out/f'b{number:04d}'
            if (f/'complete.json').is_file():
                rec=read(f/'complete.json')
                check([(v['id'],v['nominal']) for v in rec['identity']['rows']]==pairs[i:i+width],'Orden anterior')
                check(all(sha(f/(k+'.npy'))==data['file'] for k,data in rec['images'].items()),'Salida alterada')
            else:
                rec=trio(pipe,heads,embeddings,inbox,pairs[i:i+width],f,a.single)
            batches[f.name]=sha(f/'complete.json')
            print('Lote completo',number+1,'de',len(pairs)//width,flush=True)
            gc.collect()
    save(out/'complete.json',dict(revision=revision,fit=FIT,text=TEXT,pairs=len(pairs),batches=batches,
         nominal=SEEDS,script=sha(Path(__file__)),pytorch=torch.__version__,cuda=torch.version.cuda,
         device=torch.cuda.get_device_name(),index=sha(inbox/'index.json')))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for arg in ('base','heads','context','inbox','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--control',action='store_true')
    p.add_argument('--single',action='store_true')
    a=p.parse_args()
    if os.name=='nt':
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(.60)
    run(a)
