"""Control cromático del coste de dirección de G35. No usa fotografías reservadas."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path

import numpy as np
from scripts.chroma_pairs import originals,AXES
from scripts.wave_run import learn,Protocol,save,fixed_mask
from scripts.digital_validation import receive,transmit
from vida_forge.digital import loss
from vida_forge.windows import image
from vida_forge.window_policy import constrain
from vida_forge.small_channel import repeated


def control(data,out):
    _,cal=learn(data)
    n=16384
    tests={}
    for j,axis in enumerate(AXES):
        rid=("red_green","red_blue","green_blue")[j]
        x=image(originals(axis)[np.arange(n)%6].reshape(128,128,3,4).astype(np.uint8))
        noise=np.asarray(list(product((-1,0,1),repeat=3)),int)
        y=480+noise[np.arange(n)%len(noise)].reshape(128,128,3)
        shared=Protocol(y,cal)
        data,meta=transmit(x,shared,cal,rid,"full")
        z=receive(data,Protocol(y,cal),cal,"full")
        mask=fixed_mask(y,rid).repeat(2,0).repeat(2,1)[:,:,None]
        edge=np.where(mask,x,constrain(repeated(y),y))
        e0=loss(edge,x)
        proposed=loss(z,x)
        tests[rid]=dict(**meta,mse=proposed/x.size,edge=e0/x.size,
                        gain=100*(e0-proposed)/e0,prior=loss(shared.base,x)/x.size)
        print(rid,tests[rid],flush=True)
    save(out,dict(scope="artificial known color rotations",cases=tests))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--training",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    control(a.training,a.out)
