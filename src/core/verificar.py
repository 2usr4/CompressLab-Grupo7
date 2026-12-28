from pathlib import Path
from tempfile import TemporaryDirectory

from src.core.clab import METODOS, procesar


def verificar(app, ventana):
    ventana.show()
    app.processEvents()
    with TemporaryDirectory() as carpeta:
        origen = Path(carpeta) / "prueba.bin"
        origen.write_bytes(bytes(range(256)) * 257)
        for i in METODOS:
            flujo = origen.with_suffix(f".{i}.clab")
            vuelta = origen.with_suffix(f".{i}.bin")
            procesar(origen, flujo, i)
            procesar(flujo, vuelta)
            if origen.read_bytes() != vuelta.read_bytes():
                return 1
    ventana.close()
    return 0
