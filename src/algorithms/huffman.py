import heapq

# ============================================================
# NODO DEL ÁRBOL DE HUFFMAN
# ============================================================


class NodoHuffman:
    def __init__(self, frecuencia, byte=None, izquierdo=None, derecho=None):
        self.frecuencia = frecuencia
        self.byte = byte
        self.izquierdo = izquierdo
        self.derecho = derecho

    def __lt__(self, otro):
        return self.frecuencia < otro.frecuencia


# ============================================================
# CONSTRUIR EL ÁRBOL DE HUFFMAN
# ============================================================


def construir_arbol(frecuencias):

    cola = []

    # Crear un nodo por cada byte
    for byte, frecuencia in frecuencias.items():
        nodo = NodoHuffman(frecuencia, byte)
        heapq.heappush(cola, nodo)

    # Caso especial: archivo con un solo byte diferente
    if len(cola) == 1:
        unico = heapq.heappop(cola)
        raiz = NodoHuffman(unico.frecuencia, izquierdo=unico)
        return raiz

    # Construcción del árbol
    while len(cola) > 1:
        nodo1 = heapq.heappop(cola)
        nodo2 = heapq.heappop(cola)

        nuevo_nodo = NodoHuffman(
            nodo1.frecuencia + nodo2.frecuencia, izquierdo=nodo1, derecho=nodo2
        )

        heapq.heappush(cola, nuevo_nodo)

    return cola[0]


# ============================================================
# GENERAR LOS CÓDIGOS DE HUFFMAN
# ============================================================


def generar_codigos(raiz):

    codigos = {}

    def recorrer(nodo, codigo):

        if nodo is None:
            return

        # Si es una hoja
        if nodo.byte is not None:
            # En caso de existir un único byte
            if codigo == "":
                codigo = "0"

            codigos[nodo.byte] = codigo
            return

        recorrer(nodo.izquierdo, codigo + "0")
        recorrer(nodo.derecho, codigo + "1")

    recorrer(raiz, "")

    return codigos
