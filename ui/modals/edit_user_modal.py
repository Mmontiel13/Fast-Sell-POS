from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout, QFormLayout, QComboBox
from PyQt5.QtCore import Qt
from services.db_services import update_user
from ui.signals import app_signals

class EditUserModal(QDialog):
    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("Editar Usuario")
        self.setFixedSize(520, 360)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Editar Usuario")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1B263B;")
        layout.addWidget(title)

        form = QFormLayout()
        self.txt_username = QLineEdit(self.user[1])
        self.txt_password = QLineEdit(self.user[2] or "")
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.cmb_role = QComboBox()
        self.cmb_role.addItems(["Admin", "Vendedor", "Gerente"])
        self.cmb_role.setCurrentText(self.user[3] or "Admin")
        self.cmb_status = QComboBox()
        self.cmb_status.addItems(["Activo", "Inactivo"])
        self.cmb_status.setCurrentText(self.user[4] or "Activo")

        form.addRow("Usuario:", self.txt_username)
        form.addRow("Contraseña:", self.txt_password)
        form.addRow("Rol:", self.cmb_role)
        form.addRow("Estado:", self.cmb_status)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("ModalBtnSecondary")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save = QPushButton("Guardar")
        self.btn_save.setObjectName("ModalBtnPrimary")
        self.btn_save.clicked.connect(self.save_user)

        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_save)
        layout.addLayout(buttons)

    def save_user(self):
        username = self.txt_username.text().strip()
        password = self.txt_password.text().strip()
        role = self.cmb_role.currentText()
        status = self.cmb_status.currentText()
        if not username:
            self.txt_username.setStyleSheet("border: 2px solid #E74C3C;")
            return
        update_user(self.user[0], username, password, role, status)
        app_signals.data_updated.emit()
        self.accept()