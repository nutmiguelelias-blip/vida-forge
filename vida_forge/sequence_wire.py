"""Canal binario de las preguntas secuenciales. Un ruido por campo entero."""
from hashlib import sha256

import numpy as np

from .sequence import N, AXES, PER_WORD, PACKETS, PAID, check
from .window_policy import named_seed

SKIP = np.array((0,0,8191),np.int64)
REPEAT = np.array((0,1,8191),np.int64)


def query_codes(requests):
    """14 bits de posición + 4 de dirección + 14 de corte con desplazamiento."""
    i, j, t = requests.astype(np.int64).T
    check(np.all((i>=0)&(i<N)) and np.all((j>=0)&(j<len(AXES)))
          and np.all((t>=-8192)&(t<=8191)), "Pregunta fuera de rango")
    return (i << 18) | (j << 14) | (t+8192)


def from_codes(words):
    return np.column_stack((words>>18, (words>>14)&15, (words&16383)-8192))


def protected_return(plan, key):
    """Materializar el canal opcional de vuelta para las primeras 33 tandas."""
    codes = query_codes(plan)
    noise = np.random.default_rng(named_seed("return",key)).integers(-1,2,len(plan))
    readings = 3*codes+1+noise
    check(np.all(readings < (1<<34)), "Desborde de retorno")
    bits = np.arange(33,-1,-1)
    data = np.packbits(((readings[:,None]>>bits)&1).astype(np.uint8)).tobytes()
    check(len(data)*8+16*PAID<=16384, "Se superó un bit medio")
    return data


def read_return(data, n):
    check(len(data)==(34*n+7)//8, "Longitud de retorno inválida")
    raw = np.unpackbits(np.frombuffer(data,np.uint8))
    check(not raw[n*34:].any(), "Relleno de retorno no nulo")
    stored = raw[:n*34].reshape(n,34) @ (1 << np.arange(33,-1,-1))
    check(np.all(stored//3 < (1<<32)), "Código de retorno sin asignar")
    return from_codes(stored//3)


class Dialogue:
    """El receptor revela la siguiente lista antes de leer el paquete de respuestas.

    En reproducción se suministran solamente los bytes transmitidos. El modo
    de adquisición acepta un oráculo que devuelve decisiones binarias.
    """

    def __init__(self, key, *, oracle=None, data=None):
        check((oracle is None) != (data is None), "Se necesita emisor o transcripción")
        if data is not None:
            check(len(data)==2*PACKETS, "Se necesitan 1 024 campos")
        self.key = key
        self.data = bytearray() if oracle is not None else data
        self.oracle = oracle
        self.addresses = []
        self.replay = []
        self.digest = sha256()
        self.position = 0
        self.noise = np.random.default_rng(named_seed("reply",key)).integers(-1,2,PACKETS)

    def series(self, requests, count):
        n = count*PER_WORD
        check(count>0 and self.position+count<=PACKETS and len(requests)<=n, "Presupuesto de envío")
        plan = np.empty((n,3),np.int64)
        plan[:len(requests)] = requests
        plan[len(requests):] = SKIP
        self.digest.update(query_codes(plan).astype("<u4").tobytes())
        save_count = max(0,min(count,PAID-self.position))
        if save_count:
            self.addresses.append(plan[:save_count*PER_WORD].copy())
        first, last = self.position, self.position+count
        if self.oracle is not None:
            # El emisor recibe preguntas completas. No transmite residuos adicionales.
            reply = np.asarray(self.oracle(plan.copy()))
            check(reply.dtype==bool and reply.shape==(n,), "El oráculo debe responder con bits")
            ids = np.sum(reply.reshape(count,PER_WORD) << np.arange(PER_WORD),axis=1)
            noisy = 3*ids+1+self.noise[first:last]
            self.data.extend(noisy.astype(">u2").tobytes())
        observed = np.frombuffer(self.data[2*first:2*last],dtype=">u2").astype(np.int64)
        values = observed//3
        check(np.all(values < (1<<PER_WORD)), "Mensaje no asignado")
        actual = ((values[:,None] >> np.arange(PER_WORD)) & 1).astype(bool).ravel()
        check(not actual[(plan[:,2]==8191)&(plan[:,1]==0)].any(), "Acción en un campo reservado")
        if self.oracle is not None:
            check(np.array_equal(actual,reply), "Un error cambió la decisión")
        self.replay.append((plan,actual.copy()))
        self.position = last
        return actual

    def batch(self, requests):
        return self.series(requests,1)

    def same_sum(self, step, y):
        check(step==self.position and y.shape==(128,128,3), "Reloj de diálogo inválido")
        # Pregunta redundante anunciada de antemano. El registro digital se conserva.
        questions = np.tile(REPEAT,(PER_WORD,1))
        questions[:,0] = step*PER_WORD + np.arange(PER_WORD)
        bits = self.batch(questions)
        known = (y.reshape(N,3)[questions[:,0],0] & 1).astype(bool)
        return bits ^ known

    def agreement(self, result):
        """¿El RGB redondeado sigue respondiendo como el sensor binario?"""
        from .windows import blocks
        cube = blocks(result).reshape(N,12).astype(np.int32)
        plan = np.vstack([p for p,_ in self.replay])
        answer = np.concatenate([a for _,a in self.replay])
        valid = plan[:,2] != 8191
        loc,axis,cut = plan[valid].T
        signal = np.einsum("ij,ij->i",cube[loc],AXES[axis],dtype=np.int32)
        bad = (signal >= cut) != answer[valid]
        return dict(checked=len(cut), inconsistent=int(bad.sum()),
                    inconsistent_blocks=len(np.unique(loc[bad])))

    def finish(self):
        check(self.position==PACKETS and len(self.data)==2048, "Transcripción incompleta")
        return bytes(self.data),self.digest.hexdigest()

    def charged(self):
        addresses = np.vstack(self.addresses)
        check(len(addresses)==PAID*PER_WORD, "Tramo de pago incompleto")
        back = protected_return(addresses,self.key)
        check(np.array_equal(read_return(back,len(addresses)),addresses), "El retorno cambió preguntas")
        return back,bytes(self.data[:2*PAID])


class PaidDialogue(Dialogue):
    """Reproducir exclusivamente las consultas bidireccionales que caben en el canal."""
    def __init__(self, key, back, received):
        check(len(received)==2*PAID, "Tamaño de la respuesta pagada incorrecto")
        self.plan = read_return(back,PAID*PER_WORD).reshape(PAID,PER_WORD,3)
        # No se acepta ningún byte de la parte no pagada.
        super().__init__(key, data=received + bytes(2*(PACKETS-PAID)))
        self.data = received

    def batch(self, requests):
        check(self.position<PAID, "Se acabaron los bits de retorno")
        paid = self.plan[self.position]
        check(np.array_equal(paid[:len(requests)],requests)
              and np.all(paid[len(requests):]==SKIP), "Consulta distinta de la cobrada")
        return super().batch(requests)

    def finish(self):
        check(self.position==PAID and len(self.data)==2*PAID, "Faltan respuestas pagadas")
        return bytes(self.data),self.digest.hexdigest()
