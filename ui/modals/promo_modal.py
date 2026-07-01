"""Modal para crear o editar una promoción de fidelización."""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QSpinBox, QDateEdit, QPushButton, QFormLayout, QCheckBox
)
from PyQt5.QtCore import QDate


class PromoModal(QDialog):
    """Formulario para crear/editar una Promocion de fidelización."""

    def __init__(self, parent=None, data=None):
        """
        data: tupla (id, nombre, desc, tipo, meta, premio, activa, f_ini, f_fin)
              Si es None se crea una nueva promoción.
        """
        super().__init__(parent)
        self._data = data
        self.setWindowTitle("Nueva Promoción" if data is None else "Editar Promoción")
        self.setMinimumWidth(420)
        self._build()
        if data:
            self._fill(data)
        self.adjustSize()

    # ── Construcción UI ─────────────────────────────────────────────
    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)

        lbl_titulo = QLabel("Nueva Promoción" if self._data is None else "Editar Promoción")
        lbl_titulo.setObjectName("SectionTitle")
        layout.addWidget(lbl_titulo)

        form = QFormLayout()
        form.setSpacing(10)

        self.txt_nombre = QLineEdit()
        self.txt_nombre.setPlaceholderText("Ej: Décima compra gratis, Café fiel...")

        self.txt_desc = QLineEdit()
        self.txt_desc.setPlaceholderText("Descripción breve (opcional)")

        self.cb_tipo = QComboBox()
        self.cb_tipo.addItems(["visitas", "monto"])
        self.cb_tipo.setToolTip("visitas = número de compras | monto = suma acumulada en $")

        self.sp_meta = QSpinBox()
        self.sp_meta.setRange(1, 99_999)
        self.sp_meta.setValue(10)
        self.sp_meta.setToolTip("Visitas o monto acumulado requerido para ganar el premio")

        self.txt_premio = QLineEdit()
        self.txt_premio.setPlaceholderText("Ej: Café gratis, 10% descuento, Producto de regalo")

        self.date_ini = QDateEdit(QDate.currentDate())
        self.date_ini.setCalendarPopup(True)
        self.date_ini.setDisplayFormat("yyyy-MM-dd")

        self.chk_sin_fin = QCheckBox("Sin fecha de fin")
        self.chk_sin_fin.setChecked(True)

        self.date_fin = QDateEdit(QDate.currentDate().addMonths(3))
        self.date_fin.setCalendarPopup(True)
        self.date_fin.setDisplayFormat("yyyy-MM-dd")
        self.date_fin.setVisible(False)
        self.chk_sin_fin.toggled.connect(lambda c: self.date_fin.setVisible(not c))

        form.addRow("Nombre *:", self.txt_nombre)
        form.addRow("Descripción:", self.txt_desc)
        form.addRow("Tipo de meta:", self.cb_tipo)
        form.addRow("Meta:", self.sp_meta)
        form.addRow("Premio:", self.txt_premio)
        form.addRow("Inicio:", self.date_ini)
        form.addRow("", self.chk_sin_fin)
        form.addRow("Fin:", self.date_fin)
        layout.addLayout(form)

        btns = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("ModalBtnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_ok = QPushButton("Guardar Promoción")
        btn_ok.setObjectName("ModalBtnPrimary")
        btn_ok.clicked.connect(self._save)

        btns.addWidget(btn_cancel)
        btns.addStretch()
        btns.addWidget(btn_ok)
        layout.addLayout(btns)

    def _fill(self, p):
        _, nombre, desc, tipo, meta, premio, activa, f_ini, f_fin = p
        self.txt_nombre.setText(nombre)
        self.txt_desc.setText(desc or "")
        idx = self.cb_tipo.findText(tipo)
        if idx >= 0:
            self.cb_tipo.setCurrentIndex(idx)
        self.sp_meta.setValue(meta)
        self.txt_premio.setText(premio)
        if f_ini:
            self.date_ini.setDate(QDate.fromString(f_ini, "yyyy-MM-dd"))
        if f_fin:
            self.chk_sin_fin.setChecked(False)
            self.date_fin.setDate(QDate.fromString(f_fin, "yyyy-MM-dd"))
            self.date_fin.setVisible(True)

    def _save(self):
        if not self.txt_nombre.text().strip():
            self.txt_nombre.setStyleSheet("border:2px solid #E74C3C;")
            return
        if not self.txt_premio.text().strip():
            self.txt_premio.setStyleSheet("border:2px solid #E74C3C;")
            return
        self.accept()

    # ── Datos ───────────────────────────────────────────────────────
    def get_data(self) -> dict:
        return {
            "nombre":       self.txt_nombre.text().strip(),
            "descripcion":  self.txt_desc.text().strip(),
            "tipo":         self.cb_tipo.currentText(),
            "meta":         self.sp_meta.value(),
            "premio":       self.txt_premio.text().strip(),
            "fecha_inicio": self.date_ini.date().toString("yyyy-MM-dd"),
            "fecha_fin":    ("" if self.chk_sin_fin.isChecked()
                             else self.date_fin.date().toString("yyyy-MM-dd")),
        }
