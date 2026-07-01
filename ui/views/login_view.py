import os
import sys
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QFrame, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from services.db_services import authenticate_user


def resource_path(relative_path: str) -> str:
    """Resuelve ruta de recursos para desarrollo y PyInstaller (onefile/onedir)."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS  # PyInstaller onefile
    elif getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)  # PyInstaller onedir
    else:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative_path)

class LoginView(QWidget):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # LADO IZQUIERDO: Imagen
        self.side_image = QLabel()
        auth_bg_path = resource_path(os.path.join('assets', 'auth_bg.png'))
        pixmap_side = QPixmap(auth_bg_path)
        self.side_image.setPixmap(pixmap_side)
        self.side_image.setScaledContents(False)
        # Importante: Permitir que la imagen se reduzca si es necesario
        self.side_image.setMinimumWidth(400) 
        self.side_image.setAlignment(Qt.AlignCenter)
        
        # LADO DERECHO: Contenedor Blanco
        form_container = QWidget()
        form_container.setObjectName("LoginContainer")
        form_layout = QVBoxLayout(form_container)
        
        # --- CAMBIO AQUÍ: Usamos Stretch para centrar verticalmente ---
        form_layout.addStretch(1) 

        inner_form = QFrame()
        inner_form.setObjectName("CardFrame")
        inner_form.setFixedWidth(400)
        inner_layout = QVBoxLayout(inner_form)
        inner_layout.setSpacing(12) # Reducimos un poco el espacio

        # Logo
        self.logo = QLabel()
        logo_path = resource_path(os.path.join('assets', 'logo.png'))
        pixmap_logo = QPixmap(logo_path)
        if not pixmap_logo.isNull():
            self.logo.setPixmap(pixmap_logo.scaled(80, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo.setAlignment(Qt.AlignCenter)
        
        # Títulos
        title = QLabel("Inicio de Sesión")
        title.setStyleSheet("font-size: 26px; font-weight: bold; color: #1B263B; margin-top: 10px;")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Bienvenido, ingresa tus credenciales para administrar tu negocio")
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #7F8C8D; font-size: 13px; margin-bottom: 10px;")

        # Inputs
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Usuario")
        self.user_input.setFixedHeight(45)

        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Contraseña")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setFixedHeight(45)

        # Botón
        self.btn_login = QPushButton("Entrar")
        self.btn_login.setObjectName("BtnPrimary")
        
        self.btn_login.setFixedHeight(50)
        self.btn_login.setCursor(Qt.PointingHandCursor)
        self.btn_login.clicked.connect(self.handle_login)

        # Agregamos todo al layout interno
        inner_layout.addWidget(self.logo)
        inner_layout.addWidget(title)
        inner_layout.addWidget(subtitle)
        inner_layout.addWidget(QLabel("<b>Usuario</b>"))
        inner_layout.addWidget(self.user_input)
        inner_layout.addWidget(QLabel("<b>Contraseña</b>"))
        inner_layout.addWidget(self.pass_input)
        inner_layout.addSpacing(10) # Espacio antes del botón
        inner_layout.addWidget(self.btn_login)
        
        # Centramos el inner_form horizontalmente dentro del form_layout
        form_layout.addWidget(inner_form, 0, Qt.AlignHCenter)
        
        form_layout.addStretch(1) # Stretch final

        main_layout.addWidget(self.side_image, 1)
        main_layout.addWidget(form_container, 1)

    def handle_login(self):
        user = self.user_input.text().strip()
        password = self.pass_input.text()
        
        if not user or not password:
            QMessageBox.warning(self, "Error", "Ingresa usuario y contraseña")
            return

        result = authenticate_user(user, password)
        
        if result:
            user_id, rol = result
            self.on_login_success(user_id, rol)
        else:
            QMessageBox.warning(self, "Error", "Usuario o contraseña incorrectos")