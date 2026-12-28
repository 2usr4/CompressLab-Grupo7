from pathlib import Path
from time import perf_counter

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.clab import METODOS, cabecera, procesar
from src.ui.zona import Zona


class Trabajo(QThread):
    avance = Signal(int)
    resultado = Signal(str)

    def __init__(self, args, parent):
        super().__init__(parent)
        self.args = args

    def run(self):
        inicio = perf_counter()
        try:
            metodo, antes, despues = procesar(*self.args, progreso=self.avance.emit)
            self.avance.emit(100)
            detalle = "Integridad verificada"
            if self.args[2]:
                detalle = (
                    f"Ahorro: {1 - despues / antes:.2%}" if antes else "Entrada vacía"
                )
            self.resultado.emit(
                f"{metodo}  ·  {antes:,} → {despues:,} bytes  ·  {perf_counter() - inicio:.2f} s\n{detalle}\nGuardado en {self.args[1]}"
            )
        except Exception as error:
            self.avance.emit(0)
            self.resultado.emit(f"No se completó la operación. {error}")


class Archivos(QWidget):
    def __init__(self):
        super().__init__()
        self.tarea = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(QLabel("<h1>Archivos</h1>"))
        layout.addWidget(
            QLabel("Comprime cualquier archivo o recupera el original desde un .clab.")
        )
        self.zona = Zona()
        self.zona.setMinimumHeight(140)
        self.zona.archivo.connect(self.seleccionar)
        layout.addWidget(self.zona)
        self.ruta = None
        self.detalle = QLabel("Ningún archivo seleccionado")
        self.detalle.setTextFormat(Qt.TextFormat.PlainText)
        self.detalle.setWordWrap(True)
        layout.addWidget(self.detalle)
        layout.addWidget(QLabel("Método de compresión"))
        self.metodo = QComboBox()
        for clave, (nombre, *_) in METODOS.items():
            self.metodo.addItem(nombre, clave)
        self.metodo.setCurrentIndex(2)
        layout.addWidget(self.metodo)
        fila = QHBoxLayout()
        self.botones = []
        for titulo, modo in [
            ("Comprimir archivo…", True),
            ("Descomprimir .clab…", False),
        ]:
            boton = QPushButton(titulo)
            boton.clicked.connect(lambda _, m=modo: self.elegir(m))
            self.botones.append(boton)
            if modo:
                boton.setObjectName("principal")
            fila.addWidget(boton)
        layout.addLayout(fila)
        self.barra = QProgressBar()
        self.barra.setValue(0)
        layout.addWidget(self.barra)
        self.estado = QLabel(
            "Al recuperar un archivo, el método se detecta automáticamente."
        )
        self.estado.setTextFormat(Qt.TextFormat.PlainText)
        self.estado.setWordWrap(True)
        self.estado.setObjectName("resultado")
        layout.addWidget(self.estado)
        layout.addStretch()

    def seleccionar(self, ruta):
        try:
            tam = Path(ruta).stat().st_size
        except OSError as e:
            self.estado.setText(str(e))
            return
        self.ruta = ruta
        self.detalle.setText(f"{Path(ruta).name}   ·   {tam:,} bytes")
        self.detalle.setToolTip(ruta)
        self.barra.setValue(0)
        self.estado.setText(
            "Elige Descomprimir para recuperar el original."
            if ruta.lower().endswith(".clab")
            else "Selecciona el método y pulsa Comprimir archivo."
        )

    def elegir(self, comprimir):
        if not self.ruta:
            self.zona.buscar()
        ruta = self.ruta
        if not ruta:
            return
        metodo = self.metodo.currentData() if comprimir else None
        sugerido = ruta + ".clab"
        if not comprimir:
            try:
                with open(ruta, "rb") as f:
                    nombre, _, _ = cabecera(f)
                p = Path(ruta).with_name(nombre)
                if p.exists():
                    p = p.with_name(p.stem + "_recuperado" + p.suffix)
                sugerido = str(p)
            except (ValueError, OSError) as error:
                self.estado.setText(str(error))
                return
        destino, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar con un nombre nuevo",
            sugerido,
            "CompressLab (*.clab)" if comprimir else "Todos (*)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if not destino:
            return
        if comprimir and not destino.lower().endswith(".clab"):
            destino += ".clab"
        self.iniciar(ruta, destino, metodo)

    def iniciar(self, ruta, destino, metodo):
        self.barra.setValue(0)
        self.estado.setText("Procesando…")
        self.setEnabled(False)
        self.tarea = Trabajo((ruta, destino, metodo), self)
        self.tarea.avance.connect(self.barra.setValue)
        self.tarea.resultado.connect(self.estado.setText)
        self.tarea.finished.connect(self.terminar)
        self.tarea.start()

    def terminar(self):
        self.tarea.deleteLater()
        self.tarea = None
        self.setEnabled(True)
