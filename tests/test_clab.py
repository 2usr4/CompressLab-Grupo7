import pytest

from src.core.clab import cabecera, procesar


@pytest.mark.parametrize("modo", [1, 2, 3])
@pytest.mark.parametrize("datos", [b"", bytes(range(256)) * 257])
def test_archivo(tmp_path, modo, datos):
    origen = tmp_path / "niño.bin"
    origen.write_bytes(datos)
    archivo = tmp_path / "a.clab"
    procesar(origen, archivo, modo)
    with archivo.open("rb") as f:
        assert cabecera(f) == (origen.name, modo, len(datos))
    salida = tmp_path / "b"
    procesar(archivo, salida)
    assert salida.read_bytes() == datos
    with pytest.raises(FileExistsError):
        procesar(archivo, origen)
    assert origen.read_bytes() == datos


def test_danos(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"A" * 70000)
    a = tmp_path / "x.clab"
    procesar(p, a, 3)
    datos = a.read_bytes()
    for fallo in [
        datos[:2],
        datos[:-1],
        datos + b"x",
        datos[:-1] + bytes([datos[-1] ^ 1]),
        datos[:4] + b"x" + datos[5:],
    ]:
        a.write_bytes(fallo)
        with pytest.raises(ValueError):
            procesar(a, tmp_path / "nuevo")
        assert set(tmp_path.iterdir()) == {p, a}
