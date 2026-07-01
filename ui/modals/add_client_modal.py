from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout, QFormLayout
from PyQt5.QtCore import Qt
from services.db_services import add_client
from ui.signals import app_signals

class AddClientModal(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Agregar Cliente")
        self.setFixedSize(380, 280)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Nuevo Cliente")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1B263B;")
        layout.addWidget(title)

        form = QFormLayout()
        self.txt_nombre = QLineEdit()
        self.txt_nombre.setPlaceholderText("Nombre completo")
        self.txt_telefono = QLineEdit()
        self.txt_telefono.setPlaceholderText("Teléfono")

        form.addRow("Nombre:", self.txt_nombre)
        form.addRow("Teléfono:", self.txt_telefono)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("ModalBtnSecondary")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save = QPushButton("Guardar")
        self.btn_save.setObjectName("ModalBtnPrimary")
        self.btn_save.clicked.connect(self.save_client)

        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_save)
        layout.addLayout(buttons)

    def save_client(self):
        nombre = self.txt_nombre.text().strip()
        telefono = self.txt_telefono.text().strip()
        if not nombre:
            self.txt_nombre.setStyleSheet("border: 2px solid #E74C3C;")
            return
        add_client(nombre, telefono)
        app_signals.data_updated.emit()
        self.accept()