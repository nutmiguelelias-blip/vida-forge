"""Segundo lector del código G35. Sin importar el codificador, sin RGB fuente.

La comprobación usa una búsqueda binaria de coeficientes binomiales para el
índice y comparte la rutina pública de proyección entera del bloque.
"""
from bisect import bisect_right
from math import comb
import struct
import zlib
import numpy as np
from vida_forge.window_policy import constrain


def direct(data,proto):
    if len(data)!=2048:
        raise ValueError("Longitud del paquete")
    words=struct.unpack(">1024H",data)
    if max(words)//3>=16384:
        raise ValueError("Símbolo desconocido")
    bits="".join(format(n//3,"014b")[::-1] for n in words)
    raw=int(bits,2).to_bytes(1792,"big")
    if zlib.crc32(raw[:-4])!=int.from_bytes(raw[-4:],"big") or raw[0]!=35:
        raise ValueError("Huella o versión incorrecta")
    mode,axis=divmod(raw[1],4)
    scale=int.from_bytes(raw[2:4],"big")/4
    if mode>3 or not .25<=scale<1024:
        raise ValueError("Cabecera desconocida")
    bits=bits[32:-32]
    cursor=0
    def take(n):
        nonlocal cursor
        answer=bits[cursor:cursor+n]
        cursor+=n
        if cursor>len(bits):
            raise ValueError("Datos insuficientes")
        return int(answer or "0",2)
    def indices(n):
        if not take(1):
            return []
        k=take((n-1).bit_length())+1
        if not 1<=k<=n:
            raise ValueError("Conteo inválido")
        size=comb(n,k)
        i=take((size-1).bit_length())
        if i>=size:
            raise ValueError("Selección inválida")
        positions=[]
        for j in range(k,0,-1):
            pos=bisect_right(range(n),i,key=lambda x:comb(x,j))-1
            if pos<0:
                raise ValueError("No existe la selección")
            positions.append(pos)
            i-=comb(pos,j)
            n=pos
        if i:
            raise ValueError("No se agotó el índice")
        return positions[::-1]
    if mode==0:
        if '1' in bits:
            raise ValueError("Reserva con datos")
        return proto.base.copy()
    if mode==3:
        delta=np.zeros((16384,4))
        signs=np.array([1 if b=="1" else -1 for b in bits])
        delta[:len(bits)]=signs[:,None]*np.array([3,-1,-1,-1])*scale
    else:
        first=[1024*g+i for g in range(48) for i in indices(1024)]
        level=np.zeros(49152)
        active=first
        while active:
            level[active]+=1
            if level.max()>255:
                raise ValueError("Profundidad inesperada")
            active=[active[i] for i in indices(len(active))]
        for i in first:
            if take(1)==0:
                level[i]*=-1
        if "1" in bits[cursor:]:
            raise ValueError("Sobrante no nulo")
        if mode==1:
            level=level[np.argsort(proto.order)]
        a,b,c=level.reshape(-1,3).T*scale
        delta=np.column_stack((a+b+c,-a+b-c,a-b-c,-a-b+c))
    directions=np.array(((1,1,1),(1,-1,0),(1,0,-1),(0,1,-1)))
    correction=delta.reshape(128,128,2,2).transpose(0,2,1,3).reshape(256,256)
    rgb=proto.base+correction[...,None]*directions[axis]
    return constrain(np.clip(rgb,0,255),proto.y)
