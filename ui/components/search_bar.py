"""
SearchBar — barra de búsqueda reutilizable con icono SVG.

Uso:
    from ui.components.search_bar import SearchBar
    self.search = SearchBar(placeholder="Buscar producto...", parent=self)
    self.search.textChanged.connect(self.on_search)
    # o conectar directamente:
    SearchBar("Buscar...", on_change=self.on_search)
"""
import os
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QLabel
from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtGui import QPainter, QImage

_SEARCH_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
    fill="none" stroke="#94A3B8" stroke-width="2"
    stroke-linecap="round" stroke-linejoin="round">
  <circle cx="11" cy="11" r="8"/>
  <line x1="21" y1="21" x2="16.65" y2="16.65"/>
</svg>"""


def _svg_pixmap(svg: str, size: int = 16) -> QPixmap:
    renderer = QSvgRenderer(svg.encode())
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    return QPixmap.fromImage(img)


class SearchBar(QWidget):
    """
    Barra de búsqueda con icono SVG a la izquierda.
    Emite `textChanged(str)` cuando el usuario escribe.
    """
    textChanged = pyqtSignal(str)

    def __init__(self, placeholder: str = "Buscar...",
                 on_change=None, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Contenedor para superponer el icono sobre el input
        container = QWidget(self)
        container.setObjectName("SearchBarContainer")
        c_layout = QHBoxLayout(container)
        c_layout.setContentsMargins(10, 0, 10, 0)
        c_layout.setSpacing(6)

        # Icono SVG
        lbl_icon = QLabel()
        lbl_icon.setFixedSize(16, 16)
        lbl_icon.setPixmap(_svg_pixmap(_SEARCH_SVG, 16))
        lbl_icon.setStyleSheet("background: transparent;")

        # Input real
        self._input = QLineEdit()
        self._input.setObjectName("SearchBar")
        self._input.setPlaceholderText(placeholder)
        self._input.setClearButtonEnabled(True)
        self._input.setStyleSheet(
            "QLineEdit { border: none; background: transparent; padding: 9px 0; font-size: 13px; }"
        )
        self._input.textChanged.connect(self.textChanged)

        c_layout.addWidget(lbl_icon)
        c_layout.addWidget(self._input)

        container.setStyleSheet(
            "QWidget#SearchBarContainer {"
            "  border: 1px solid #DCDFE6;"
            "  border-radius: 12px;"
            "  background: #FFFFFF;"
            "}"
            "QWidget#SearchBarContainer:focus-within {"
            "  border: 2px solid #1B263B;"
            "}"
        )

        layout.addWidget(container)

        if on_change:
            self.textChanged.connect(on_change)

    def text(self) -> str:
        return self._input.text()

    def setText(self, text: str):
        self._input.setText(text)

    def setPlaceholderText(self, text: str):
        self._input.setPlaceholderText(text)

    def clear(self):
        self._input.clear()
