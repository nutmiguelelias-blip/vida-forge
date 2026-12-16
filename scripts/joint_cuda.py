"""Censo en GPU del índice circular y del archivo conjunto de 36 bits."""
from hashlib import sha256
from math import comb
import json
import time

CUDA = r"""
// Las cuatro filas son F2, F3, F4 y la cuenta previa P, todas exactas.
typedef unsigned long long U64;
typedef unsigned int U32;
const U64 INVALIDO = ~0ULL;
const U32 W = 33554176U;
const U64 N = 9ULL << 32;

__device__ __forceinline__ U64 cdf(const U64* f, int s) {
    return s < 0 ? 0ULL : f[s];
}

__device__ __forceinline__ U64 medir(U32 x, U32 k, const U64* tabla) {
    int a = x & 255, b = (x >> 8) & 255, c = (x >> 16) & 255, d = x >> 24;
    int s = a+b+c+d;
    const U64 *f2 = tabla, *f3 = tabla+1024, *f4 = tabla+2048;
    U64 r = cdf(f4,s-1) + f3[s] - f3[s-a] + f2[s-a] - f2[c+d];
    r += c - (c+d > 255 ? c+d-255 : 0);
    return ((3*(r%W) + k%3) << 10) | (s + k/3);
}

__device__ __forceinline__ U64 juntar(U64 lectura, const U64* tabla) {
    // Codificador de archivo. Solo ve los dos campos ruidosos recién medidos.
    U32 t = lectura & 1023;
    U64 y = lectura >> 10;
    if (t > 1022 || y >= 3ULL*W) return INVALIDO;
    U64 lo = cdf(tabla+2048, (int)t-3);
    U64 off = (y/3 + W - lo%W) % W;
    if (lo + off >= tabla[2048+t]) return INVALIDO;
    return 3*(tabla[3072+t] + off) + y%3;
}

__device__ __forceinline__ U64 separar(U64 valor, const U64* tabla) {
    if (valor >= N) return INVALIDO;
    U64 pos = valor/3;
    const U64* p = tabla+3072;
    int t = 0;
    for (int bit=512; bit; bit >>= 1)
        if (p[t+bit] <= pos) t += bit;
    U64 r = cdf(tabla+2048,t-3) + (pos - p[t]);
    return ((3*(r%W) + valor%3) << 10) | (U32)t;
}

__device__ __forceinline__ int primero(int s, U64& resto, const U64* f) {
    int a = 0;
    U64 objetivo = f[s] - resto;
    for (int bit=128; bit; bit >>= 1)
        if (cdf(f,s-a-bit) >= objetivo) a += bit;
    resto -= f[s] - f[s-a];
    return a;
}

__device__ __forceinline__ U64 reconstruir(U64 w, const U64* tabla) {
    if (w == INVALIDO) return INVALIDO;
    const U64* f4 = tabla+2048;
    int t = w & 1023;
    U64 low = cdf(f4,t-3);
    U64 r = low + (((w>>10)/3 + W - low%W) % W);
    if (r >= f4[t]) return INVALIDO;
    int s = t - (r < cdf(f4,t-1)) - (r < cdf(f4,t-2));
    r -= cdf(f4,s-1);
    U32 a = primero(s,r,tabla+1024);
    U32 b = primero(s-a,r,tabla);
    int h = s-a-b;
    U32 c = (h>255 ? h-255 : 0) + (U32)r;
    U32 d = h-c;
    if (c>255 || d>255) return INVALIDO;
    return a | (b<<8) | (c<<16) | (d<<24);
}

extern "C" __global__ void sensor(U64* medidas, U32 inicio, U32 n, const U64* tabla) {
    U32 i = blockIdx.x*blockDim.x + threadIdx.x;
    if (i >= n) return;
    U64 base = medir(inicio+i,0,tabla);
    for (U32 k=0; k<9; ++k)
        medidas[n*k+i] = base + ((k%3)<<10) + k/3;
}
extern "C" __global__ void archivar(const U64* medidas, U64* fichero, const U64* tabla) {
    U32 i = blockIdx.x*blockDim.x + threadIdx.x;
    fichero[i] = juntar(medidas[i],tabla);
}
extern "C" __global__ void abrir(const U64* fichero, U64* copia, const U64* tabla) {
    U32 i = blockIdx.x*blockDim.x + threadIdx.x;
    copia[i] = separar(fichero[i],tabla);
}
extern "C" __global__ void lector(const U64* copia, U64* imagen, const U64* tabla) {
    U32 i = blockIdx.x*blockDim.x + threadIdx.x;
    imagen[i] = reconstruir(copia[i],tabla);
}
extern "C" __global__ void juez(const U64* medidas, const U64* copia, const U64* imagen,
                                const U64* fichero, U64* cuentas, U32 inicio, U32 n) {
    U32 i = blockIdx.x*blockDim.x + threadIdx.x;
    U32 k = i/n;
    U32 x = inicio + i%n;
    int s = (x & 255) + ((x>>8)&255) + ((x>>16)&255) + (x>>24);
    int total = __syncthreads_count(true);
    int perdida = __syncthreads_count(medidas[i] != copia[i] || fichero[i] >= N);
    int fallo = __syncthreads_count(imagen[i] != x);
    int canal = __syncthreads_count((medidas[i]&1023) != s+k/3 ||
                                     (medidas[i]>>10)%3 != k%3 || (medidas[i]>>10) >= 3ULL*W);
    if (threadIdx.x == 0) {
        atomicAdd(cuentas + k, (U64)total);
        if (perdida) atomicAdd(cuentas + k+9, (U64)perdida);
        if (fallo) atomicAdd(cuentas + k+18, (U64)fallo);
        if (canal) atomicAdd(cuentas + k+27, (U64)canal);
    }
}
"""


def cumulative(d, s):
    """Cuenta por inclusión y exclusión, sin la convolución del sensor NumPy."""
    return sum((-1)**k * comb(d,k)*comb(s-256*k+d,d)
               for k in range(d+1) if s >= 256*k)


def table():
    rows = [[cumulative(d,s) for s in range(1024)] for d in (2,3,4)]
    rows.append([sum(cumulative(4,s-i) for i in (1,2,3)) for s in range(1024)])
    assert rows[3][0] == 0 and rows[3][-1] == 3*2**32
    assert max(b-a for a,b in zip(rows[3],rows[3][1:])) == 33554176
    return rows


def run(*, bits=32, chunk_bits=21, seconds=420, t4=False):
    """En la GPU se usan contenedores de 64 bits para enteros de 36 y 37 bits."""
    import numpy as np
    import cupy as cp
    if not 8 <= chunk_bits <= min(23,bits) or bits > 32:
        raise ValueError("Entre 8 y 32 bits, máximos lotes de 23 bits.")
    start = time.perf_counter()
    dev = cp.cuda.runtime.getDeviceProperties(0)
    name = dev["name"]
    if isinstance(name,bytes):
        name = name.decode()
    if t4 and "T4" not in name:
        raise RuntimeError("Se requiere la T4 de la prueba.")
    module = cp.RawModule(code=CUDA, options=("--std=c++11",))
    emit, pack, unpack, recover, audit = [module.get_function(k)
        for k in ("sensor","archivar","abrir","lector","juez")]
    lut = cp.array(table(),dtype=cp.uint64)
    n = 1 << chunk_bits
    total = 1 << bits
    width = (256,)
    grid = (9*n//256,)
    wire, data, copy, image = [cp.empty(n*9,dtype=cp.uint64) for _ in range(4)]
    count = cp.zeros(36,dtype=cp.uint64)
    probes = {}
    for first in range(0,total,n):
        params = (np.uint32(first),np.uint32(n))
        emit((n//256,),width,(wire,*params,lut))
        pack(grid,width,(wire,data,lut))
        unpack(grid,width,(data,copy,lut))
        recover(grid,width,(copy,image,lut))
        audit(grid,width,(wire,copy,image,data,count,*params))
        if first in (0, total//2, total-n):
            for j in (0, n//2, n-1):
                probes[str(first+j)] = data[j::n].get().tolist()
        if (first//n) % 16 == 0:
            cp.cuda.Stream.null.synchronize()
            if time.perf_counter()-start > seconds:
                raise TimeoutError("Censo interrumpido. No implica cobertura total.")
    ct = count.get().tolist()
    elapsed = round(time.perf_counter()-start,6)
    assert ct[:9] == [total]*9, ct
    return dict(gpu=name,cuda=cp.cuda.runtime.runtimeGetVersion(),cupy=cp.__version__,
                driver=cp.cuda.runtime.driverGetVersion(),numpy=np.__version__,
                device_bytes=int(dev["totalGlobalMem"]),kernel=sha256(CUDA.encode()).hexdigest(),
                chunk=n,elapsed_s=elapsed,entered=ct[:9],pair_errors=ct[9:18],
                mismatch=ct[18:27],wire_errors=ct[27:36],cases=sum(ct[:9]),probes=probes)


if __name__ == "__main__":
    print(json.dumps(run(),sort_keys=True))
