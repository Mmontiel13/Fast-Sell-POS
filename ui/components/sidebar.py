from PyQt5.QtWidgets import (QFrame, QVBoxLayout, QPushButton, QLabel, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtGui import QPainter, QImage
import os

from services.db_services import get_config

# Permisos por rol
ROL_PERMISSIONS = {
    'Admin':    [0, 1, 2, 3, 4, 5, 6, 7],
    'Gerente':  [0, 1, 2, 3, 4, 5, 7],
    'Vendedor': [1, 2, 4],
}

# SVG inline para cada ítem — monocromáticos, limpios
NAV_ICONS = {
    0: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/>
         <rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>
         </svg>""",  # Dashboard
    1: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/>
         <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>
         </svg>""",  # Ventas
    2: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
         <polyline points="14 2 14 8 20 8"/>
         <line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>
         <polyline points="10 9 9 9 8 9"/>
         </svg>""",  # Pedidos
    3: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8
                  a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>
         </svg>""",  # Inventario
    4: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
         <circle cx="9" cy="7" r="4"/>
         <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
         <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
         </svg>""",  # Clientes
    5: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <line x1="18" y1="20" x2="18" y2="10"/>
         <line x1="12" y1="20" x2="12" y2="4"/>
         <line x1="6" y1="20" x2="6" y2="14"/>
         </svg>""",  # Reportes
    6: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <circle cx="12" cy="12" r="3"/>
         <path d="M19.07 4.93a10 10 0 0 1 0 14.14M4.93 4.93a10 10 0 0 0 0 14.14"/>
         <path d="M12 2v2M12 20v2M2 12h2M20 12h2"/>
         </svg>""",  # Configuración
    7: """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
         <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78
                  l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>
         </svg>""",  # Fidelización
}

LOGOUT_ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
    <polyline points="16 17 21 12 16 7"/>
    <line x1="21" y1="12" x2="9" y2="12"/>
    </svg>"""


def _svg_to_icon(svg_str: str, color: str = "#FFFFFF", size: int = 18) -> QIcon:
    """Renderiza un SVG string con el color dado y retorna QIcon."""
    svg_colored = svg_str.replace('stroke="currentColor"', f'stroke="{color}"')
    svg_bytes = svg_colored.encode('utf-8')
    renderer = QSvgRenderer(svg_bytes)
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    return QIcon(QPixmap.fromImage(img))


class Sidebar(QFrame):
    nav_changed = pyqtSignal(int)
    logout_requested = pyqtSignal()

    def __init__(self, user_rol='Vendedor'):
        super().__init__()
        self.user_rol = user_rol
        self.setObjectName("SidebarFrame")
        self.setFixedWidth(200)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 16, 0, 16)
        layout.setSpacing(2)

        # ── Logo ───────────────────────────────────────────────────
        logo_container = QFrame()
        logo_container.setStyleSheet("background: transparent;")
        logo_lay = QVBoxLayout(logo_container)
        logo_lay.setContentsMargins(16, 8, 16, 12)
        logo_lay.setSpacing(4)

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        logo_path = os.path.join(base_dir, 'assets', 'white-logo.png')
        if not os.path.exists(logo_path):
            logo_path = os.path.join(base_dir, 'assets', 'logo.png')

        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignCenter)
        pix = QPixmap(logo_path)
        if not pix.isNull():
            lbl_logo.setPixmap(pix.scaled(60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo_lay.addWidget(lbl_logo)

        # Nombre del negocio — con wordwrap y tamaño adaptable
        nombre_negocio = get_config('nombre_negocio') or 'Fast Sale'
        lbl_brand = QLabel(nombre_negocio)
        lbl_brand.setWordWrap(True)
        lbl_brand.setAlignment(Qt.AlignCenter)
        lbl_brand.setStyleSheet("color: white; font-weight: bold; font-size: 13px;")
        lbl_brand.setMaximumWidth(168)  # respeta el sidebar
        logo_lay.addWidget(lbl_brand)

        lbl_rol = QLabel(self.user_rol)
        lbl_rol.setAlignment(Qt.AlignCenter)
        lbl_rol.setStyleSheet("color: #8EADCE; font-size: 10px; letter-spacing: 1px;")
        logo_lay.addWidget(lbl_rol)

        layout.addWidget(logo_container)

        # Separador
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: rgba(255,255,255,0.12); margin: 0 16px;")
        layout.addWidget(sep)
        layout.addSpacing(6)

        # ── Items de navegación ────────────────────────────────────
        self.buttons = []
        usa_fidelizacion = get_config('usa_fidelizacion') == '1'

        menu_items = [
            ("Dashboard",       0),
            ("Ventas",          1),
            ("Pedidos",         2),
            ("Inventario",      3),
            ("Clientes",        4),
            ("Reportes",        5),
            ("Configuración",   6),
            ("Fidelización",    7),
        ]

        allowed = ROL_PERMISSIONS.get(self.user_rol, [1, 2, 4])

        for text, index in menu_items:
            # Fidelización: solo visible si está activada
            if index == 7 and not usa_fidelizacion:
                self.buttons.append(None)
                continue

            btn = QPushButton(f"  {text}")
            btn.setObjectName("SideButton")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(40)
            btn.setIconSize(QSize(16, 16))

            icon_svg = NAV_ICONS.get(index, "")
            if icon_svg:
                btn.setIcon(_svg_to_icon(icon_svg, color="#A8C4D8", size=16))

            btn.clicked.connect(lambda checked, idx=index: self.handle_click(idx))
            layout.addWidget(btn)
            self.buttons.append(btn)
            btn.setVisible(index in allowed)

        layout.addStretch()

        # Separador
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet("color: rgba(255,255,255,0.12); margin: 0 16px;")
        layout.addWidget(sep2)

        # Botón cerrar sesión
        btn_exit = QPushButton("  Cerrar Sesión")
        btn_exit.setObjectName("SideButton")
        btn_exit.setMinimumHeight(40)
        btn_exit.setIconSize(QSize(16, 16))
        btn_exit.setIcon(_svg_to_icon(LOGOUT_ICON, color="#E74C3C", size=16))
        btn_exit.setStyleSheet("color: #E74C3C;")
        btn_exit.clicked.connect(self._confirmar_logout)
        layout.addWidget(btn_exit)

    def _confirmar_logout(self):
        from PyQt5.QtWidgets import QMessageBox
        resp = QMessageBox.question(
            self, "Cerrar Sesión",
            "¿Deseas cerrar la sesión actual?",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel)
        if resp == QMessageBox.Yes:
            self.logout_requested.emit()

    def handle_click(self, index):
        self.nav_changed.emit(index)
        self.set_active_button(index)

    def set_active_button(self, index):
        for i, btn in enumerate(self.buttons):
            if btn is None:
                continue
            active = (i == index)
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            # Cambiar color del icono según estado
            icon_svg = NAV_ICONS.get(i, "")
            if icon_svg:
                color = "#FFFFFF" if active else "#A8C4D8"
                btn.setIcon(_svg_to_icon(icon_svg, color=color, size=16))
