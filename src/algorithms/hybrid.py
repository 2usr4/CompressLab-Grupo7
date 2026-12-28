from collections import Counter, defaultdict

from .huffman import construir_arbol, generar_codigos

LONG_MIN, LONG_MAX = 3, 258
VENTANA = 32768
MAX_LONG_CODIGO = 15  # longitud máxima de un código Huffman
SIM_FIN = 256
BASE_LONGITUD = 257
N_SIM_LITLONG = 266  # 256 literales + fin + 9 cubetas de longitud
N_SIM_DIST = 16

MODO_ALMACENADO, MODO_HUFFMAN, MODO_HIBRIDO = 0, 1, 2
NOMBRES_MODO = {0: "Almacenado", 1: "Solo Huffman", 2: "LZ77 + Huffman"}


# ------------------------------------------------------------
# Lectura y escritura de bits (MSB primero)
# ------------------------------------------------------------


class EscritorBits:
    def __init__(self):
        self.salida = bytearray()
        self.acc = 0
        self.n = 0

    def escribir(self, valor, cantidad):
        if cantidad == 0:
            return
        self.acc = (self.acc << cantidad) | valor
        self.n += cantidad
        while self.n >= 8:
            self.n -= 8
            self.salida.append((self.acc >> self.n) & 0xFF)
        self.acc &= (1 << self.n) - 1

    def finalizar(self):
        if self.n:
            self.salida.append((self.acc << (8 - self.n)) & 0xFF)
            self.acc = 0
            self.n = 0
        return bytes(self.salida)


class LectorBits:
    def __init__(self, datos, pos=0):
        self.datos = datos
        self.pos = pos
        self.acc = 0
        self.n = 0

    def _llenar(self, cantidad):
        while self.n < cantidad:
            if self.pos > len(self.datos) + 3:
                raise ValueError("Flujo comprimido truncado.")
            byte = self.datos[self.pos] if self.pos < len(self.datos) else 0
            self.pos += 1
            self.acc = (self.acc << 8) | byte
            self.n += 8

    def leer(self, cantidad):
        if cantidad == 0:
            return 0
        self._llenar(cantidad)
        self.n -= cantidad
        valor = (self.acc >> self.n) & ((1 << cantidad) - 1)
        self.acc &= (1 << self.n) - 1
        return valor

    def decodificar(self, tabla, bits_tabla):
        self._llenar(bits_tabla)
        indice = (self.acc >> (self.n - bits_tabla)) & ((1 << bits_tabla) - 1)
        entrada = tabla[indice]
        if entrada is None:
            raise ValueError("Código Huffman inválido.")
        simbolo, longitud = entrada
        self.n -= longitud
        self.acc &= (1 << self.n) - 1
        return simbolo


# ------------------------------------------------------------
# Huffman canónico (reutiliza el árbol de la celda de Huffman)
# ------------------------------------------------------------


def longitudes_huffman(frecuencias, max_long=MAX_LONG_CODIGO):
    """Longitud de código por símbolo, limitada a max_long bits."""
    frec = {s: f for s, f in frecuencias.items() if f > 0}
    if not frec:
        return {}
    while True:
        codigos = generar_codigos(construir_arbol(frec))
        longitudes = {s: len(c) for s, c in codigos.items()}
        if max(longitudes.values()) <= max_long:
            return longitudes
        # Árbol demasiado profundo: aplanar frecuencias y reintentar.
        frec = {s: max(1, f // 2) for s, f in frec.items()}


def codigos_canonicos(longitudes):
    """Asigna códigos canónicos: solo hace falta guardar las longitudes."""
    codigos = {}
    codigo, longitud_previa = 0, 0
    for simbolo, longitud in sorted(longitudes.items(), key=lambda x: (x[1], x[0])):
        codigo <<= longitud - longitud_previa
        codigos[simbolo] = (codigo, longitud)
        codigo += 1
        longitud_previa = longitud
    return codigos


def construir_tabla_decodificacion(longitudes):
    if not longitudes:
        return None, 0
    bits = max(longitudes.values())
    tabla = [None] * (1 << bits)
    for simbolo, (codigo, longitud) in codigos_canonicos(longitudes).items():
        if longitud < 1 or codigo >= 1 << longitud:
            raise ValueError("Tabla Huffman inválida.")
        inicio = codigo << (bits - longitud)
        cantidad = 1 << (bits - longitud)
        tabla[inicio : inicio + cantidad] = [(simbolo, longitud)] * cantidad
    return tabla, bits


def escribir_longitudes(escritor, longitudes, n_simbolos):
    """Tabla compacta: 1 + 4 bits por símbolo usado, 0 + 8 bits por racha de ceros."""
    i = 0
    while i < n_simbolos:
        longitud = longitudes.get(i, 0)
        if longitud:
            escritor.escribir(1, 1)
            escritor.escribir(longitud, 4)
            i += 1
        else:
            j = i
            while j < n_simbolos and j - i < 256 and longitudes.get(j, 0) == 0:
                j += 1
            escritor.escribir(0, 1)
            escritor.escribir(j - i - 1, 8)
            i = j


def leer_longitudes(lector, n_simbolos):
    longitudes = {}
    i = 0
    while i < n_simbolos:
        if lector.leer(1):
            longitud = lector.leer(4)
            if longitud == 0:
                raise ValueError("Tabla de longitudes corrupta.")
            longitudes[i] = longitud
            i += 1
        else:
            i += lector.leer(8) + 1
            if i > n_simbolos:
                raise ValueError("Tabla de longitudes corrupta.")
    return longitudes


# ------------------------------------------------------------
# Fase 1: LZ77 (genera tokens: int = literal, (longitud, distancia) = copia)
# ------------------------------------------------------------


def tokenizar_lz77(datos, ventana=VENTANA, max_candidatos=48, perezoso=True):
    n = len(datos)
    indice = defaultdict(list)
    tokens = []
    estado = {"indexados": 0}

    def indexar_hasta(limite):
        p = estado["indexados"]
        while p < limite:
            if p + 3 <= n:
                indice[datos[p : p + 3]].append(p)
            p += 1
        estado["indexados"] = p

    def buscar(i):
        limite = min(LONG_MAX, n - i)
        if limite < LONG_MIN:
            return 0, 0
        candidatos = indice.get(datos[i : i + 3])
        if not candidatos:
            return 0, 0
        mejor_l = mejor_d = revisados = 0
        for pos in reversed(candidatos):
            distancia = i - pos
            if distancia > ventana:
                break
            revisados += 1
            if revisados > max_candidatos:
                break
            largo = 0
            while largo < limite and datos[pos + largo] == datos[i + largo]:
                largo += 1
            if largo > mejor_l:
                mejor_l, mejor_d = largo, distancia
                if largo == limite:
                    break
        return mejor_l, mejor_d

    i = 0
    while i < n:
        indexar_hasta(i)
        largo, d = buscar(i)
        if largo >= LONG_MIN and perezoso and largo < 32 and i + 1 < n:
            # Emparejamiento perezoso: si empezar un byte después da una
            # copia más larga, conviene emitir este byte como literal.
            indexar_hasta(i + 1)
            l2, _ = buscar(i + 1)
            if l2 > largo:
                tokens.append(datos[i])
                i += 1
                continue
        if largo >= LONG_MIN:
            tokens.append((largo, d))
            i += largo
        else:
            tokens.append(datos[i])
            i += 1
    return tokens


# ------------------------------------------------------------
# Fase 2: Huffman sobre los tokens
# ------------------------------------------------------------


def _codificar_tokens(tokens):
    frec_ll, frec_d = Counter(), Counter()
    for t in tokens:
        if t.__class__ is int:
            frec_ll[t] += 1
        else:
            longitud, distancia = t
            frec_ll[BASE_LONGITUD + (longitud - 2).bit_length() - 1] += 1
            frec_d[distancia.bit_length() - 1] += 1
    frec_ll[SIM_FIN] += 1

    long_ll = longitudes_huffman(frec_ll)
    long_d = longitudes_huffman(frec_d)
    cod_ll = codigos_canonicos(long_ll)
    cod_d = codigos_canonicos(long_d)

    escritor = EscritorBits()
    escribir_longitudes(escritor, long_ll, N_SIM_LITLONG)
    escribir_longitudes(escritor, long_d, N_SIM_DIST)

    escribir = escritor.escribir
    for t in tokens:
        if t.__class__ is int:
            codigo, longitud = cod_ll[t]
            escribir(codigo, longitud)
        else:
            largo, d = t
            b = (largo - 2).bit_length() - 1
            codigo, longitud = cod_ll[BASE_LONGITUD + b]
            escribir(codigo, longitud)
            escribir((largo - 2) - (1 << b), b)
            b = d.bit_length() - 1
            codigo, longitud = cod_d[b]
            escribir(codigo, longitud)
            escribir(d - (1 << b), b)
    codigo, longitud = cod_ll[SIM_FIN]
    escribir(codigo, longitud)
    return escritor.finalizar()


def _decodificar_flujo(datos, pos, limite=None):
    lector = LectorBits(datos, pos)
    long_ll = leer_longitudes(lector, N_SIM_LITLONG)
    long_d = leer_longitudes(lector, N_SIM_DIST)
    tabla_ll, bits_ll = construir_tabla_decodificacion(long_ll)
    tabla_d, bits_d = construir_tabla_decodificacion(long_d)
    if tabla_ll is None:
        raise ValueError("Flujo sin tabla de símbolos.")

    salida = bytearray()
    while True:
        if limite is not None and len(salida) > limite:
            raise ValueError("Bloque demasiado grande.")
        simbolo = lector.decodificar(tabla_ll, bits_ll)
        if simbolo < 256:
            salida.append(simbolo)
        elif simbolo == SIM_FIN:
            return bytes(salida)
        else:
            if tabla_d is None:
                raise ValueError("Copia sin tabla de distancias.")
            b = simbolo - BASE_LONGITUD
            longitud = (1 << b) + lector.leer(b) + 2
            b = lector.decodificar(tabla_d, bits_d)
            distancia = (1 << b) + lector.leer(b)
            if distancia > len(salida):
                raise ValueError("Distancia inválida en el flujo.")
            inicio = len(salida) - distancia
            if distancia >= longitud:
                salida.extend(salida[inicio : inicio + longitud])
            else:  # copia solapada (ej. "AAAA..."): byte a byte
                for k in range(longitud):
                    salida.append(salida[inicio + k])


# ------------------------------------------------------------
# Interfaz pública
# ------------------------------------------------------------


def comprimir_hibrido(datos, ventana=VENTANA, max_candidatos=48):
    """
    Prueba tres estrategias y se queda con la más pequeña:
      0) almacenado (sin comprimir)       -> nunca crece más de 1 byte
      1) solo Huffman canónico            -> datos sin repeticiones
      2) LZ77 + Huffman canónico (híbrido) -> datos con repeticiones
    """
    datos = bytes(datos)
    if not datos:
        return bytes([MODO_ALMACENADO])
    opciones = [
        bytes([MODO_ALMACENADO]) + datos,
        bytes([MODO_HUFFMAN]) + _codificar_tokens(list(datos)),
        bytes([MODO_HIBRIDO])
        + _codificar_tokens(tokenizar_lz77(datos, ventana, max_candidatos)),
    ]
    return min(opciones, key=len)


def descomprimir_hibrido(comprimido, limite=None):
    comprimido = bytes(comprimido)
    if not comprimido:
        raise ValueError("Flujo vacío.")
    modo = comprimido[0]
    if modo == MODO_ALMACENADO:
        return comprimido[1:]
    if modo in (MODO_HUFFMAN, MODO_HIBRIDO):
        return _decodificar_flujo(comprimido, 1, limite)
    raise ValueError("Modo de compresión desconocido.")


def modo_hibrido_usado(comprimido):
    return NOMBRES_MODO.get(comprimido[0], "Desconocido")


def comprimir_huffman(datos):
    # Forzar Huffman canónico para medirlo sin selección adaptativa.
    return bytes([MODO_HUFFMAN]) + _codificar_tokens(list(datos))


def descomprimir_huffman(datos, limite=None):
    if not datos or datos[0] != MODO_HUFFMAN:
        raise ValueError("Se esperaba un flujo Huffman.")
    return _decodificar_flujo(datos, 1, limite)
