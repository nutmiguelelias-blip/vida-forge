"""G35. JPEG y WebP sobre las diferencias de brillo, con precio de trama completo."""
from io import BytesIO
import struct
import zlib

import numpy as np
from PIL import Image

from .digital import RAW, BODY, channel, loss, read_bits,check, named_seed,constrain

SCALES=(.5,1.,2.,4.)
FORMATS=("JPEG","WEBP")


def render(file,fmt,scale,proto):
    with Image.open(BytesIO(file),formats=[fmt]) as p:
        check(p.size==(256,256),"Medida inesperada")
        residual=(np.asarray(p.convert("L"),dtype=float)-128)/scale
    return constrain(np.clip(proto.base+residual[...,None],0,255),proto.y)


def sender(x,proto,rid,codec):
    """Se prueban todas las calidades declaradas, con medición RGB de cada archivo admisible."""
    fmt=codec.upper()
    check(fmt in FORMATS,"Códec no admitido")
    choices=range(1,101) if fmt=="JPEG" else range(101)
    noise=np.random.default_rng(named_seed("p35",rid)).integers(-1,2,1024)
    base=proto.base
    residual=(x.astype(float)-base).mean(-1)
    best=loss(x,base)
    answer=b""
    info={"factor":0,"quality":None}
    tried,fit=0,0
    seen=set()
    for i,scale in enumerate(SCALES):
        image=Image.fromarray(np.clip(np.rint(residual*scale)+128,0,255).astype(np.uint8))
        for q in choices:
            stream=BytesIO()
            if fmt=="JPEG":
                image.save(stream,format=fmt,quality=q,optimize=True)
            else:
                image.save(stream,format=fmt,quality=q,method=4,lossless=False)
            tried+=1
            raw=stream.getvalue()
            if len(raw)>BODY//8:
                continue
            fit+=1
            if (i,raw) in seen:
                continue
            seen.add((i,raw))
            value=loss(x,render(raw,fmt,scale,proto))
            if value<best:
                best=value
                answer=raw
                info=dict(factor=i,quality=q)
    header=struct.pack(">BBH",36+FORMATS.index(fmt),info["factor"],len(answer))
    raw=header+answer+bytes(BODY//8-len(answer))
    data=channel(raw+struct.pack(">I",zlib.crc32(raw)),noise)
    return data,dict(**info,tried=tried,admissible=fit,decoded=len(seen),extra_bytes=len(data),
                     header_crc=64,used=len(answer)*8)


def decode(data,proto):
    check(len(data)==2048,"Tamaño incorrecto")
    packet=np.packbits(read_bits(data)).tobytes()
    check(len(packet)==RAW and zlib.crc32(packet[:-4])==int.from_bytes(packet[-4:],"big"),
          "Comprobación inválida")
    kind,factor,n=struct.unpack(">BBH",packet[:4])
    check(kind in (36,37) and factor<len(SCALES) and n<=BODY//8 and not any(packet[4+n:-4]),
          "Cabecera incorrecta")
    if n==0:
        return proto.base.copy()
    return render(packet[4:4+n],FORMATS[kind-36],SCALES[factor],proto)
