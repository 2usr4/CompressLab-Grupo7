import csv
from io import BytesIO
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.benchmark import medir, tam_clab
from src.ui.zona import Zona


class Medicion(QThread):
    listo = Signal(str, object, object)
    error = Signal(str)
    avance = Signal(int)

    def __init__(self, ruta, parent):
        super().__init__(parent)
        self.ruta = Path(ruta)

    def run(self):
        try:
            total = self.ruta.stat().st_size
            with self.ruta.open("rb") as f:
                filas = medir(f, total, self.avance.emit)
            self.listo.emit(self.ruta.name, total, filas)
        except Exception as e:
            self.error.emit(str(e))


class Comparador(QWidget):
    def __init__(self):
        super().__init__()
        self.tarea = None
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(QLabel("<h1>Laboratorio</h1>"))
        zona = Zona()
        zona.archivo.connect(self.iniciar)
        layout.addWidget(zona)
        self.info = QLabel()
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.tabla = QTableWidget(3, 6)
        self.tabla.setHorizontalHeaderLabels(
            [
                "Método",
                "Flujo (B)",
                ".clab (B)",
                "Comprimir",
                "Recuperar",
                "Verificación",
            ]
        )
        self.tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.tabla.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.tabla.verticalHeader().hide()
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla.setFixedHeight(136)
        self.tabla.setShowGrid(False)
        self.tabla.setAlternatingRowColors(True)
        layout.addWidget(self.tabla)
        linea = QHBoxLayout()
        self.selector = QComboBox()
        self.selector.addItems(
            [
                "Tamaño .clab (bytes)",
                "Tiempo de compresión (ms)",
                "Tiempo de recuperación (ms)",
            ]
        )
        linea.addWidget(self.selector)
        linea.addStretch()
        boton = QPushButton("Exportar CSV")
        boton.clicked.connect(self.exportar)
        linea.addWidget(boton)
        layout.addLayout(linea)
        grid = QGridLayout()
        self.barras = []
        for i, color in enumerate(["#6754c5", "#2975bb", "#008475"]):
            titulo = QLabel()
            barra = QProgressBar()
            barra.setRange(0, 10000)
            barra.setTextVisible(False)
            barra.setFixedHeight(16)
            barra.setStyleSheet(
                "QProgressBar::chunk {background:" + color + ";border-radius:5px;}"
            )
            valor = QLabel()
            for j, w in enumerate([titulo, barra, valor]):
                grid.addWidget(w, i, j)
            self.barras.append((titulo, barra, valor))
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        layout.addWidget(
            QLabel(
                "Una medición por bloque de 64 KiB. Los tiempos excluyen lectura, escritura y cabeceras."
            )
        )
        layout.addStretch()
        self.selector.currentIndexChanged.connect(self.graficar)
        self.comparar("Ejemplo.txt", b"ABRACADABRA " * 1000)

    def comparar(self, nombre, datos):
        self.mostrar(nombre, len(datos), medir(BytesIO(datos), len(datos)))

    def iniciar(self, ruta):
        self.setEnabled(False)
        self.info.setText("Analizando…")
        self.tarea = Medicion(ruta, self)
        self.tarea.avance.connect(self.avanzar)
        self.tarea.listo.connect(self.mostrar)
        self.tarea.error.connect(self.error)
        self.tarea.finished.connect(self.terminar)
        self.tarea.start()

    def avanzar(self, n):
        self.info.setText(f"Analizando… {n}%")

    def terminar(self):
        self.tarea.deleteLater()
        self.tarea = None
        self.setEnabled(True)

    def error(self, mensaje):
        self.info.setText(f"{mensaje} · Se conservan los resultados de {self.nombre}")

    def mostrar(self, nombre, total, filas):
        self.nombre = nombre
        self.total = total
        self.resultados = []
        self.info.setText(f"{nombre}   ·   {total:,} bytes originales")
        for i, (metodo, flujo, c, d, ok) in enumerate(filas):
            size = tam_clab(nombre, total, flujo)
            estado = "Exacta" if ok else "Error"
            self.resultados.append([metodo, flujo, size, c, d, estado])
            for j, v in enumerate(
                [metodo, flujo, size, f"{c:.2f} ms", f"{d:.2f} ms", estado]
            ):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setToolTip(str(v))
                self.tabla.setItem(i, j, item)
        self.graficar()

    def graficar(self):
        col = self.selector.currentIndex() + 2
        mayor = max(r[col] for r in self.resultados) or 1
        for (titulo, barra, valor), r in zip(self.barras, self.resultados):
            titulo.setText(r[0])
            barra.setValue(round(10000 * r[col] / mayor))
            ahorro = f"  ({1 - r[2] / self.total:.1%} de ahorro)" if self.total else ""
            valor.setText(f"{r[col]:,} B" + ahorro if col == 2 else f"{r[col]:.3f} ms")
            barra.setToolTip(f"{r[0]} · {valor.text()}")

    def exportar(self):
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Exportar", "comparacion.csv", "CSV (*.csv)"
        )
        if not ruta:
            return
        try:
            with open(ruta, "x", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "archivo",
                        "original_bytes",
                        "metodo",
                        "flujo_bytes",
                        "clab_bytes",
                        "compresion_ms",
                        "recuperacion_ms",
                        "verificacion",
                    ]
                )
                for r in self.resultados:
                    nombre = (
                        "'" + self.nombre
                        if self.nombre.startswith(("=", "+", "-", "@"))
                        else self.nombre
                    )
                    writer.writerow([nombre, self.total, *r])
            self.info.setText(f"{self.nombre} · CSV guardado en {ruta}")
        except OSError as e:
            self.error(str(e))
