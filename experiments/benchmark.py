"""Experimento de flujos independientes. Ejecutar desde la raíz con -m."""

import csv
import json
import os
import platform
import random
import sys
import tracemalloc
import zlib
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from src.algorithms.hybrid import modo_hibrido_usado
from src.core.clab import BLOQUE, METODOS

BASE = Path(__file__).resolve().parent
OUT = BASE / "resultados"
SEMILLA = 7
REPETICIONES = 5
ALGORITMOS = [*METODOS.values(), ("zlib", zlib.compress, zlib.decompress)]


def casos():
    for n in (1024, 16384, 65536, 131072):
        rng = random.Random(SEMILLA + n)
        yield "Repetitivo", (b"ABRACADABRA " * (n // 12 + 1))[:n]
        yield "Sesgado", bytes(rng.choices(range(256), weights=[100] + [1] * 255, k=n))
        yield "Aleatorio", rng.randbytes(n)
        contenido = bytearray()
        while len(contenido) < n:
            contenido.extend(
                f"{len(contenido):08d},Cusco,{rng.randrange(1000)},{rng.choice(['activo', 'pendiente', 'cerrado'])}\n".encode()
            )
        yield "Registros CSV", bytes(contenido[:n])
    pdf = BASE.parent / "Descripcion del proyecto v2.0.pdf"
    if pdf.exists():
        yield "PDF del curso", pdf.read_bytes()


def ejecutar(funcion, entrada, memoria):
    if memoria:
        tracemalloc.start()
    try:
        inicio = perf_counter_ns()
        salida = funcion(entrada)
        tiempo = (perf_counter_ns() - inicio) / 1e6
        return salida, tracemalloc.get_traced_memory()[1] if memoria else tiempo
    finally:
        if memoria:
            tracemalloc.stop()


def medir(datos, algoritmo, memoria=False):
    nombre, c, d = algoritmo
    total = 0
    tc = td = 0
    modos = []
    for i in range(0, len(datos), BLOQUE):
        bloque = datos[i : i + BLOQUE]
        flujo, x = ejecutar(c, bloque, memoria)
        vuelta, y = ejecutar(d, flujo, memoria)
        if vuelta != bloque:
            raise ValueError(f"Recuperación incorrecta en {nombre}, desplazamiento {i}")
        total += len(flujo)
        tc, td = (max(tc, x), max(td, y)) if memoria else (tc + x, td + y)
        if nombre == METODOS[3][0]:
            modos.append(modo_hibrido_usado(flujo))
    return total, tc, td, " | ".join(modos)


def guardar(ruta, filas):
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=filas[0])
        w.writeheader()
        w.writerows(filas)


def main():
    OUT.mkdir(exist_ok=True)
    crudo = []
    resumen = []
    rng = random.Random(SEMILLA)
    for a in ALGORITMOS:
        medir(b"CompressLab " * 100, a)
    for tipo, datos in casos():
        print(tipo, len(datos), flush=True)
        base = dict(caso=tipo, original_B=len(datos), crc32=f"{zlib.crc32(datos):08x}")
        orden = ALGORITMOS.copy()
        inicio = len(crudo)
        for rep in range(REPETICIONES):
            rng.shuffle(orden)
            for pos, a in enumerate(orden):
                tam, c, d, modos = medir(datos, a)
                crudo.append(
                    dict(
                        **base,
                        metodo=a[0],
                        repeticion=rep + 1,
                        orden=pos + 1,
                        flujo_B=tam,
                        comp_ms=c,
                        rec_ms=d,
                        exacta=True,
                        modos=modos,
                    )
                )
        for a in ALGORITMOS:
            filas = [r for r in crudo[inicio:] if r["metodo"] == a[0]]
            tam, mc, md, modos = medir(datos, a, True)
            if any(r["flujo_B"] != tam or r["modos"] != modos for r in filas):
                raise ValueError("Resultado inestable")
            resumen.append(
                dict(
                    **base,
                    metodo=a[0],
                    flujo_B=tam,
                    ahorro_pct=100 * (1 - tam / len(datos)),
                    comp_ms=median(r["comp_ms"] for r in filas),
                    rec_ms=median(r["rec_ms"] for r in filas),
                    pico_comp_B=mc,
                    pico_rec_B=md,
                    modos=modos,
                )
            )
    guardar(OUT / "mediciones.csv", crudo)
    guardar(OUT / "resumen.csv", resumen)
    entorno = dict(
        python=sys.version,
        plataforma=platform.platform(),
        cpu=os.getenv("PROCESSOR_IDENTIFIER"),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        bloque=BLOQUE,
        semilla=SEMILLA,
        repeticiones=REPETICIONES,
    )
    (OUT / "entorno.json").write_text(json.dumps(entorno, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
