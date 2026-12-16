"""Barrido de dos lecturas con ruido entero. Requiere CUDA y CuPy, sin fotos."""
from hashlib import sha256
import json
import time

CUDA = r"""
// Cada palabra de salida lleva S+1 en 10 bits e Y+1 en los 27 siguientes.
// Los errores llegan antes de sumar ese uno. No se recortan los extremos.
typedef unsigned long long U64;
typedef unsigned int U32;

__device__ __forceinline__ U64 lectura(U32 x, U32 k) {
    int a = x & 255, b = (x >> 8) & 255, c = (x >> 16) & 255, d = x >> 24;
    int s = a + b + c + d;
    int y = 3*a + 1146*b + 2307*c + 443523*d;
    return ((U64)(y + k%3) << 10) | (s + k/3);
}

__device__ __forceinline__ U64 leer(U64 palabra) {
    // El receptor recibe exclusivamente la palabra. El centinela es 2^32.
    const U64 invalido = 1ULL << 32;
    if ((palabra >> 10) >= 113979648ULL || (palabra & 1023) > 1022)
        return invalido;
    int u = (int)(palabra >> 10) / 3;
    int v = u - (int)(palabra & 1023) + 2;
    if (v < 0) return invalido;
    int z = v / 3, s = u - 3*z;
    // z = 49280*d + 127*b + 256*c, con 0 <= resto <= 97665.
    // Este cociente alternativo no usa la suma para acotar d.
    int hi = z / 49280;
    U64 valor = invalido;
    int aceptados = 0;
    for (int t = 0; t < 2; ++t) {
        int d = hi - t, r = z - 49280*d;
        int b = (127*(r & 255)) & 255;
        int c = (r - 127*b) / 256, a = s - b - c - d;
        if ((U32)d <= 255 && (U32)c <= 255 && (U32)a <= 255 &&
            r == 127*b + 256*c) {
            valor = (U32)a | ((U32)b << 8) | ((U32)c << 16) | ((U32)d << 24);
            ++aceptados;
        }
    }
    return aceptados == 1 ? valor : invalido;
}

extern "C" __global__ void emitir(U64* medidas, U32 inicio, U32 n) {
    U32 i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < 9*n) medidas[i] = lectura(inicio + i%n, i/n);
}

extern "C" __global__ void recibir(const U64* medidas, U64* salida, U32 longitud) {
    U32 i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < longitud) salida[i] = leer(medidas[i]);
}

extern "C" __global__ void auditar(const U64* medidas, const U64* salida,
                                    U64* conteo, U32 inicio, U32 n) {
    U32 i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= 9*n) return;
    U32 k = i/n, x = inicio + i%n;
    int a = x & 255, b = (x >> 8) & 255, c = (x >> 16) & 255, d = x >> 24;
    int s = a+b+c+d, z = 127*b + 256*c + 49280*d;
    U64 w = medidas[i];
    bool canal = (w & 1023) == (U64)(s + k/3) &&
                 (w >> 10) == (U64)(3*(s + 3*z) + k%3);
    // n es múltiplo del tamaño del bloque. Se cuenta cada hilo una vez.
    int total = __syncthreads_count(true);
    int mal = __syncthreads_count(salida[i] != (U64)x);
    int invalida = __syncthreads_count(!canal);
    if (threadIdx.x == 0) {
        atomicAdd(conteo + k, (U64)total);
        if (mal) atomicAdd(conteo + 9 + k, (U64)mal);
        if (invalida) atomicAdd(conteo + 18 + k, (U64)invalida);
    }
}
"""


def run(*, bits=32, chunk_bits=21, seconds=240, t4=False):
    """La prueba completa recorre los cuatro bytes. Un prefijo sirve de diagnóstico."""
    import numpy as np
    import cupy as cp
    if not 8 <= chunk_bits <= min(24,bits) <= 24 or bits > 32:
        raise ValueError("Usa entre 8 y 32 bits y lotes de hasta 24 bits.")
    start = time.perf_counter()
    dev = cp.cuda.runtime.getDeviceProperties(0)
    name = dev["name"]
    if isinstance(name,bytes):
        name = name.decode()
    if t4 and "T4" not in name:
        raise RuntimeError("Se requiere la T4 de la prueba.")
    module = cp.RawModule(code=CUDA, options=("--std=c++11",))
    emit, receive, audit = [module.get_function(k) for k in ("emitir","recibir","auditar")]
    n = 1 << chunk_bits
    total = 1 << bits
    width = 256
    grid = (9*n//width,)
    wire = cp.empty(n*9,dtype=cp.uint64)
    out = cp.empty_like(wire)
    count = cp.zeros(27,dtype=cp.uint64)
    # Controles de extremos y una colisión fuera de la garantía.
    check = cp.array([0, 3 << 10 | 1, 113979647 << 10 | 1022, 1023, 1 << 37],dtype=cp.uint64)
    receive((1,),(width,),(check,out,np.uint32(len(check))))
    sentinels = out[:len(check)].get().tolist()
    assert sentinels == [0,1,2**32-1,2**32,2**32], sentinels
    for first in range(0,total,n):
        params = (np.uint32(first),np.uint32(n))
        emit(grid,(width,),(wire,*params))
        receive(grid,(width,),(wire,out,np.uint32(9*n)))
        audit(grid,(width,),(wire,out,count,*params))
        if (first//n) % 16 == 0:
            cp.cuda.Stream.null.synchronize()
            if time.perf_counter()-start > seconds:
                raise TimeoutError("Se agotó el tiempo. No afirmar cobertura total.")
    ct = count.get().tolist()
    seconds_used = round(time.perf_counter()-start,6)
    assert ct[:9] == [total]*9, ct
    return dict(gpu=name,cuda=cp.cuda.runtime.runtimeGetVersion(),cupy=cp.__version__,
                driver=cp.cuda.runtime.driverGetVersion(),numpy=np.__version__,
                device_bytes=int(dev["totalGlobalMem"]),kernel=sha256(CUDA.encode()).hexdigest(),
                chunk=n,elapsed_s=seconds_used,entered=ct[:9],mismatch=ct[9:18],
                wire_errors=ct[18:],cases=sum(ct[:9]),controls=sentinels)


if __name__ == "__main__":
    print(json.dumps(run(),sort_keys=True))
