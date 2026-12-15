"""Tarjeta de calibración G28. Se entrega al productor una plantilla de formato, sin clave."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIDE=256
BOXES={
    "matrix":(12,12,116,116),
    "radial":(136,8,248,120),
    "lettering":(9,139,122,183),
    "edge":(14,192,114,238),
    "stripes":(132,140,250,236)
}


def layout(seed, *, pairs=72, cross=True, text="VIDA42", checker=False, diagonal=True):
    """Submuestreo 4×. Los 256 símbolos son nuevos e independientes del texto."""
    hi=4
    pic=Image.new("L",(SIDE*hi,SIDE*hi),255)
    draw=ImageDraw.Draw(pic)
    bits=np.random.default_rng(seed).integers(0,2,(16,16),dtype=np.uint8)
    if checker:
        bits=(np.indices((16,16)).sum(0)%2).astype(np.uint8)
    matrix=Image.fromarray(255*bits).resize((96*hi,96*hi),Image.Resampling.NEAREST)
    pic.paste(matrix,(16*hi,16*hi))
    u,v=np.meshgrid((np.arange(112*hi)+.5)/hi-56,(np.arange(112*hi)+.5)/hi-56)
    radius=np.hypot(u,v)
    angle=np.arctan2(v,u)
    ink=(radius<=54)&(radius>=10)&(np.sin(pairs*angle)>=0)
    if cross:
        ink|=((np.abs(u)<=1.5)&(np.abs(v)<=7))|((np.abs(v)<=1.5)&(np.abs(u)<=7))
    pic.paste(Image.fromarray(np.where(ink,0,255).astype(np.uint8)),(136*hi,8*hi))
    font=ImageFont.load_default(size=24*hi)
    bounds=draw.textbbox((0,0),text,font=font)
    draw.text((65*hi-(bounds[0]+bounds[2])/2,161*hi-(bounds[1]+bounds[3])/2),
              text,fill=0,font=font)
    points=[(18,200),(109,194),(109,232),(18,232)]
    draw.polygon([(x*hi,y*hi) for x,y in points],fill=0)
    x,y=np.meshgrid((np.arange(48*hi)+.5)/hi,(np.arange(84*hi)+.5)/hi)
    for x0,slope in ((138,1),(196,-1)):
        phase=x+(slope*y if diagonal else 0.)
        patch=Image.fromarray(np.where(phase%10<5,0,255).astype(np.uint8))
        pic.paste(patch,(x0*hi,146*hi))
    result=pic.resize((SIDE,SIDE),Image.Resampling.LANCZOS).convert("RGB")
    return np.asarray(result).copy(),bits


def overlay(proposal,seed):
    """Composición explícita en regiones fijas. La matriz se muestrea, sin recuperar bits."""
    proposal=np.asarray(proposal)
    if proposal.shape!=(SIDE,SIDE,3) or proposal.dtype!=np.uint8:
        raise ValueError("Se esperaba la salida RGB8 en la plantilla acordada")
    template,_=layout(seed)
    after=proposal.copy()
    editable=np.zeros((SIDE,SIDE),bool)
    for x0,y0,x1,y1 in BOXES.values():
        editable[y0:y1,x0:x1]=True
    after[editable]=template[editable]
    return after,editable
