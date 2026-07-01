from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QHBoxLayout
from PyQt5.QtCore import Qt

class UpdateOrderStatusModal(QDialog):
    def __init__(self, parent=None, current_status=None):
        super().__init__(parent)
        self.setWindowTitle("Actualizar Estado")
        self.setFixedSize(360, 220)
        self.current_status = current_status
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Selecciona el nuevo estado")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1B263B;")
        layout.addWidget(title)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["En Fabricación", "Listo", "Entregado"])
        if self.current_status:
            self.status_combo.setCurrentText(self.current_status)
        layout.addWidget(self.status_combo)

        buttons = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("ModalBtnSecondary")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save = QPushButton("Guardar")
        self.btn_save.setObjectName("ModalBtnPrimary")
        self.btn_save.clicked.connect(self.accept)

        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_save)
        layout.addLayout(buttons)

    def selected_status(self):
        return self.status_combo.currentText()