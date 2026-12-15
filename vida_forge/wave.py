"""G34. Preguntas de magnitud y signo, con costes separados de luz y transporte.

El receptor usa tres contrastes de suma cero por bloque y un contexto aprendido
en siete imágenes de desarrollo. Solo el simulador óptico recibe la referencia.
"""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from .sequence import N, prediction, check
from .window_policy import constrain, named_seed, pack, unpack
from .windows import blocks, image

H = np.array([[1.,-1,1,-1],[1.,1,-1,-1],[1.,-1,-1,1]])
FULL = 14336
SHORT = 840
PER_PACKET = 14
LIGHT = 4096


@dataclass(frozen=True)
class Mode:
    plan: str = "adaptive"
    detector: str = "wave"
    visibility: float = 1.
    detections: float = LIGHT
    explicit: bool = False
    extra_seeds: bool = False

    @property
    def count(self):
        return SHORT if self.explicit else FULL

    @property
    def first(self):
        return {"fixed":0,"pair":self.count//2,"adaptive":3*self.count//4}[self.plan]

    def budget(self):
        answer = (self.count//14)*16
        reverse = 18*self.count if self.explicit else 0
        used = answer//8
        if self.explicit:
            used += sum((18*m+7)//8 for m in (self.first,self.count-self.first))
        check(used<=2048 and self.first%14==0 and self.count%14==0,"Coste fuera del canal")
        return dict(first_bits=30*N,flags=self.first,signs=self.count-self.first,
                    answer_bits=answer,return_bits=reverse,extra_bytes=used,
                    alignment_bits=8*used-answer-reverse,spare_bits=16384-8*used,
                    bytes=61440+used,expected_counts=float(self.detections*self.count),
                    comparison=self.detector,visibility=self.visibility,
                    mean_per_query=float(self.detections))

    def seed(self, rid, draw):
        name = ("extra"+str(5171+draw) if self.extra_seeds else "2passes"+str(draw))
        return named_seed(name,rid)


MODES = {
    "wave":Mode(),
    "classic":Mode(detector="direct"),
    "sign":Mode(plan="fixed",detector="direct"),
    "pair":Mode(plan="pair"),
    "oracle":Mode(detector="oracle",detections=0),
    "v999":Mode(visibility=.999),
    "v995":Mode(visibility=.995),
    "v99":Mode(visibility=.99),
    "v98":Mode(visibility=.98),
    "v95":Mode(visibility=.95),
    "v50":Mode(visibility=.5),
    "v0":Mode(visibility=0),
    "count2048":Mode(detections=2048),
    "count1024":Mode(detections=1024),
    "count512":Mode(detections=512),
    "count128":Mode(detections=128),
    "count64":Mode(detections=64),
    "classic512":Mode(detector="direct",detections=512),
    "paid_wave":Mode(explicit=True),
    "paid_equal_light":Mode(explicit=True,detections=LIGHT*FULL/SHORT),
    "extra_wave":Mode(extra_seeds=True),
    "extra_direct":Mode(detector="direct",extra_seeds=True),
}
DRAWS = tuple((k,j) for k,mode in MODES.items()
              for j in range(1 if mode.detector=="oracle" else 3))


def components(x):
    return blocks(x).reshape(-1,3,4).sum(1,dtype=float)


def contrast_fractions(x):
    # El valor 1/2 en un bloque vacío es un convenio público de esta simulación.
    t = components(x)
    s = t.sum(1)
    p = (t @ (H.T*.5+.5))/np.maximum(1,s[:,None])
    p[s==0] = .5
    return np.repeat(s,3),p.ravel()


def features(y):
    a = y.astype(float)/4
    z = np.pad(a,((1,1),(1,1),(0,0)),mode="reflect")
    d = np.array([z[i:i+128,j:j+128] for i in range(3) for j in range(3)])-a[None]
    u,b,c,e,_,g,h,j,k = d.mean(-1)
    v = np.sqrt((d*d).mean(axis=(0,-1)))
    values = [v,b-j,e-g,e+g,b+j,c+h-k-u,c-u,k-h,h-u,k-c,g,e,b,j,
              abs(g)+abs(e),abs(b)+abs(j),a.mean(-1),255-a.mean(-1)]
    zz = np.log1p(np.abs(np.stack(values,axis=-1)))
    return np.concatenate([np.ones((128,128,1)),zz,zz**2/5],axis=-1).reshape(N,-1)


@dataclass
class Calibration:
    weights: np.ndarray
    scale_model: np.ndarray
    quantiles: np.ndarray
    levels: np.ndarray

    @classmethod
    def fit(cls, weights, samples):
        design, targets = [],[]
        for x,y in samples:
            base = prediction(y,weights)
            design.append(features(y))
            targets.append(np.abs((components(x)-components(base)) @ H.T / 12))
        check(len(design)==7,"Se necesitan exactamente siete escenas de desarrollo")
        xx,dd = np.vstack(design),np.vstack(targets)
        w = np.linalg.solve(xx.T @ xx + np.eye(xx.shape[1]), xx.T @ np.log(1+dd))
        sc = np.expm1(xx @ w)
        edges = np.quantile(sc,np.linspace(0,1,41),axis=0)
        levels = np.empty((3,40,2),float)
        for j in range(3):
            pos = np.searchsorted(edges[1:-1,j],sc[:,j])
            for k in range(40):
                d = dd[pos==k,j]
                if len(d)<10:
                    d = dd[:,j]
                hi = d[d>1.2*d.mean()]
                levels[j,k] = d.mean(),hi.mean() if hi.size else d.mean()
        return cls(weights,w,edges,levels)

    def amplitudes(self,y):
        sc = np.expm1(features(y) @ self.scale_model)
        return np.stack([self.levels[j,np.searchsorted(self.quantiles[1:-1,j],sc[:,j])]
                         for j in range(3)],axis=1).reshape(-1,2)

    def digest(self):
        h = sha256(self.weights.astype("<i8").tobytes())
        for a in (self.scale_model,self.quantiles,self.levels):
            h.update(a.astype("<f8").tobytes())
        return h.hexdigest()


def reply_bits(answer,noise):
    # Las 14 decisiones ocupan los bits de menor a mayor peso del índice.
    n = len(answer)
    check(n%PER_PACKET==0 and answer.dtype==bool and len(noise)*14==n
          and np.all(np.abs(noise)<=1),"Respuesta o error inválido")
    idx = answer.reshape(-1,14) @ (1<<np.arange(14))
    return (3*idx+1+noise).astype(">u2").tobytes()


def read_bits(data):
    check(len(data)%2==0,"Falta un byte")
    idx = np.frombuffer(data,dtype=">u2").astype(int)//3
    check((idx<16384).all(),"Símbolo no asignado")
    return ((idx[:,None]>>np.arange(14))&1).astype(bool).ravel()


def encode_requests(ix,noise):
    check(np.all((ix>=0)&(ix<3*N)) and np.all(np.abs(noise)<=1)
          and ix.shape==noise.shape,"Pregunta inválida")
    return pack(3*ix+1+noise,18)


def read_requests(raw,count):
    ix = unpack(raw,(count,),18)//3
    check(np.all(ix<3*N),"Dirección no asignada")
    return ix


def render(start,coeff,y):
    change = (coeff.reshape(N,3) @ H).reshape(128,128,1,4)
    z = image(np.clip(blocks(start).astype(float)+change,0,255))
    return constrain(z,y)


class Protocol:
    """El orden solo emplea la suma recibida y la calibración, nunca el original."""
    def __init__(self,y,calibration):
        self.y = y
        self.base = prediction(y,calibration.weights)
        self.s,self.q = contrast_fractions(self.base)
        self.amp = calibration.amplitudes(y)
        self.order = np.argsort(-self.amp[:,0],kind="stable")
        context = sha256(y.astype("<i2").tobytes()).hexdigest()[:24]
        self.noise = np.random.default_rng(named_seed("protected",context)).integers(-1,2,1024)
        self.reverse = np.random.default_rng(named_seed("reverse-g34",context)).integers(-1,2,SHORT)

    def run(self, mode, *, ask=None, payload=None):
        """En recepción solo se conocen y y los bytes. Se recomputa cada índice."""
        check((ask is None)!=(payload is None),"Necesitamos exactamente una fuente de decisiones")
        budget = mode.budget()
        n,k = mode.count,mode.first
        if payload is not None:
            check(len(payload)==budget["extra_bytes"],"No coincide el coste de los dos sentidos")
        response,back = bytearray(),bytearray()
        plan = sha256()

        def request(ix,offset,magnitude):
            # Se cobra por separado el redondeo a bytes de las dos rondas.
            # La primera ya debe haberse recibido para poder decidir la segunda.
            length = len(ix)
            check(length%14==0 and len(np.unique(ix))==length, "Selección de posiciones inválida")
            plan.update(ix.astype("<u2").tobytes())
            if mode.explicit:
                if payload is not None:
                    start = budget["answer_bits"]//8 + len(back)
                    tape = payload[start:start+(length*18+7)//8]
                else:
                    tape = encode_requests(ix,self.reverse[offset:offset+length])
                reverse = read_requests(tape,length)
                check(np.array_equal(ix,reverse),"La dirección recibida no coincide")
                back.extend(tape)
                ix = reverse
            if ask is None:
                raw = payload[offset//7:(offset+length)//7]
            else:
                # La comparación se conoce por el calendario, la dirección y el contexto.
                threshold = 6*1.2*self.amp[ix,0]/np.maximum(self.s[ix],1)
                answer = ask(ix,offset,magnitude,threshold,self.q[ix])
                raw = reply_bits(answer,self.noise[offset//14:(offset+length)//14])
            observed = read_bits(raw)
            if ask is not None:
                check(np.array_equal(observed,answer),"Cambió un símbolo comunicado")
            response.extend(raw)
            return observed

        if k==0:
            chosen = self.order[:n]
            strength = self.amp[chosen,0]
            hot_count=0
        else:
            first = self.order[:k]
            flag = request(first,0,True)
            hot_count = int(flag.sum())
            if mode.plan=="pair":
                chosen = first
                strength = self.amp[chosen,1]*flag
            else:
                keep = first[flag][:(n-k)]
                rest = self.order[k:n-len(keep)]
                chosen = np.r_[keep,rest]
                strength = np.r_[self.amp[keep,1],self.amp[rest,0]]
        signs = request(chosen,k,False)
        coeff = np.zeros(3*N)
        coeff[chosen]=(2.*signs-1.)*strength
        raw = bytes(response+back)
        check(len(raw)==budget["extra_bytes"],"Precio de intercambio incorrecto")
        if payload is not None:
            check(raw==payload,"Reproducción incompleta")
        z = render(self.base,coeff,self.y)
        info = dict(requests=plan.hexdigest(),hot=hot_count,active=int(np.count_nonzero(coeff)),
                    positions=int(np.unique(chosen//3).size))
        return z,raw,info


class Sensor:
    """Pista artificial determinada por el original y una fuente aleatoria reproducible."""
    def __init__(self,x):
        _,self.p=contrast_fractions(x)

    def probe(self,mode,seed):
        rng=np.random.default_rng(seed)
        counts=(np.zeros(mode.count,int) if mode.detector=="oracle"
                else rng.poisson(mode.detections,mode.count))
        def ask(ix,offset,magnitude,threshold,q):
            p=self.p[ix]
            n=counts[offset:offset+len(ix)]
            # El modelo de dos modos se usa únicamente en la lectura de magnitud.
            mix_mode=magnitude and mode.detector=="wave"
            if mix_mode:
                mix=np.sqrt(p*(1-p)*q*(1-q))
                prop=(np.sqrt(p*(1-q))-np.sqrt((1-p)*q))**2+2*(1-mode.visibility)*mix
                bg=2*(1-mode.visibility)*q*(1-q)
                cut=np.clip(bg+threshold**2/np.maximum(4*q*(1-q),.001),0.,1.)
            else:
                prop=p
            if mode.detector=="oracle":
                observed=prop
            else:
                hits=rng.binomial(n,np.clip(prop,0,1))
                observed=hits/np.maximum(1,n)
            if mix_mode:
                return observed>cut
            if magnitude:
                return abs(observed-q)>threshold
            return observed>=q
        return ask,int(counts.sum())
