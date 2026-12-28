import sys

from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.ui.archivos import Archivos
from src.ui.laboratorio import Comparador

ESTILO = """
QWidget {background:#f4f7fa;color:#183049;font: 14px 'Segoe UI';}
QFrame#nav, #nav QLabel {background:#122840;color:#bcd0df;}
#nav QLabel#marca {font-size:23px;font-weight:700;color:white;}
QPushButton,QComboBox {background:white; border:1px solid #cedbe6;border-radius:8px;padding:11px 16px;font-weight:600;}
QPushButton:hover,QComboBox:hover {background:#e2f5f1;border-color:#008475;}
#nav QPushButton {background:transparent;text-align:left;color:#bcd0df;border:none;padding:14px;}
#nav QPushButton:hover {background:#193853;}
#nav QPushButton:checked,QPushButton#principal {background:#00796d;color:white;}
QPushButton#principal:hover {background:#00665c;}
QPushButton#zona {background:#ebf8f5;color:#006b60;border:2px dashed #63b5a8;padding:21px;}
QPushButton#zona:hover {background:#dcf3ee;}
QProgressBar {background:#dce5ed;border:0;border-radius:6px;text-align:center;}
QProgressBar::chunk {background:#66d6bc;border-radius:6px;}
QHeaderView::section {background:#e2ebf3;border:none;padding:6px;font-weight:600;}
QTableWidget {background:white;alternate-background-color:#edf4f8;border:1px solid #dae5ed;border-radius:8px;}
QLabel#resultado {background:white;border:1px solid #dae5ed;border-radius:10px;padding:16px;}
"""


class Ventana(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CompressLab · Grupo 7")
        self.resize(1110, 690)
        self.setMinimumSize(980, 630)
        self.setStyleSheet(ESTILO)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        nav = QFrame()
        nav.setObjectName("nav")
        nav.setFixedWidth(210)
        columna = QVBoxLayout(nav)
        columna.setContentsMargins(18, 32, 18, 28)
        marca = QLabel("CompressLab")
        marca.setObjectName("marca")
        columna.addWidget(marca)
        columna.addWidget(QLabel("Compresión sin pérdida"))
        columna.addSpacing(44)
        self.paginas = QStackedWidget()
        self.archivos = Archivos()
        self.lab = Comparador()
        for i, (titulo, pagina) in enumerate(
            [("Archivos", self.archivos), ("Laboratorio", self.lab)]
        ):
            self.paginas.addWidget(pagina)
            b = QPushButton(titulo)
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setChecked(i == 0)
            b.clicked.connect(lambda _, idx=i: self.paginas.setCurrentIndex(idx))
            columna.addWidget(b)
        columna.addStretch()
        columna.addWidget(QLabel("UNSAAC   /   Grupo 7\nAlgoritmos Avanzados"))
        layout.addWidget(nav)
        layout.addWidget(self.paginas)

    def closeEvent(self, event):
        if any(p.tarea is not None for p in (self.archivos, self.lab)):
            event.ignore()
            self.setWindowTitle(
                "Espera a que termine el proceso para cerrar · CompressLab"
            )
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = Ventana()
    if "--verificar" in sys.argv:
        from src.core.verificar import verificar

        sys.exit(verificar(app, ventana))
    ventana.show()
    sys.exit(app.exec())
