"""Primera receta digital del control P35. Solo versiones de desarrollo."""
from hashlib import sha256
from pathlib import Path
import csv
import json
import struct
import zlib

import numpy as np

from vida_forge.sequence import prediction,check
from vida_forge.wave import reply_bits,read_bits,H,render,components
from vida_forge.window_policy import named_seed
from scripts.seq_common import sources,training,context_id
from scripts.window_input import ROOT

FRAME=1792
K=16384*3


def encode(x,y,w):
    base=prediction(y,w)
    residual=(components(x)-components(base)) @ H.T/12
    for step in range(1,512):
        coeff=np.rint(residual/step).astype("<i2")
        packed=zlib.compress(coeff.tobytes(),9)
        if len(packed)+5<=FRAME:
            data=struct.pack(">BHH",1,step,len(packed))+packed
            data+=bytes(FRAME-len(data))
            flags=np.unpackbits(np.frombuffer(data,np.uint8)).astype(bool)
            noise=np.random.default_rng(named_seed("pilot-digital",context_id(y))).integers(-1,2,1024)
            tape=reply_bits(flags,noise)
            check(len(tape)==2048,"Tamaño")
            return tape,dict(step=step,compressed=len(packed),extra_bytes=len(tape),
                             entries=int(np.count_nonzero(coeff)))
    raise ArithmeticError("No cabe ni la tabla vacía")


def decode(data,y,w):
    check(len(data)==2048,"Tamaño de entrada")
    stream=np.packbits(read_bits(data)).tobytes()
    version,step,count=struct.unpack(">BHH",stream[:5])
    check(version==1 and 1<=step<=511 and 0<count<=FRAME-5 and not any(stream[5+count:]),"Cabecera")
    raw=zlib.decompressobj()
    payload=raw.decompress(stream[5:5+count],2*K+1)
    check(raw.eof and not raw.unused_data and len(payload)==2*K,"Tabla de posiciones")
    coeff=np.frombuffer(payload,dtype="<i2").astype(float)*step
    return render(prediction(y,w),coeff,y)


def pilot(folder):
    indices=np.arange(1<<14,dtype=np.int64)
    bits=((indices[:,None]>>np.arange(14))&1).astype(bool).ravel()
    for pulse in (-1,0,1):
        check(np.array_equal(bits,read_bits(reply_bits(bits,np.full(len(indices),pulse)))), "Canal")
    cases={}
    bank=training(folder)
    with (ROOT/"results/wave/exploratory/known.csv").open(encoding="utf8") as f:
        previous={r["id"]:r for r in csv.DictReader(f)}
    for rid,x,y in sources(folder,False):
        data,row=encode(x,y,bank.weights)
        z=decode(data,y,bank.weights)
        old=previous[rid]
        cases[rid]=dict(**row,sha256=sha256(data).hexdigest(),digital=float(((z.astype(int)-x)**2).mean()),
            **{k:int(old[k])/589824 for k in ("edge","ctxedge","prior","wave","classic","ideal")})
        print(rid,cases[rid]["step"],row["entries"],round(cases[rid]["digital"],5),
              round(cases[rid]["edge"],5),flush=True)
    means={k:float(np.mean([r[k] for r in cases.values()])) for k in ("edge","ctxedge","prior","digital","wave","classic","ideal")}
    change={k:100*(1-means["digital"]/v) for k,v in means.items() if k!="digital"}
    return dict(protocol="P35",development=True,worst_case_control=49152,zlib=zlib.ZLIB_RUNTIME_VERSION,
                by_image=cases,means=means,reduction_pct=change)


if __name__=="__main__":
    from argparse import ArgumentParser
    c=ArgumentParser(description=__doc__)
    c.add_argument("--training",type=Path,required=True)
    c.add_argument("--out",type=Path,required=True)
    p=c.parse_args()
    result=pilot(p.training)
    p.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result["means"],result["reduction_pct"])
