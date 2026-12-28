import os
from contextlib import contextmanager
from pathlib import Path
from struct import Struct
from tempfile import NamedTemporaryFile
from zlib import crc32

from src.algorithms.hybrid import (
    comprimir_hibrido,
    comprimir_huffman,
    descomprimir_hibrido,
    descomprimir_huffman,
)
from src.algorithms.lz77 import comprimir_lz77, descomprimir_lz77

METODOS = {
    1: ("Huffman canónico", comprimir_huffman, descomprimir_huffman),
    2: ("LZ77", comprimir_lz77, descomprimir_lz77),
    3: ("Híbrido adaptativo", comprimir_hibrido, descomprimir_hibrido),
}
BLOQUE = 65536
CAB = Struct(">4sBBQH")
REG = Struct(">III")
CRC = Struct(">I")


def leer(f, n):
    datos = f.read(n)
    if len(datos) != n:
        raise ValueError("Archivo .clab incompleto.")
    return datos


def cabecera(f):
    inicio = leer(f, CAB.size)
    firma, version, metodo, total, n = CAB.unpack(inicio)
    if firma != b"CLAB" or version != 1 or metodo not in METODOS or not 1 <= n <= 1024:
        raise ValueError("Formato o versión de CompressLab no válidos.")
    nombre = leer(f, n)
    if leer(f, 4) != CRC.pack(crc32(inicio + nombre)):
        raise ValueError("Cabecera dañada.")
    nombre = nombre.decode("utf8")
    if (
        os.path.isreserved(nombre)
        or nombre in (".", "..")
        or "/" in nombre
        or "\\" in nombre
    ):
        raise ValueError("Nombre de archivo inválido.")
    return nombre, metodo, total


@contextmanager
def salida(destino):
    destino = Path(destino)
    if destino.exists():
        raise FileExistsError("El destino ya existe. Elige otro nombre.")
    tmp = NamedTemporaryFile(dir=destino.parent, delete=False)
    ruta = Path(tmp.name)
    try:
        with tmp:
            yield tmp
        if os.name == "nt":
            ruta.rename(destino)
        else:
            os.link(ruta, destino)
    finally:
        ruta.unlink(missing_ok=True)


def procesar(origen, destino, metodo=None, progreso=lambda valor: None):
    """Con método comprime. Sin método recupera según la cabecera."""
    origen = Path(origen)
    comprimir = metodo is not None
    with origen.open("rb") as f, salida(destino) as out:
        if comprimir:
            total = os.fstat(f.fileno()).st_size
            nombre = origen.name.encode("utf8")
            inicio = CAB.pack(b"CLAB", 1, metodo, total, len(nombre)) + nombre
            out.write(inicio + CRC.pack(crc32(inicio)))
        else:
            _, metodo, total = cabecera(f)
        etiqueta, codificar, decodificar = METODOS[metodo]
        hechos = 0
        while hechos < total:
            n = min(BLOQUE, total - hechos)
            if comprimir:
                original = leer(f, n)
                flujo = codificar(original)
                out.write(REG.pack(len(flujo), crc32(flujo), crc32(original)))
                out.write(flujo)
            else:
                largo, control, esperado = REG.unpack(leer(f, REG.size))
                if not 1 <= largo <= 2 * n + 1024:
                    raise ValueError("Longitud de bloque inválida.")
                flujo = leer(f, largo)
                if crc32(flujo) != control:
                    raise ValueError("Bloque dañado.")
                original = decodificar(flujo, limite=n)
                if len(original) != n or crc32(original) != esperado:
                    raise ValueError("Falló la verificación de integridad.")
                out.write(original)
            hechos += n
            progreso(hechos * 100 // total)
        if f.read(1):
            raise ValueError("Datos adicionales inesperados.")
        entrada, final = f.tell(), out.tell()
    return etiqueta, entrada, final
