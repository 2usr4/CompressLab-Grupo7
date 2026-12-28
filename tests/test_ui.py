import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from main import Comparador, QApplication


def test_tabla():
    app = QApplication.instance() or QApplication([])
    ventana = Comparador()
    ventana.show()
    app.processEvents()
    assert ventana.tabla.item(2, 1).text() == "101"
    for datos in (b"", bytes(range(256)), b"A" * 65536):
        ventana.comparar("prueba", datos)
        assert all(ventana.tabla.item(i, 5).text() == "Exacta" for i in range(3))
    ventana.close()


def test_ventana(tmp_path):
    from main import Ventana

    app = QApplication.instance() or QApplication([])
    v = Ventana()
    v.show()
    p = tmp_path / "prueba.txt"
    p.write_bytes(b"Hola" * 20000)
    a = tmp_path / "a.clab"
    b = tmp_path / "b.txt"
    for args in [(p, a, 3), (a, b, None)]:
        v.archivos.iniciar(*args)
        assert v.archivos.tarea.wait(10000)
        app.processEvents()
        assert v.archivos.barra.value() == 100, v.archivos.estado.text()
    assert b.read_bytes() == p.read_bytes()
    v.close()


def test_laboratorio(tmp_path, monkeypatch):
    import csv

    from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDropEvent
    from PySide6.QtWidgets import QFileDialog

    from main import Ventana
    from src.core.clab import procesar

    app = QApplication.instance() or QApplication([])
    v = Ventana()
    v.show()
    p = tmp_path / "años.txt"
    p.write_bytes(bytes(range(256)) * 300)
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(p))])
    args = (
        QPointF(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    for clase in (QDragEnterEvent, QDropEvent):
        evento = clase(*args)
        app.sendEvent(v.archivos.zona, evento)
        assert evento.isAccepted()
    assert p.samefile(v.archivos.ruta)
    lab = v.lab
    lab.iniciar(str(p))
    assert lab.tarea.wait(10000)
    app.processEvents()
    assert lab.total == p.stat().st_size
    for i, r in enumerate(lab.resultados):
        a = tmp_path / f"{i}.clab"
        procesar(p, a, i + 1)
        assert r[2] == a.stat().st_size
        assert r[-1] == "Exacta"
        lab.selector.setCurrentIndex(i)
        assert max(b.value() for _, b, _ in lab.barras) == 10000
    destino = tmp_path / "datos.csv"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *args: (str(destino), "")
    )
    lab.exportar()
    with destino.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3 and rows[0]["archivo"] == p.name
    v.close()
