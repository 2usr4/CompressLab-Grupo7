from time import perf_counter

from src.core.clab import BLOQUE, CAB, CRC, METODOS, REG


def medir(f, total, progreso=lambda valor: None):
    filas = [[nombre, 0, 0.0, 0.0, True] for nombre, _, _ in METODOS.values()]
    leidos = 0
    while datos := f.read(BLOQUE):
        for fila, (_, comprimir, recuperar) in zip(filas, METODOS.values()):
            inicio = perf_counter()
            flujo = comprimir(datos)
            medio = perf_counter()
            vuelta = recuperar(flujo)
            fin = perf_counter()
            fila[1] += len(flujo)
            fila[2] += (medio - inicio) * 1000
            fila[3] += (fin - medio) * 1000
            fila[4] &= vuelta == datos
        leidos += len(datos)
        progreso(min(100, leidos * 100 // max(total, 1)))
    if leidos != total:
        raise ValueError("El tamaño del archivo cambió durante la medición.")
    return filas


def tam_clab(nombre, total, flujo):
    return (
        CAB.size
        + len(nombre.encode("utf8"))
        + CRC.size
        + REG.size * ((total + BLOQUE - 1) // BLOQUE)
        + flujo
    )
