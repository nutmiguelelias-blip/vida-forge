"""Paquete fotográfico local de 256 × 256 y precio fijo. No accede a la red."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os

# El ajuste compartido debe reproducir los mismos productos matriciales.
for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"

import numpy as np
from PIL import Image,ImageOps

from scripts.wave_run import learn,ROOT
from scripts.rate_transfer import fixed_mask
from vida_forge.digital import sender,decode,loss
from vida_forge.sequence import check
from vida_forge.wave import Protocol
from vida_forge.windows import blocks
from vida_forge.window_policy import SENSOR,pack,unpack,constrain
from vida_forge.small_channel import repeated
from review.digital_decode import direct

INITIAL=61440
EXTRA=2048
TOTAL=INITIAL+EXTRA


def prepare(photo):
    if photo is None:
        from vida_forge.window_chart import layout
        return layout(604681)[0]
    with Image.open(photo,formats=["JPEG","PNG","WEBP"]) as original:
        check(original.width*original.height<=50_000_000,"La imagen es demasiado grande")
        check(getattr(original,"n_frames",1)==1,"Selecciona una foto fija")
        source=ImageOps.exif_transpose(original).convert("RGBA")
        canvas=Image.new("RGB",source.size,"white")
        canvas.paste(source,mask=source.getchannel("A"))
        return np.asarray(ImageOps.fit(canvas,(256,256),Image.Resampling.LANCZOS)).copy()


def to_bytes(x,cal,noise_seed=870341):
    check(x.shape==(256,256,3) and x.dtype==np.uint8,"Se espera RGB8 de 256 × 256")
    y=SENSOR.primary(blocks(x))
    y=y+np.random.default_rng(noise_seed).integers(-1,2,y.shape)
    initial=pack(y+1,10)
    packet,info=sender(x,Protocol(y,cal),str(noise_seed))
    check(len(initial)==INITIAL and len(packet)==EXTRA,"Coste distinto del declarado")
    return initial+packet,info


def from_bytes(blob,cal):
    """No hay ruta para leer el original en esta función."""
    check(len(blob)==TOTAL,"El paquete debe ocupar 63 488 bytes")
    y=unpack(blob[:INITIAL],(128,128,3),10)-1
    check(y.max()<=1021 and y.min()>=-1,"La suma está fuera de rango")
    proto=Protocol(y,cal)
    z=decode(blob[INITIAL:],proto)
    check(np.array_equal(z,direct(blob[INITIAL:],proto)),"El lector alternativo obtuvo otro RGB")
    check(np.max(abs(blocks(z).astype(int).sum(-1)-y))<=1,"Se perdió una primera lectura")
    return z,proto


def write_png(out,x):
    with out.open("xb") as file:
        Image.fromarray(x).save(file,format="PNG")


def describe(x,z,proto,blob,info,seed):
    mask=fixed_mask(proto.y,str(seed)).repeat(2,0).repeat(2,1)[:,:,None]
    m=constrain(repeated(proto.y),proto.y)
    edge=np.where(mask,x,m)
    e=loss(x,edge)
    final=loss(x,z)
    a=blocks(z).astype(int)-blocks(x)
    return dict(scope="Local 256x256 centre crop. Whole RGB pixels are not guaranteed.",
                shape=list(z.shape),initial_bytes=INITIAL,additional_bytes=EXTRA,
                wire_bytes=TOTAL,raw_rgb_bytes=x.size,bits_per_pixel=8*TOTAL/(256**2),
                edge_extra_bytes=18633,edge_mse=e/x.size,prior_mse=loss(x,proto.base)/x.size,
                final_mse=final/x.size,exact_quads=int((a==0).all((2,3)).sum()),
                reduction_vs_edge_pct=100*(e-final)/e if e else None,
                seed=seed,packet_sha256=sha256(blob).hexdigest(),
                rgb_sha256=sha256(z.tobytes()).hexdigest(),record=info),edge


def folder(p):
    check(not p.resolve().is_relative_to(ROOT),"Guarda los resultados fuera del repositorio")
    if p.exists():
        raise FileExistsError("Elige una salida nueva para conservar el trabajo anterior")


def main():
    cli=ArgumentParser(description=__doc__)
    parsers=cli.add_subparsers(dest="operation",required=True)
    for cmd in ("encode","decode","demo"):
        q=parsers.add_parser(cmd)
        q.add_argument("--training",required=True,type=Path)
        q.add_argument("--out",required=True,type=Path)
        if cmd=="decode":
            q.add_argument("--packet",type=Path,required=True)
            q.add_argument("--sha256")
        else:
            q.add_argument("--image",type=Path,required=cmd=="encode")
            q.add_argument("--seed",type=int,default=870341)
    args=cli.parse_args()
    folder(args.out)
    _,cal=learn(args.training)
    if args.operation=="decode":
        check(args.packet.stat().st_size==TOTAL,"Tamaño incorrecto")
        data=args.packet.read_bytes()
        if args.sha256:
            check(sha256(data).hexdigest()==args.sha256.lower(),"La huella completa no coincide")
        pixels,_=from_bytes(data,cal)
        args.out.parent.mkdir(exist_ok=True,parents=True)
        write_png(args.out,pixels)
        print("Imagen recuperada · SHA-256 de RGB",sha256(pixels.tobytes()).hexdigest())
    else:
        x=prepare(args.image)
        blob,info=to_bytes(x,cal,args.seed)
        z,context=from_bytes(blob,cal)
        report,edge=describe(x,z,context,blob,info,args.seed)
        if args.operation=="demo":
            args.out.mkdir(parents=True,exist_ok=False)
            path=args.out/"imagen.vfg"
            for filename,out in (("original",x),("contexto",context.base),
                                  ("bordes",edge),("recibida",z)):
                write_png(args.out/(filename+".png"),out)
            (args.out/"informe.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        else:
            args.out.parent.mkdir(exist_ok=True,parents=True)
            path=args.out
        with path.open("xb") as target:
            target.write(blob)
        print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
