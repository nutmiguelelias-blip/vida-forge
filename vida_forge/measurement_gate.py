"""Comprobar una propuesta RGB contra sumas de 2 × 2 con error entero de hasta uno.

Estas operaciones se ejecutan en CPU tras decodificar. No cargan pesos y no
confunden un tensor latente con una foto. El canal auxiliar no es necesario.
"""
from dataclasses import dataclass

import numpy as np
from PIL import Image

from .windows import blocks,image
from .window_policy import constrain
from .window_robust import max_damage


@dataclass(frozen=True)
class CheckedImage:
    output: Image.Image
    proposed: np.ndarray
    accepted: np.ndarray
    loss_bound: np.ndarray
    compatible: np.ndarray

    def summary(self):
        return dict(channel_groups=int(self.proposed.size),
                    proposed=int(self.proposed.sum()),accepted=int(self.accepted.sum()),
                    withheld=int((self.proposed & ~self.accepted).sum()),
                    inconsistent_after=int((~self.compatible).sum()),
                    bound_total=int(self.loss_bound[self.accepted].sum()))


def _rgb(value):
    if not isinstance(value,Image.Image) or value.mode!="RGB":
        raise ValueError("Se necesita una imagen PIL en RGB de ocho bits")
    return np.asarray(value,dtype=np.uint8)


def check_edit(before,reading,candidate=None,*,allow=None):
    """Acepta grupos de cuatro por canal solo si el peor cambio de SSE no es positivo.

    reading es una lectura independiente real o simulada. Si no hay candidato
    se usa la proyección entera. La máscara allow se expresa en píxeles y debe
    autorizar el bloque completo. No se infieren sumas desde la imagen propuesta.
    """
    primary=_rgb(before)
    h,w=primary.shape[:2]
    sums=np.asarray(reading)
    if h%2 or w%2 or sums.shape!=(h//2,w//2,3) or sums.dtype.kind not in "iu":
        raise ValueError("Se requiere una suma entera observada por canal de cada bloque de 2 × 2")
    if sums.min() < -1 or sums.max()>1021:
        raise ValueError("Lectura incompatible con RGB8 y margen de una unidad")
    sums=sums.astype(np.int64)
    second=constrain(primary,sums) if candidate is None else _rgb(candidate)
    if second.shape!=primary.shape:
        raise ValueError("Las dos imágenes deben tener el mismo tamaño")
    eligible=np.ones(sums.shape,dtype=bool)
    if allow is not None:
        m=np.asarray(allow)
        if m.shape!=(h,w) or m.dtype.kind!="b":
            raise ValueError("La máscara debe ser booleana y tener el tamaño de la foto")
        eligible &= m.reshape(h//2,2,w//2,2).all(axis=(1,3))[...,None]
    p,q=blocks(primary),blocks(second)
    bound=max_damage(p,q,sums)
    changed=(p!=q).any(-1)
    keep=eligible & changed & (bound<=0)
    result=np.where(keep[...,None],q,p)
    ok=np.abs(result.sum(-1,dtype=np.int64)-sums)<=1
    return CheckedImage(Image.fromarray(image(result)),changed,keep,bound,ok)


def check_outputs(result,readings):
    """Recibe el resultado de una llamada con output_type='pil' y una suma por foto."""
    photos=getattr(result,"images",None)
    if not isinstance(photos,(list,tuple)) or not photos or len(photos)!=len(readings):
        raise ValueError("Falta una lectura por imagen. Usa un lote de imágenes PIL ya decodificadas.")
    return [check_edit(x,y) for x,y in zip(photos,readings,strict=True)]
