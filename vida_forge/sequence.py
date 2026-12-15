"""G33. Banco local de alternativas y preguntas binarias sobre el detalle.

La escena de prueba nunca se pasa a este módulo. El receptor conoce sumas
digitalizadas, las siete fuentes de desarrollo y el diálogo ya recibido.
"""
from __future__ import annotations
from dataclasses import dataclass
import heapq

import numpy as np
from scipy.spatial import cKDTree

from .windows import blocks, image
from .window_policy import constrain, named_seed
from .small_channel import repeated

N = 16384
SAMPLES = 16
PER_WORD = 14
PACKETS = 1024
LIMIT = PER_WORD * PACKETS
PAID = 16384 // (16 + PER_WORD * 34)
SHAPE = (128,128,3)
# Contrastes espaciales de suma cero, con cuatro direcciones de color.
SPATIAL = ((1,-1,1,-1),(1,1,-1,-1),(1,-1,-1,1),(3,-1,-1,-1))
COLOR = ((1,1,1),(1,-1,0),(1,0,-1),(0,1,-1))
AXES = np.array([np.outer(c,h).ravel() for h in SPATIAL for c in COLOR], np.int16)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def features(y):
    """Diferencias entre medias vecinas, disponibles antes de cualquier pregunta."""
    y = np.asarray(y)
    check(y.shape == SHAPE and y.dtype.kind in "iu" and y.min() >= -1
          and y.max() <= 1021, "Buzón de primeras lecturas inválido")
    a = np.pad(y.astype(np.int32), ((1,1),(1,1),(0,0)), "edge")
    q = np.stack([a[i:i+128,j:j+128]-a[1:-1,1:-1] for i in range(3)
                  for j in range(3) if (i,j) != (1,1)], axis=2).reshape(N,8,3)
    intensity = q @ np.array((1,2,1),np.int32)
    gradient = q[:,(3,1)] - q[:,(4,6)]
    color = np.concatenate((gradient[...,0]-gradient[...,1],
                            gradient[...,1]-gradient[...,2]), axis=1)
    context = np.concatenate((intensity, color), axis=1)
    return q.reshape(N,24), context


def prediction(y, coefficients):
    """Regresión de detalle con coeficientes cuantificados en pasos de 2⁻¹⁶."""
    x, _ = features(y)
    estimate = x.astype(np.int64) @ coefficients
    residual = np.rint(estimate / 65536).astype(np.int32).reshape(*SHAPE,4)
    first = blocks(repeated(y)).astype(np.int32)
    return constrain(image(np.clip(first + residual,0,255)), y)


def balanced(d, slack):
    """Recorta un detalle entero para que sus dos signos sean físicamente admisibles."""
    delta = np.clip(d.astype(np.int32), -slack, slack)
    # Solo se resta del signo que está en exceso. No se rebasa la caja.
    for i in (3,2,1,0):
        excess = delta.sum(axis=-1, dtype=np.int32)
        direction = np.sign(excess)
        step = np.minimum(abs(excess), np.maximum(0, direction*delta[...,i]))
        delta[...,i] -= step*direction
    check(not np.any(delta.sum(-1)) and np.all(np.abs(delta) <= slack),
          "El contraste salió del espacio compatible")
    return delta.astype(np.int16)


@dataclass
class Bank:
    weights: np.ndarray
    tree: cKDTree
    errors: np.ndarray

    @classmethod
    def fit(cls, samples):
        """Ajuste de una sola regresión y un catálogo de errores locales."""
        xs, contexts, target = [], [], []
        for x, y in samples:
            xr, context = features(y)
            xs.append(xr)
            contexts.append(context)
            rgb = blocks(x).astype(float)
            target.append((rgb-rgb.mean(-1,keepdims=True)).reshape(N,12))
        check(len(xs)>0, "Se necesita material de desarrollo")
        design = np.vstack(xs).astype(float)
        yy = np.vstack(target)
        gram = design.T @ design
        penalty = max(1., 0.001*np.trace(gram)/len(gram))
        w = np.linalg.solve(gram+np.eye(len(gram))*penalty, design.T @ yy)
        w = np.rint(w*65536).astype(np.int64)
        errors = np.concatenate([(blocks(x).astype(np.int16) -
            blocks(prediction(y,w))).reshape(N,3,4) for x,y in samples])
        v = np.vstack(contexts)
        check(len(v)<512**2, "El desempate requiere menos de 262 144 bloques")
        # Esta última coordenada rompe empates por índice sin invertir distancias enteras.
        train = np.column_stack((v.astype(float)*512, np.sqrt(np.arange(len(v)))))
        return cls(w, cKDTree(train, leafsize=32), errors)

    def condition(self, y):
        p = prediction(y,self.weights)
        _, context = features(y)
        x = np.column_stack((context.astype(float)*512,np.zeros(N)))
        _, near = self.tree.query(x,k=SAMPLES,workers=1)
        level = blocks(p).reshape(N,1,3,4).astype(np.int32)
        slack = np.minimum(level,255-level)
        residuals = balanced(self.errors[near],slack)
        return p, residuals.reshape(N,SAMPLES,12)


def hypotheses(d, paired=True):
    if not paired:
        return d
    # Misma cardinalidad. Ocho vecinos y sus contrarios, en vez de dieciséis vecinos.
    half = d[:,:SAMPLES//2]
    return np.concatenate((half,-half),axis=1)


@dataclass
class Splits:
    gain: np.ndarray
    axis: np.ndarray
    threshold: np.ndarray

    def at(self, i):
        return int(i), int(self.axis[i]), int(self.threshold[i])


def _gains(ordered, alive):
    """Contribución de una clase a la disminución esperada de SSE del bloque."""
    # ordered tiene forma bloque × dirección × candidato × valor RGB.
    masked = ordered * alive[...,None]
    cumulative = np.cumsum(masked, axis=2, dtype=np.int32)
    counts = np.cumsum(alive, axis=2, dtype=np.int32)
    n = counts[:,:,-1:]
    k = counts[:,:,:-1]
    # n y k no superan 16. El cuadrado sí requiere un entero de 64 bits.
    v = n[...,None]*cumulative[:,:,:-1] - k[...,None]*cumulative[:,:,-1:]
    numerator = np.einsum("...i,...i->...",v,v,dtype=np.int64)
    denominator = n*k*(n-k)
    return np.divide(numerator,denominator,out=np.zeros_like(numerator,float),where=denominator>0)


def _batch_best(delta, signal, alive=None, first=None):
    """Probar todos los cortes que separan hipótesis en cada dirección."""
    n = len(delta)
    if alive is None:
        alive = np.ones((n,SAMPLES),bool)
    size = alive.sum(axis=1)
    check(np.all(size>0), "Posterior vacío")
    readings = np.where(alive[:,None,:],signal,32767)
    order = np.argsort(readings,axis=2,kind="stable")
    seq = np.take_along_axis(readings,order,axis=2)
    x = delta[np.arange(n)[:,None,None],order]
    m = np.take_along_axis(alive[:,None,:],order,axis=2)
    if first is None:
        gains = _gains(x,m)
    else:
        # Planificamos otra pregunta antes de conocer la primera respuesta.
        positive = np.take_along_axis(first[:,None,:],order,axis=2)
        gains = _gains(x,m & positive) + _gains(x,m & ~positive)
    gains /= size[:,None,None]
    valid = (seq[:,:,1:] > seq[:,:,:-1]) & (seq[:,:,1:] != 32767)
    gains[~valid] = 0
    flat = gains.reshape(n,-1)
    best = np.argmax(flat,axis=1)
    direction, offset = divmod(best,SAMPLES-1)
    rows = np.arange(n)
    left = seq[rows,direction,offset].astype(np.int32)
    right = seq[rows,direction,offset+1].astype(np.int32)
    threshold = (left+right+1)//2
    value = flat[rows,best]
    threshold[value == 0] = 0
    return Splits(value,direction,threshold)


def root_splits(delta, signal, second=False):
    """Los lotes pequeños limitan la memoria, sin cambiar el conjunto de preguntas."""
    roots, more = [], []
    for i in range(0,len(delta),192):
        d, s = delta[i:i+192], signal[i:i+192]
        first = _batch_best(d,s)
        roots.append(first)
        if second:
            branch = s[np.arange(len(d)),first.axis] >= first.threshold[:,None]
            more.append(_batch_best(d,s,first=branch))
    def combine(rows):
        return Splits(*(np.concatenate([getattr(z,k) for z in rows])
                        for k in ("gain","axis","threshold")))
    return combine(roots), (combine(more) if more else None)


def fixed_alloc(first, second, budget):
    """Óptimo del menú prefijado con cero, una o dos preguntas por posición.

    Si la segunda aporta más que la primera, una solución óptima necesita a
    lo sumo un bloque de esa clase con una sola pregunta. Dos sencillos
    pueden concentrarse en el de mayor primera ganancia sin perder valor.
    """
    x, y = np.asarray(first,float), np.asarray(second,float)
    check(x.shape==y.shape and x.ndim==1 and 0<=budget<=2*len(x)
          and (x>=0).all() and (y>=0).all(), "Presupuesto o ganancias no válidos")
    ordinary = np.flatnonzero(x>=y)
    convex = np.flatnonzero(x<y)
    ids = np.repeat(ordinary,2)
    value = np.stack((x[ordinary],y[ordinary]),axis=1).ravel()
    choice = np.argsort(-value,kind="stable")
    prefix = np.r_[0.,np.cumsum(value[choice])]
    convex = convex[np.argsort(-(x[convex]+y[convex]),kind="stable")]
    a,b = x[convex],y[convex]
    total = np.r_[0.,np.cumsum(a+b)]
    suffix = np.r_[np.maximum.accumulate(a[::-1])[::-1], -np.inf]
    least = np.r_[np.inf,np.minimum.accumulate(b)]
    top, take = -np.inf, 0
    for k in range(max(0,budget-len(ids)), min(2*len(convex),budget)+1):
        m, single = divmod(k,2)
        score = total[m]
        if single:
            score = max(score+suffix[m], total[m+1]-least[m])
        objective = score + prefix[budget-k]
        if objective > top:
            top, take = objective, k
    plan = np.bincount(ids[choice[:budget-take]],minlength=len(x))
    pairs, single = divmod(take,2)
    plan[convex[:pairs]] = 2
    if single:
        if total[pairs]+suffix[pairs] >= total[pairs+1]-least[pairs]:
            plan[convex[pairs+np.argmax(a[pairs:])]]=1
        else:
            plan[convex[pairs]]=2
            plan[convex[np.argmin(b[:pairs])]]=1
    check(plan.sum()==budget and int(plan.max(initial=0))<=2, "Asignación incorrecta")
    return plan


def signal_bank(d):
    return (d @ AXES.T).transpose(0,2,1).copy()


def predicted(p, d, alive, y):
    """Media posterior, seguida de proyección entera a la primera medida."""
    n = alive.sum(1)
    check(np.all(n>0), "No queda ninguna hipótesis")
    residual = np.einsum("bki,bk->bi",d,alive,dtype=np.int64) / n[:,None]
    mean = blocks(p).reshape(len(n),12).astype(float)+residual
    check(np.all(mean>=0) and np.all(mean<=255), "Media incompatible")
    return constrain(image(mean.reshape(*SHAPE,4)),y)


def scatter(d, alive):
    """SSE posterior esperado antes de redondear. Cero no certifica la verdad."""
    n = alive.sum(1)
    u = np.einsum("bki,bk->bi",d,alive,dtype=np.int64)
    norm = np.einsum("bki,bki->bk",d,d,dtype=np.int64)
    e = (norm*alive).sum(1)
    return (n*e - (u*u).sum(1))/(n**2)


def addresses(plan, p):
    """Convertir cortes sobre el residuo en preguntas sobre el bloque físico."""
    ids, axes, cuts = plan.T
    shift = np.einsum("ij,ij->i", p[ids], AXES[axes], dtype=np.int64)
    xyz = np.column_stack((ids, axes, cuts+shift))
    check(np.all(xyz[:,2]>=-8192) and np.all(xyz[:,2]<8191), "Corte fuera de formato")
    return xyz


def schedule(root, follow, name, key):
    """Decisiones previas a la primera respuesta. La lista no recibe el original."""
    rows = np.flatnonzero(root.gain > 0)
    rows = rows[np.argsort(-root.gain[rows],kind="stable")]
    if name == "random":
        rows = np.random.default_rng(named_seed("query-choice",key)).permutation(rows)
    if name in ("fixed_one","random"):
        return [root.at(i) for i in rows[:LIMIT]]
    if name == "fixed_two":
        count = fixed_alloc(root.gain,follow.gain,LIMIT)
        return ([root.at(i) for i in rows if count[i]]
                + [follow.at(i) for i in rows if count[i]==2 and follow.gain[i]>0])
    if name == "repeat":
        return [root.at(rows[0])]*LIMIT if len(rows) else []
    raise ValueError("Plan desconocido")


class Planner:
    """El emisor puede repetir la selección sin canal inverso con el mismo historial."""

    def __init__(self, y, p, hypotheses, need_two):
        self.y = y
        self.p = p
        self.center = blocks(p).reshape(N,12)
        self.delta = hypotheses
        self.signal = signal_bank(hypotheses)
        self.root, self.follow = root_splits(hypotheses,self.signal,second=need_two)

    def finish(self, alive, counts, conflicts, unusable, padded):
        result = predicted(self.p, self.delta, alive, self.y)
        # Las sumas y el error posterior quedan disponibles sin leer el original.
        vat = scatter(self.delta,alive)
        return result, dict(queried=int((counts>0).sum()), multiple=int((counts>1).sum()),
                            wire_questions=int(counts.sum()), max_depth=int(counts.max()),
                            conflicts=int(conflicts), empty_directions=int(unusable),
                            padding=int(padded), support=float(alive.sum(1).mean()),
                            proxy_sse=float(vat.mean()), exhausted=int((vat==0).sum())), vat

    def static(self, name, key, wire=None):
        alive = np.ones((N,SAMPLES),bool)
        count = np.zeros(N,int)
        if name == "prior":
            return self.finish(alive,count,0,0,0)
        if name == "same_sum":
            # Se vuelve a leer el mismo registro, ya compartido por todos.
            # Su verosimilitud es idéntica para cada hipótesis.
            for i in range(PACKETS):
                z = wire.same_sum(i, self.y)
                check(not z.any(), "Repetición informativa inesperada")
            return self.finish(alive,count,0,LIMIT,0)
        schedule_now = schedule(self.root,self.follow,name,key)
        padding = LIMIT - len(schedule_now)
        rows = np.array(schedule_now, dtype=np.int64).reshape(-1,3)
        query = addresses(rows,self.center)
        all_answers = wire.series(query,PACKETS)[:len(query)]
        # Cada posición recibe a lo sumo dos cortes distintos en este menú.
        conflicts = 0
        if name == "repeat" and len(rows):
            check(np.all(all_answers == all_answers[0]), "Cambiaron repeticiones idénticas")
            loc = rows[0,0]
            count[loc] = LIMIT
            alive[loc] = (self.signal[loc,rows[0,1]] >= rows[0,2]) == all_answers[0]
        else:
            cut = min(len(rows),int((self.root.gain>0).sum())) if name!="fixed_two" else None
            if cut is None:
                # La segunda ronda contiene solo posiciones que ya tuvieron un corte.
                ids = rows[:,0]
                _, pos = np.unique(ids,return_index=True)
                first = np.zeros(len(ids),bool)
                first[pos] = True
            else:
                first = np.arange(len(rows))<cut
            for take in (first,~first):
                ids, axes, thresholds = rows[take].T
                if not len(ids):
                    continue
                check(len(np.unique(ids))==len(ids), "Demasiadas preguntas fijas por lugar")
                consistent = (self.signal[ids,axes] >= thresholds[:,None]) == all_answers[take,None]
                updated = alive[ids] & consistent
                ok = updated.any(axis=1)
                # Si la biblioteca finita no admite las dos respuestas, se conserva la primera.
                conflicts += int((~ok).sum())
                alive[ids[ok]] = updated[ok]
                count[ids] += 1
        return self.finish(alive,count,conflicts,0,padding)

    def adaptive(self, wire, paid_prefix=False, limit=PACKETS):
        """Una actualización al terminar cada paquete de hasta catorce comparaciones."""
        alive = np.ones((N,SAMPLES),bool)
        count = np.zeros(N,int)
        heap = [(-self.root.gain[i], *self.root.at(i))
                for i in np.flatnonzero(self.root.gain>0)]
        heapq.heapify(heap)
        padded = 0
        paid = None
        check(limit in (PAID,PACKETS), "Presupuesto desconocido")
        for i in range(limit):
            current = [heapq.heappop(heap)[1:] for _ in range(min(len(heap),PER_WORD))]
            padded += PER_WORD-len(current)
            plan = np.array(current,np.int64).reshape(-1,3)
            answer = wire.batch(addresses(plan,self.center))[:len(plan)]
            if len(plan):
                ids, axis, threshold = plan.T
                candidates = self.signal[ids,axis] >= threshold[:,None]
                alive[ids] &= candidates == answer[:,None]
                count[ids] += 1
                updated = _batch_best(self.delta[ids],self.signal[ids],alive[ids])
                for j in np.flatnonzero(updated.gain>0):
                    heapq.heappush(heap,(-updated.gain[j],int(ids[j]),
                                        int(updated.axis[j]),int(updated.threshold[j])))
            if paid_prefix and i+1 == PAID:
                paid = self.finish(alive,count,0,0,padded)
        return self.finish(alive,count,0,0,padded), paid
