"""Fichas VFT1 para volver a los bytes de un archivo después de una edición.

La ficha es privada. Puede contener el original entero. SHA-256 comprueba la
integridad de los bytes, no la identidad de quien los creó ni su autenticidad.
"""
from hashlib import sha256
from hmac import compare_digest
from io import BytesIO
import os
from pathlib import Path
from struct import Struct
import tempfile
import zlib

import numpy as np
from PIL import Image


HEADER = Struct(">4sB3xII32s32s")
EXTRA = HEADER.size + 32
PAIR = Struct(">II")
MAX_FILE = 128 * 1024**2
MAX_PIXELS = 12_600_000
PNG = b"\x89PNG\r\n\x1a\n"
# Los modos 0 a 4 son portátiles. Los dos siguientes son opcionales.
METHODS = ("same", "original", "deflate", "xor-deflate", "splice",
           "png-rgb", "png-rgb-left")


def _check(data, limit=MAX_FILE):
    if type(data) is not bytes or len(data) > limit:
        raise ValueError("Se esperaban bytes dentro del límite permitido")


def _inflate(data, size):
    try:
        stream = zlib.decompressobj()
        result = stream.decompress(data, size + 1)
    except zlib.error as exc:
        raise ValueError("Datos comprimidos dañados") from exc
    if not stream.eof or stream.unused_data or stream.unconsumed_tail or len(result) != size:
        raise ValueError("Longitud o final de datos comprimidos incorrectos")
    return result


def _xor(data, reference):
    # Los bytes que exceden la longitud de la referencia quedan intactos.
    n = min(len(data), len(reference))
    out = bytearray(data)
    np.frombuffer(out, np.uint8, n)[:] ^= np.frombuffer(reference, np.uint8, n)
    return bytes(out)


def _splice(original, edited):
    # Preserva un prefijo y un sufijo comunes. Avanza por trozos para fotos grandes.
    n = min(len(original), len(edited))
    a = b = 0
    for step in (65536, 256, 1):
        while a + step <= n and original[a:a+step] == edited[a:a+step]:
            a += step
        while (a + b + step <= n and
               original[len(original)-b-step:len(original)-b] ==
               edited[len(edited)-b-step:len(edited)-b]):
            b += step
    return PAIR.pack(a, b) + original[a:len(original)-b]


def _rgb(data):
    # No se interpretan metadatos RAW, scripts, archivos animados ni nombres.
    if not data.startswith(PNG) or len(data) < 33 or data[12:16] != b"IHDR":
        raise ValueError("Se esperaba PNG")
    w, h = PAIR.unpack_from(data, 16)
    if not (w and h and w * h <= MAX_PIXELS and data[24:26] == b"\x08\x02"):
        raise ValueError("Se esperaba PNG RGB de ocho bits dentro del límite")
    try:
        with Image.open(BytesIO(data), formats=("PNG",)) as img:
            if img.size != (w, h) or img.mode != "RGB" or img.is_animated:
                raise ValueError("PNG incompatible")
            return np.array(img, dtype=np.uint8)
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("No se pudo leer el PNG") from exc


def _canonical(rgb):
    target = BytesIO()
    Image.fromarray(rgb).save(target, format="PNG", compress_level=6)
    return target.getvalue()


def _png_candidates(original, edited):
    if not (original.startswith(PNG) and edited.startswith(PNG)):
        return
    try:
        x, y = _rgb(original), _rgb(edited)
    except ValueError:
        return
    if x.shape != y.shape or _canonical(x) != original:
        return
    # Restas módulo 256. Una diferencia horizontal adicional favorece zonas lisas.
    delta = x - y
    yield 5, zlib.compress(delta.tobytes(), 9)
    delta[:, 1:] = delta[:, 1:] - delta[:, :-1]
    yield 6, zlib.compress(delta.tobytes(), 9)


def _candidates(original, edited, png):
    if original == edited:
        yield 0, b""
        return
    yield 1, original
    yield 2, zlib.compress(original, 6)
    yield 3, zlib.compress(_xor(original, edited), 6)
    yield 4, _splice(original, edited)
    if png:
        yield from _png_candidates(original, edited)


def _seal(method, original, edited, payload):
    prefix = HEADER.pack(b"VFT1", method, len(original), len(edited),
                         sha256(original).digest(), sha256(edited).digest())
    digest = sha256(prefix)
    digest.update(payload)
    return b"".join((prefix, payload, digest.digest()))


def _parse(ticket):
    _check(ticket, MAX_FILE + EXTRA)
    if len(ticket) < EXTRA:
        raise ValueError("Ficha truncada")
    magic, method, n, m, h0, h1 = HEADER.unpack_from(ticket)
    if (magic != b"VFT1" or method >= len(METHODS) or ticket[5:8] != bytes(3)
            or max(n, m) > MAX_FILE or len(ticket) > n + EXTRA):
        raise ValueError("Cabecera inválida o versión incompatible")
    if not compare_digest(sha256(memoryview(ticket)[:-32]).digest(), ticket[-32:]):
        raise ValueError("La ficha cambió")
    return method, n, m, h0, h1


def inspect_ticket(ticket):
    """Lee el encabezado comprobado sin reconstruir ni revelar el nombre del original."""
    method, n, m, h0, h1 = _parse(ticket)
    return dict(format="VFT1", method=METHODS[method], portable=method <= 4,
                original_bytes=n, edited_bytes=m, ticket_bytes=len(ticket),
                saved_bytes=n-len(ticket), original_sha256=h0.hex(), edited_sha256=h1.hex())


def restore(edited: bytes, ticket: bytes) -> bytes:
    """Entrega bytes únicamente después de validar ambas huellas y las longitudes."""
    _check(edited)
    method, n, m, h0, h1 = _parse(ticket)
    if len(edited) != m or not compare_digest(sha256(edited).digest(), h1):
        raise ValueError("La edición no coincide con la ficha")
    data = ticket[HEADER.size:-32]
    if method == 0:
        if data:
            raise ValueError("Se esperaban cero bytes de datos")
        result = edited
    elif method == 1:
        result = data
    elif method == 2:
        result = _inflate(data, n)
    elif method == 3:
        result = _xor(_inflate(data, n), edited)
    elif method == 4:
        if len(data) < PAIR.size:
            raise ValueError("Faltan límites")
        a, b = PAIR.unpack_from(data)
        if a+b > min(n, m) or a+b+len(data)-PAIR.size != n:
            raise ValueError("Intervalo imposible")
        result = edited[:a] + data[PAIR.size:] + edited[m-b:]
    else:
        image = _rgb(edited)
        delta = np.frombuffer(_inflate(data, image.size), np.uint8).reshape(image.shape)
        if method == 6:
            delta = np.cumsum(delta, axis=1, dtype=np.uint8)
        result = _canonical(image + delta)
    if len(result) != n or not compare_digest(sha256(result).digest(), h0):
        raise ValueError("La huella original no coincide. Verifica el entorno del codificador")
    return result


def make_ticket(original: bytes, edited: bytes, *, png=False, sizes=None) -> bytes:
    """Selecciona la ficha más corta del conjunto ensayado y la verifica al crearla.

    png=True habilita dos formatos dependientes del codificador PNG de Pillow.
    La opción predeterminada funciona sin volver a codificar imagen alguna.
    """
    _check(original)
    _check(edited)
    best = None
    for method, data in _candidates(original, edited, png):
        if sizes is not None:
            sizes[METHODS[method]] = EXTRA + len(data)
        if best is None or len(data) < len(best[1]):
            best = (method, data)
    ticket = _seal(best[0], original, edited, best[1])
    if restore(edited, ticket) != original:
        raise ArithmeticError("Prueba de vuelta fallida")
    return ticket


def read_limited(path, *, ticket=False):
    """Lectura acotada también si el archivo cambia de tamaño mientras se lee."""
    limit = MAX_FILE + (EXTRA if ticket else 0)
    source = Path(path)
    if not source.is_file() or source.stat().st_size > limit:
        raise ValueError("Se requiere un archivo normal dentro del límite")
    with source.open("rb") as stream:
        raw = stream.read(limit + 1)
    _check(raw, limit)
    return raw


def save_new(path, data):
    """Publica mediante enlace atómico en la misma carpeta sin reemplazar archivos."""
    dest = Path(path)
    if dest.is_symlink() or dest.exists():
        raise FileExistsError("El destino ya existe. Usa un nombre nuevo")
    fd, temp = tempfile.mkstemp(prefix=".vft-", dir=dest.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Si otro proceso creó el destino, link falla de forma segura.
        os.link(temp, dest)
    finally:
        os.unlink(temp)
