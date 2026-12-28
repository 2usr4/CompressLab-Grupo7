# ============================================================
# IMPLEMENTACIÓN DE LZ77 (COMPRESIÓN Y DESCOMPRESIÓN)
# ============================================================

import struct
from collections import defaultdict


def comprimir_lz77(datos, tam_ventana=4096, tam_busqueda=18, max_candidatos=64):
    """
    Compresión LZ77 por bytes.
    Una etiqueta 1..255 indica bytes literales y 0 indica una referencia.
    """
    if not isinstance(datos, (bytes, bytearray)):
        raise TypeError("LZ77 recibe datos de tipo bytes o bytearray.")
    datos = bytes(datos)
    if not (1 <= tam_ventana <= 65535 and 3 <= tam_busqueda <= 65535):
        raise ValueError("La ventana y la búsqueda deben estar entre 1/3 y 65535.")

    n = len(datos)
    indice = defaultdict(list)
    salida = bytearray(struct.pack(">4sI", b"LZC1", n))
    literales = bytearray()

    def vaciar():
        if literales:
            salida.append(len(literales))
            salida.extend(literales)
            literales.clear()

    i = 0

    while i < n:
        mejor_longitud = 0
        mejor_desplazamiento = 0
        limite = min(tam_busqueda, n - i)

        if limite >= 3:
            clave = datos[i : i + 3]
            candidatos = indice.get(clave, [])
            revisados = 0

            for posicion in reversed(candidatos):
                desplazamiento = i - posicion
                if desplazamiento > tam_ventana:
                    break
                revisados += 1
                if revisados > max_candidatos:
                    break

                longitud = 0
                while (
                    longitud < limite
                    and datos[posicion + longitud] == datos[i + longitud]
                ):
                    longitud += 1

                if longitud > mejor_longitud:
                    mejor_longitud = longitud
                    mejor_desplazamiento = desplazamiento
                    if longitud == limite:
                        break

        if mejor_longitud >= 3:
            vaciar()
            salida.extend(struct.pack(">BHH", 0, mejor_desplazamiento, mejor_longitud))
            consumidos = mejor_longitud
        else:
            literales.append(datos[i])
            if len(literales) == 255:
                vaciar()
            consumidos = 1

        fin = min(i + consumidos, n)
        for posicion in range(i, fin):
            if posicion + 3 <= n:
                indice[datos[posicion : posicion + 3]].append(posicion)
        i = fin

    vaciar()
    return bytes(salida)


def descomprimir_lz77(datos_comprimidos, limite=None):
    datos = bytes(datos_comprimidos)
    if len(datos) < 8 or datos[:4] != b"LZC1":
        raise ValueError("Cabecera LZ77 inválida.")
    n = struct.unpack_from(">I", datos, 4)[0]
    if limite is not None and n > limite:
        raise ValueError("Bloque LZ77 demasiado grande.")
    salida = bytearray()
    i = 8
    while i < len(datos):
        cantidad = datos[i]
        i += 1
        if cantidad:
            if i + cantidad > len(datos) or len(salida) + cantidad > n:
                raise ValueError("Literales LZ77 inválidos.")
            salida.extend(datos[i : i + cantidad])
            i += cantidad
        else:
            if i + 4 > len(datos):
                raise ValueError("Referencia incompleta.")
            distancia, largo = struct.unpack_from(">HH", datos, i)
            i += 4
            if (
                not 1 <= distancia <= len(salida)
                or largo < 3
                or len(salida) + largo > n
            ):
                raise ValueError("Referencia LZ77 inválida.")
            for _ in range(largo):
                salida.append(salida[-distancia])
    if len(salida) != n:
        raise ValueError("Tamaño LZ77 incorrecto.")
    return bytes(salida)
