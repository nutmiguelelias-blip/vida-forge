"""Control digital. Presupuesto de 1 bit medio adicional y correcciones de suma cero.

El emisor conoce el original y la suma digital que comparte con el receptor.
La trama reserva cuatro bytes de cabecera y cuatro de verificación. No hay
datos implícitos del emisor fuera de las 1 024 palabras de 16 bits.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import comb
import struct
import zlib

import numpy as np

from .sequence import N, check
from .wave import H, reply_bits, read_bits
from .windows import blocks,image
from .window_policy import constrain,named_seed

SIZE=1024
RAW=1792
BODY=(RAW-8)*8
AXES=np.array(((1,1,1),(1,-1,0),(1,0,-1),(0,1,-1)),int)
CORNER=np.array([3.,-1.,-1.,-1.])
SHIFTS=(0.,.03,.06,.10,.17,.25,.40)
LIMITS=(1,3,7,255)
# La opción de guardar toda la estimación previa también paga su trama completa.


def width(n,k):
    return (comb(int(n),int(k))-1).bit_length()


def rank(bits):
    """Número de una selección dentro de las C(n,k) posibles, en orden colex."""
    n=len(bits)
    k=int(np.count_nonzero(bits))
    if k==0 or k==n:
        return 0
    value=0
    count=comb(n,k)
    for j in range(n-1,-1,-1):
        left=count*(j+1-k)//(j+1)
        if bits[j]:
            value+=left
            count-=left
            k-=1
        else:
            count=left
        if not k or k==j:
            break
    return value


def unrank(n,k,value):
    check(0<=k<=n and 0<=value<comb(n,k),"Combinación fuera de rango")
    out=np.zeros(n,bool)
    original=k
    count=comb(n,k)
    for j in range(n-1,-1,-1):
        if k==0:
            break
        if k==j+1:
            out[:k]=True
            break
        left=count*(j+1-k)//(j+1)
        if value>=left:
            out[j]=True
            value-=left
            count-=left
            k-=1
        else:
            count=left
    check(value==0 and int(out.sum())==original,"Selección incompleta")
    return out


@dataclass
class Buffer:
    value:int=0
    cursor:int=0

    def put(self,v,size):
        v,size=int(v),int(size)
        check(0<=v<1<<size and self.cursor+size<=BODY,"El índice no cabe")
        self.value=(self.value<<size)+v
        self.cursor+=size

    def read(self,size):
        self.cursor+=size
        check(self.cursor<=BODY,"Lectura fuera de la trama")
        return (self.value>>(BODY-self.cursor))&((1<<size)-1)

    def subset(self,flags):
        n,k=len(flags),int(flags.sum())
        self.put(k>0,1)
        if k:
            self.put(k-1,(n-1).bit_length())
            self.put(rank(flags),width(n,k))

    def positions(self,n):
        if not self.read(1):
            return np.zeros(n,bool)
        k=1+self.read((n-1).bit_length())
        check(k<=n,"Cantidad imposible")
        return unrank(n,k,self.read(width(n,k)))

    def finish(self):
        return (self.value<<(BODY-self.cursor)).to_bytes(BODY//8,"big")

    def end(self):
        check(self.value&((1<<(BODY-self.cursor))-1)==0,"Relleno distinto de cero")


def costs(magnitude):
    """Número exacto de bits, incluidos tamaños de conjuntos y signos."""
    v=np.asarray(magnitude,dtype=np.int64)
    n=SIZE
    first=(v.reshape(-1,n)>0).sum(1)
    k=int(first.sum())
    size=k+len(first)+sum((n-1).bit_length()+width(n,z) for z in first if z)
    if not k or size>BODY:
        return size
    # Cada nivel adicional lo pueden recibir solo los que llegaron al anterior.
    counts=np.bincount(v,minlength=2)
    for z in counts[1:]:
        if not k:break
        old=k
        k-=int(z)
        size+=1
        if k:
            size+=(old-1).bit_length()+width(old,k)
    return size


def write_levels(symbols):
    magnitude=abs(symbols)
    check(len(symbols)==3*N and magnitude.max()<=255,"Tabla de coeficientes incorrecta")
    tape=Buffer()
    for use in (magnitude>0).reshape(-1,SIZE):
        tape.subset(use)
    remaining=magnitude[magnitude>0]
    while len(remaining):
        more=remaining>1
        tape.subset(more)
        remaining=remaining[more]-1
    for sign in symbols[magnitude>0]>0:
        tape.put(sign,1)
    check(tape.cursor==costs(magnitude),"Precio inconsistente")
    return tape


def read_levels(tape):
    present=np.concatenate([tape.positions(SIZE) for _ in range(3*N//SIZE)])
    pos=np.flatnonzero(present)
    counts=present.astype(np.int64)
    live=pos
    for _ in range(255):
        if len(live)==0:
            break
        live=live[tape.positions(len(live))]
        counts[live]+=1
    check(not len(live),"Demasiados niveles")
    for j in pos:
        if tape.read(1)==0:
            counts[j]*=-1
    tape.end()
    return counts


def frame(mode,axis,step,tape):
    # El receptor solo necesita tipo, eje global y paso en cuartos de unidad.
    check(0<=axis<4 and 0<=mode<=3 and 1<=step<=4095,"Cabecera inválida")
    header=struct.pack(">BBH",35,4*mode+axis,step)
    packet=header+tape.finish()
    return packet+struct.pack(">I",zlib.crc32(packet))


def channel(packet,noise):
    check(len(packet)==RAW and noise.shape==(1024,),"Trama de 2 048 bytes esperada")
    return reply_bits(np.unpackbits(np.frombuffer(packet,np.uint8)).astype(bool),noise)


def unpack_packet(data):
    check(len(data)==2048,"Longitud de mensaje incorrecta")
    raw=np.packbits(read_bits(data)).tobytes()
    check(zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],"big"),"Error de verificación")
    version,kind,step=struct.unpack(">BBH",raw[:4])
    mode,axis=divmod(kind,4)
    check(version==35 and mode<=3 and 1<=step<=4095,"Cabecera desconocida")
    return mode,axis,step,Buffer(int.from_bytes(raw[4:-4],"big"))


def update(p,y,axis,delta):
    a=blocks(p).reshape(N,3,4).astype(float)
    z=np.clip(a+AXES[axis][None,:,None]*delta[:,None,:],0,255)
    return constrain(image(z.reshape(128,128,3,4)),y)


def order_for(proto,mode):
    return proto.order if mode==1 else np.arange(3*N)


def decode(data,proto):
    mode,axis,step,tape=unpack_packet(data)
    base=proto.base
    if mode==0:
        tape.end()
        return base.copy()
    if mode==3:
        signs=np.unpackbits(np.frombuffer(tape.value.to_bytes(BODY//8,'big'),np.uint8)).astype(int)*2-1
        q=np.zeros((N,4))
        q[:BODY]=signs[:,None]*CORNER*(step/4)
        return update(base,proto.y,axis,q)
    indices=read_levels(tape)
    coeff=np.zeros(N*3,float)
    coeff[order_for(proto,mode)]=indices*(step/4)
    return update(base,proto.y,axis,coeff.reshape(N,3) @ H)


def approx(residual,amplitude,bias,limit):
    """El emisor busca una resolución que entre en el canal y comprueba el coste."""
    size=abs(residual)
    shrink=bias/np.maximum(.001,amplitude)
    def levels(step):
        q=step/4
        return np.clip(np.floor(size/q-q*shrink+.5),0,limit).astype(np.int64)
    low,high=0,4095
    # Se conserva siempre un extremo factible. No suponemos optimalidad del escalón.
    while high-low>1:
        mid=(low+high)//2
        if costs(levels(mid))<=BODY:
            high=mid
        else:
            low=mid
    v=levels(high)
    check(costs(v)<=BODY,"El escalón no cabe")
    return high,v*np.sign(residual).astype(np.int64)


def loss(a,b):
    return int(np.square(a.astype(np.int64)-b).sum())


def sender(x,proto,rid,recipe="full"):
    """Selección en el emisor con acceso exacto al original. No es adquisición óptica."""
    check(recipe in ("raster","sort","one","full","gray"),"Variante desconocida")
    base=proto.base
    error=blocks(x).reshape(N,3,4).astype(np.int64)-blocks(base).reshape(N,3,4)
    noise=np.random.default_rng(named_seed("p35",rid)).integers(-1,2,1024)
    proposed=[]
    allowed=range(4) if recipe=="full" else (0,)
    mode=2 if recipe=="raster" else 1
    order=order_for(proto,mode)
    amp=proto.amp[order,0]
    attempts=0
    for axis in allowed:
        direction=AXES[axis]
        norm=int(direction @ direction)
        projected=np.einsum("nki,k->ni",error,direction)
        r=(projected @ H.T/(4*norm)).ravel()[order]
        shifts=SHIFTS if recipe in ("full","gray") else (.06,) if recipe=="one" else (0.,)
        caps=LIMITS if recipe in ("full","gray") else (255,)
        for shift in shifts:
            for cap in caps:
                attempts+=1
                step,labels=approx(r,amp,shift,cap)
                coeff=labels*(step/4)
                reduction=4*norm*float(np.sum(coeff*(2*r-coeff)))
                proposed.append((reduction,mode,axis,step,labels,shift,cap))
        if recipe=="full":
            # Signos de esquina, dirección común pagada en la cabecera.
            dot=(projected[:BODY] @ CORNER)
            step=max(1,min(4095,round(4*abs(dot).mean()/(12*norm))))
            a=step/4
            gain=float(2*a*abs(dot).sum()-len(dot)*12*norm*a*a)
            proposed.append((gain,3,axis,step,dot>=0,0.,1))
            attempts+=1
    # El emisor conserva también el contexto sin cambios si todas las ofertas lo dañan.
    best=loss(base,x)
    channel_data=channel(frame(0,0,1,Buffer()),noise)
    meta=dict(mode=0,axis=0,step=1,shift=0.,cap=0,used=0,entries=0)
    tried=set()
    decoded=0
    for gain,kind,axis,step,labels,shift,cap in sorted(proposed,key=lambda z:-z[0]):
        if gain<=0 or decoded>=3:
            break
        signature=(kind,axis,step,labels.tobytes())
        if signature in tried:
            continue
        tried.add(signature)
        if kind==3:
            tape=Buffer(int.from_bytes(np.packbits(labels).tobytes(),"big"),BODY)
        else:
            tape=write_levels(labels)
        data=channel(frame(kind,axis,step,tape),noise)
        result=decode(data,proto)
        decoded+=1
        current=loss(result,x)
        if current<best:
            best=current
            channel_data=data
            meta=dict(mode=kind,axis=axis,step=step,shift=shift,cap=cap,used=tape.cursor,
                      entries=BODY if kind==3 else int(np.count_nonzero(labels)))
    return channel_data,dict(**meta,offers=attempts,decoded=decoded,header_crc=64,extra_bytes=len(channel_data))
