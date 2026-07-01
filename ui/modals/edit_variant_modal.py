from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QDoubleSpinBox, QSpinBox, QPushButton, QCheckBox, QFrame
)
from PyQt5.QtCore import Qt
from services.db_services import get_connection, update_variant, get_config
from ui.signals import app_signals


class EditVariantModal(QDialog):
    def __init__(self, parent, variant_id: int):
        super().__init__(parent)
        self.variant_id = variant_id
        self.etiqueta = get_config('etiqueta_variante') or 'Talla'
        self.setWindowTitle(f"Editar {self.etiqueta}")
        self.setMinimumWidth(360)
        self._load_data()
        self._build_ui()
        self.adjustSize()

    def _load_data(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT talla, precio, cantidad_stock, "
            "COALESCE(stock_min_activo,0), COALESCE(stock_min_cantidad,0) "
            "FROM Variantes_Stock WHERE id_variante=?",
            (self.variant_id,))
        row = cur.fetchone()
        conn.close()
        self._talla, self._precio, self._stock = row[0], row[1], row[2]
        self._min_activo, self._min_can = bool(row[3]), row[4]

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)

        lbl = QLabel(f"Editar {self.etiqueta}")
        lbl.setObjectName("SectionTitle")
        layout.addWidget(lbl)

        form = QFormLayout()
        form.setSpacing(10)

        self.txt_talla = QLineEdit(str(self._talla))
        self.dsb_precio = QDoubleSpinBox()
        self.dsb_precio.setRange(0.01, 999_999)
        self.dsb_precio.setPrefix("$")
        self.dsb_precio.setValue(self._precio)

        self.sb_stock = QSpinBox()
        self.sb_stock.setRange(0, 99_999)
        self.sb_stock.setValue(self._stock)

        form.addRow(f"{self.etiqueta}:", self.txt_talla)
        form.addRow("Precio:", self.dsb_precio)
        form.addRow("Stock actual:", self.sb_stock)
        layout.addLayout(form)

        # Stock mínimo
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color:#E0E4E8;")
        layout.addWidget(sep)

        self.chk_min = QCheckBox("Activar stock mínimo para este producto")
        self.chk_min.setChecked(self._min_activo)
        self.chk_min.toggled.connect(self._toggle_min)
        layout.addWidget(self.chk_min)

        self.min_frame = QFrame()
        min_form = QFormLayout(self.min_frame)
        min_form.setContentsMargins(0, 4, 0, 0)
        min_form.setSpacing(8)
        self.sb_min_can = QSpinBox()
        self.sb_min_can.setRange(1, 99_999)
        self.sb_min_can.setValue(max(1, self._min_can))
        min_form.addRow("Cantidad mínima:", self.sb_min_can)
        self.min_frame.setVisible(self._min_activo)
        layout.addWidget(self.min_frame)

        btns = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("ModalBtnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("Guardar")
        btn_ok.setObjectName("ModalBtnPrimary")
        btn_ok.clicked.connect(self._save)
        btns.addWidget(btn_cancel)
        btns.addStretch()
        btns.addWidget(btn_ok)
        layout.addLayout(btns)

    def _toggle_min(self, checked):
        self.min_frame.setVisible(checked)
        self.adjustSize()

    def _save(self):
        talla = self.txt_talla.text().strip()
        if not talla:
            self.txt_talla.setStyleSheet("border:2px solid #E74C3C;")
            return
        update_variant(
            self.variant_id,
            talla,
            self.dsb_precio.value(),
            self.sb_stock.value(),
            stock_min_activo=1 if self.chk_min.isChecked() else 0,
            stock_min_cantidad=self.sb_min_can.value() if self.chk_min.isChecked() else 0,
        )
        app_signals.data_updated.emit()
        self.accept()
