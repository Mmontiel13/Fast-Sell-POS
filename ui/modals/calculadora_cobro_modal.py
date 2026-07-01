"""Modal de calculadora de cobro para ventas rápidas."""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QDoubleSpinBox, QFormLayout, QPushButton, QMessageBox
)
from PyQt5.QtCore import Qt


class CalculadoraCobro(QDialog):
    """Calculadora para registrar pago recibido y dar cambio."""

    def __init__(self, total: float, parent=None):
        super().__init__(parent)
        self.total = total
        self.setWindowTitle("Cobro")
        self.setFixedSize(320, 240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        lbl_total = QLabel(f"Total a cobrar: <b>${total:.2f}</b>")
        lbl_total.setObjectName("SectionTitle")
        layout.addWidget(lbl_total)

        form = QFormLayout()
        self.spin_pago = QDoubleSpinBox()
        self.spin_pago.setRange(0, 999_999)
        self.spin_pago.setPrefix("$")
        self.spin_pago.setDecimals(2)
        self.spin_pago.setValue(total)
        self.spin_pago.valueChanged.connect(self._actualizar)
        form.addRow("Pago recibido:", self.spin_pago)
        layout.addLayout(form)

        self.lbl_cambio = QLabel("Cambio: $0.00")
        self.lbl_cambio.setObjectName("cambio_label")
        self.lbl_cambio.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_cambio)

        btns = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("ModalBtnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("Confirmar Venta")
        btn_ok.setObjectName("ModalBtnPrimary")
        btn_ok.clicked.connect(self._confirmar)
        btns.addWidget(btn_cancel)
        btns.addWidget(btn_ok)
        layout.addLayout(btns)

        # Stylesheet solo para lo que no puede ir en QSS global
        self.lbl_cambio.setStyleSheet(
            "font-size:20px; font-weight:bold; color:#27AE60;"
            "background:#F0FFF4; border-radius:8px; padding:10px;"
        )
        self._actualizar()

    def _actualizar(self):
        cambio = self.spin_pago.value() - self.total
        if cambio < 0:
            self.lbl_cambio.setText(f"Falta: ${abs(cambio):.2f}")
            self.lbl_cambio.setStyleSheet(
                "font-size:20px; font-weight:bold; color:#E74C3C;"
                "background:#FFF0F0; border-radius:8px; padding:10px;"
            )
        else:
            self.lbl_cambio.setText(f"Cambio: ${cambio:.2f}")
            self.lbl_cambio.setStyleSheet(
                "font-size:20px; font-weight:bold; color:#27AE60;"
                "background:#F0FFF4; border-radius:8px; padding:10px;"
            )

    def _confirmar(self):
        if self.spin_pago.value() < self.total:
            QMessageBox.warning(self, "Pago insuficiente",
                                "El monto recibido es menor al total.")
            return
        self.accept()
