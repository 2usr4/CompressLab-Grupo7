from io import BytesIO

import pytest

from experiments import benchmark as b
from src.core.benchmark import medir


def test_semilla():
    assert list(b.casos())[:16] == list(b.casos())[:16]


def test_bloques():
    datos = b"abc" * 22000
    tabla = medir(BytesIO(datos), len(datos))
    for fila, alg in zip(tabla, b.ALGORITMOS):
        assert b.medir(datos, alg)[0] == fila[1]
    assert b.medir(datos, b.ALGORITMOS[-1], True)[1] > 0


def test_error():
    with pytest.raises(ValueError, match="Recuperación"):
        b.medir(b"abc", ("fallo", bytes, lambda _: b""))


def test_resumen(tmp_path, monkeypatch):
    import csv
    from statistics import median

    monkeypatch.setattr(b, "casos", lambda: [("mini", b"abc" * 100)])
    monkeypatch.setattr(b, "OUT", tmp_path)
    b.main()

    def leer(nombre):
        with (tmp_path / nombre).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    filas = leer("mediciones.csv")
    resumen = leer("resumen.csv")
    assert len(filas) == 20 and len(resumen) == 4
    for r in resumen:
        for campo in ["comp_ms", "rec_ms"]:
            assert float(r[campo]) == median(
                float(f[campo]) for f in filas if f["metodo"] == r["metodo"]
            )
