"""Modal de anticipo opcional al crear un pedido."""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QDoubleSpinBox, QFormLayout, QPushButton, QFrame
)


class AnticipoPedido(QDialog):
    """Diálogo opcional para registrar anticipo al crear un pedido."""

    def __init__(self, total: float, parent=None):
        super().__init__(parent)
        self.total = total
        self.setWindowTitle("Anticipo del Pedido")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(16)

        # Encabezado con color primario
        header = QFrame()
        header.setObjectName("ModalHeader")
        h_lay = QVBoxLayout(header)
        h_lay.setContentsMargins(16, 12, 16, 12)

        lbl_titulo = QLabel("Nuevo Pedido")
        lbl_titulo.setStyleSheet("color:#8EADCE; font-size:12px; font-weight:bold;")

        lbl_monto = QLabel(f"${total:.2f}")
        lbl_monto.setStyleSheet("color:white; font-size:26px; font-weight:bold;")

        h_lay.addWidget(lbl_titulo)
        h_lay.addWidget(lbl_monto)
        layout.addWidget(header)

        lbl_q = QLabel("¿El cliente deja un anticipo?")
        lbl_q.setObjectName("MetaLabel")
        layout.addWidget(lbl_q)

        form = QFormLayout()
        form.setSpacing(10)
        self.spin_anticipo = QDoubleSpinBox()
        self.spin_anticipo.setRange(0, total)
        self.spin_anticipo.setPrefix("$")
        self.spin_anticipo.setDecimals(2)
        self.spin_anticipo.setValue(0)
        form.addRow("Anticipo:", self.spin_anticipo)
        layout.addLayout(form)

        self.lbl_restante = QLabel(f"Saldo pendiente: ${total:.2f}")
        self._set_restante_style("#E67E22")
        self.spin_anticipo.valueChanged.connect(self._actualizar)
        layout.addWidget(self.lbl_restante)

        btns = QHBoxLayout()
        btns.setSpacing(10)

        btn_sin = QPushButton("Sin anticipo")
        btn_sin.setObjectName("ModalBtnSecondary")
        btn_sin.setMinimumHeight(40)
        btn_sin.clicked.connect(lambda: (self.spin_anticipo.setValue(0), self.accept()))

        btn_ok = QPushButton("Confirmar Pedido")
        btn_ok.setObjectName("ModalBtnPrimary")
        btn_ok.setMinimumHeight(40)
        btn_ok.clicked.connect(self.accept)

        btns.addWidget(btn_sin)
        btns.addWidget(btn_ok)
        layout.addLayout(btns)
        self.adjustSize()

    def _actualizar(self, v: float):
        restante = self.total - v
        self.lbl_restante.setText(f"Saldo pendiente: ${restante:.2f}")
        self._set_restante_style("#E74C3C" if restante > 0 else "#27AE60")

    def _set_restante_style(self, color: str):
        self.lbl_restante.setStyleSheet(
            f"font-size:13px; color:{color}; background:#F8F9FA;"
            "border-radius:6px; padding:8px;"
        )

    def get_anticipo(self) -> float:
        return self.spin_anticipo.value()
