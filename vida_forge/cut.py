"""Testigos enteros para contrastar el supuesto Cut de la demostración en Lean."""
import numpy as np


def witness(before,after,y,maximum=255):
    """Construir las cuatro coordenadas extremas y el umbral en el orden original."""
    p,q,measurement=[np.asarray(x) for x in (before,after,y)]
    if (p.shape!=q.shape or p.shape!=measurement.shape+(4,) or type(maximum) is not int
            or not 1<=maximum<=255 or any(v.dtype.kind not in "iu" for v in (p,q,measurement))
            or any((v<0).any() or (v>maximum).any() for v in (p,q))
            or (measurement < -1).any() or (measurement>4*maximum+1).any()):
        raise ValueError("Datos de certificado no admisibles")
    p,q,measurement=[v.astype(np.int64) for v in (p,q,measurement)]
    w=p-q
    low=np.maximum(measurement-1,0)
    high=np.minimum(measurement+1,4*maximum)
    order=np.argsort(-w,axis=-1,kind="stable")
    sorted_w=np.take_along_axis(w,order,axis=-1)
    unconstrained=(w>0).sum(-1)*maximum
    s=np.clip(unconstrained,low,high)
    # Umbral de CutWitness.lean. Al llegar a un múltiplo interior de M
    # se elige el siguiente peso. La última posición cubre el extremo 4M.
    pivot=np.minimum(s//maximum,3)
    frontier=np.take_along_axis(sorted_w,pivot[...,None],axis=-1)[...,0]
    t=np.where(s==unconstrained,0,frontier)
    sorted_z=np.clip(s[...,None]-np.arange(4)*maximum,0,maximum)
    z=np.empty_like(sorted_z)
    np.put_along_axis(z,order,sorted_z,axis=-1)
    return z,t


def checked_damage(before,after,y,z,t,maximum=255):
    """Comprueba Cut con operaciones distintas a la ordenación que lo propone."""
    arrays=[np.asarray(x) for x in (before,after,y,z,t)]
    p,q,measurement,z,t=arrays
    if (type(maximum) is not int or not 1<=maximum<=255
            or any(v.dtype.kind not in "iu" for v in arrays)
            or any(v.shape!=measurement.shape+(4,) for v in (p,q,z)) or t.shape!=measurement.shape
            or any((v<0).any() or (v>maximum).any() for v in (p,q,z))
            or (measurement < -1).any() or (measurement>4*maximum+1).any()
            or (t< -maximum).any() or (t>maximum).any()):
        raise ValueError("Dimensiones o valores fuera del dominio del certificado")
    p,q,y,z,t=[v.astype(np.int64) for v in arrays]
    weight=p-q
    low=np.maximum(y-1,0)
    high=np.minimum(y+1,4*maximum)
    total=z.sum(-1)
    if (((total<low)|(total>high)).any()
            or ((weight>t[...,None])&(z!=maximum)).any()
            or ((weight<t[...,None])&(z!=0)).any()
            or ((t>0)&(total!=high)).any()
            or ((t<0)&(total!=low)).any()):
        raise ArithmeticError("El testigo no acredita el máximo de daño")
    return ((q-z)**2-(p-z)**2).sum(-1)
