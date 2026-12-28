from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QPushButton


class Zona(QPushButton):
    archivo = Signal(str)

    def __init__(self):
        super().__init__("+    Arrastra un archivo aquí o haz clic para explorar")
        self.setObjectName("zona")
        self.setAcceptDrops(True)
        self.clicked.connect(self.buscar)

    def buscar(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Seleccionar archivo")
        if ruta:
            self.archivo.emit(ruta)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if (
            len(urls) == 1
            and urls[0].isLocalFile()
            and Path(urls[0].toLocalFile()).is_file()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.archivo.emit(event.mimeData().urls()[0].toLocalFile())
        event.acceptProposedAction()
