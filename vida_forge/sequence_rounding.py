"""G33C. Reparar solo las contradicciones del redondeo sin adquirir pistas nuevas.

Cada media se representa mediante un numerador entero y un denominador positivo.
La interfaz solo utiliza el estado del receptor, sin la imagen verdadera.
"""
from __future__ import annotations
import numpy as np

from .sequence import AXES, N, SAMPLES, check
from .windows import blocks, image


def options(total, count):
    """Esquinas de la caja de redondeo, evitando duplicados en componentes enteras."""
    low, remainder = np.divmod(np.asarray(total,np.int64),count)
    variable = np.flatnonzero(remainder)
    rows = np.arange(1<<len(variable))
    points = np.broadcast_to(low,(len(rows),len(low))).copy()
    points[:,variable] += (rows[:,None]>>np.arange(len(variable)))&1
    return points


def compatible(values, y, axis, cut, decision):
    """Prueba simultánea del rango, las tres sumas y los cortes binarios."""
    z = np.asarray(values,np.int64)
    bounded = np.all((z>=0)&(z<=255),1)
    sums = z.reshape(-1,3,4).sum(2)
    match = np.all(np.abs(sums-y)<=1,1)
    scan = ((z @ AXES[axis].T)>=cut) == decision
    return bounded & match & scan.all(1)


def choose(survivors, y, axis, cut, decision):
    """La media y la distancia a ella se comparan usando solo números enteros."""
    alive = np.asarray(survivors,np.int64)
    count = len(alive)
    check(0<count<=SAMPLES and alive.shape==(count,12), "Catálogo inválido")
    check(compatible(alive,y,axis,cut,decision).all(), "Candidato que contradice las pistas")
    total = alive.sum(0)
    corners = options(total,count)
    ok = compatible(corners,y,axis,cut,decision)
    # np.unique ordena filas lexicográficamente, np.argmin elige la primera en empate.
    pool = np.unique(np.vstack((corners[ok],alive)),axis=0)
    dist = np.square(count*pool-total).sum(axis=1)
    best = pool[dist.argmin()]
    outside = np.any((best<total//count)|(best>(total+count-1)//count))
    return best, bool(outside), int(ok.sum())


def records(channel):
    p = np.vstack([z for z,_ in channel.replay])
    b = np.concatenate([a for _,a in channel.replay])
    keep = p[:,2]!=8191
    return (p[keep],b[keep])


def failures(flat, questions, bits, counts=None):
    """Con counts, flat representa el numerador de una media exacta."""
    ids, axis, t = questions.T
    signal = np.einsum("ij,ij->i",flat[ids],AXES[axis],dtype=np.int64)
    threshold = t if counts is None else counts[ids]*t
    return (signal>=threshold)!=bits


def repair(original_answer, y, center, differences, channel):
    """Reconstruye el soporte desde cero usando solo las respuestas del canal."""
    q,b = records(channel)
    ids,axis,t = q.T
    received = y.reshape(N,3)
    start = blocks(original_answer).reshape(N,12).astype(np.int64)
    check(np.all(abs(start.reshape(N,3,4).sum(-1)-received)<=1),"Primera suma no válida")
    z = blocks(center).reshape(N,1,12).astype(np.int16)+differences
    check(z.shape==(N,SAMPLES,12) and z.min()>=0 and z.max()<=255,
          "Propuesta fuera del dominio RGB8")
    values = np.einsum("ijk,ik->ij",z[ids],AXES[axis],dtype=np.int64)
    alive = np.ones((N,SAMPLES),bool)
    np.logical_and.at(alive,ids,(values>=t[:,None])==b[:,None])
    n = alive.sum(1)
    check(n.min()>0, "No quedan hipótesis admisibles")
    total = np.einsum("nsi,ns->ni",z,alive,dtype=np.int64)
    before = failures(total,q,b,n)
    bad = failures(start,q,b)
    wrong_blocks = np.unique(ids[bad])
    result = start.copy()
    outside = 0
    no_corners = 0
    for i in wrong_blocks:
        positions = ids==i
        result[i], external, admissible = choose(z[i,alive[i]],received[i],axis[positions],
                                                 t[positions],b[positions])
        outside += int(external)
        no_corners += int(admissible==0)
    changed = np.flatnonzero((result!=start).any(1))
    after = failures(result,q,b)
    miss = np.abs(result.reshape(N,3,4).sum(-1)-received)>1
    check(not before.any() and not after.any() and not miss.any()
          and np.array_equal(changed,wrong_blocks), "Falla la corrección local")
    check(result.max()<=255 and result.min()>=0,"Color fuera de rango")
    report = dict(questions=len(q),before_round=int(before.sum()),after_round=int(bad.sum()),
                  corrected=int(after.sum()),bad_sums=int(miss.sum()),blocks=len(wrong_blocks),
                  changed=len(changed),unnecessary_changes=int(len(np.setdiff1d(changed,wrong_blocks))),
                  chosen_outside_corners=outside,without_corners=no_corners,
                  max_abs_step=int(np.max(np.abs(result-start))),extra_bytes=0)
    return image(result.reshape(128,128,3,4).astype(np.uint8)),report
