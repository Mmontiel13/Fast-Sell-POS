from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QDoubleSpinBox, QSpinBox, QPushButton,
                             QFormLayout, QFrame, QMessageBox, QCheckBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from services.db_services import add_variant, variant_exists, get_full_image_path, get_config, producto_usa_stock
from ui.signals import app_signals


class AddVariantModal(QDialog):
    def __init__(self, parent, product_data):
        super().__init__(parent)
        self.product_data = product_data
        # Etiqueta dinámica según el negocio
        self.etiqueta = get_config('etiqueta_variante') or 'Talla'
        self.setWindowTitle(f"Agregar {self.etiqueta}")
        self.setFixedSize(450, 600)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        # Referencia visual del producto
        ref_layout = QHBoxLayout()
        self.lbl_ref_image = QLabel()
        self.lbl_ref_image.setFixedSize(120, 120)
        self.lbl_ref_image.setScaledContents(True)
        # self.lbl_ref_image.setStyleSheet("background-color: #BDC3C7; border-radius: 4px;")
        if self.product_data[5]:
            full_path = get_full_image_path(self.product_data[5])
            pixmap = QPixmap(full_path)
            if not pixmap.isNull():
                self.lbl_ref_image.setPixmap(pixmap)
                self.lbl_ref_image.setStyleSheet("")
        ref_layout.addWidget(self.lbl_ref_image)

        ref_text = QVBoxLayout()
        ref_text.addWidget(QLabel(f"<b>Agregando {self.etiqueta.lower()} a:</b>"))
        lbl_name = QLabel(self.product_data[1])
        lbl_name.setStyleSheet("font-size: 12px; color: #1B263B; font-weight: bold; border: none;")
        ref_text.addWidget(lbl_name)
        ref_layout.addLayout(ref_text)

        ref_frame = QFrame()
        ref_frame.setStyleSheet("background-color: #F8F9FA; padding: 12px; border-radius: 10px; border: 1px solid #E0E4E8;")
        ref_frame_layout = QVBoxLayout(ref_frame)
        ref_frame_layout.addLayout(ref_layout)
        layout.addWidget(ref_frame)

        # Formulario
        form_layout = QFormLayout()
        form_layout.setSpacing(12)

        self.txt_talla = QLineEdit()
        # Placeholder dinámico según negocio
        _ph_map = {
            'Talla':        'Ej: XS, S, M, L, XL  /  32, 34, 36',
            'Tamaño':       'Ej: Chico, Mediano, Grande, Extra Grande',
            'Sabor':        'Ej: Vainilla, Chocolate, Fresa, Mango',
            'Color':        'Ej: Rojo, Azul, Negro, Blanco',
            'Presentación': 'Ej: 250 ml, 500 ml, 1 L',
            'Tipo':         'Ej: Simple, Doble, Especial',
            'Nivel':        'Ej: Básico, Intermedio, Avanzado',
            'Fragancia':    'Ej: Lavanda, Rosa, Sin fragancia',
        }
        placeholder = _ph_map.get(
            self.etiqueta,
            f'Ej: {self.etiqueta} A, {self.etiqueta} B, {self.etiqueta} C'
        )
        self.txt_talla.setPlaceholderText(placeholder)
        self.txt_talla.textChanged.connect(lambda: self.txt_talla.setStyleSheet(""))

        self.dsb_precio = QDoubleSpinBox()
        self.dsb_precio.setRange(0.01, 99999.0)
        self.dsb_precio.setValue(0.00)
        self.dsb_precio.setPrefix("$")

        self.sb_stock = QSpinBox()
        self.sb_stock.setRange(0, 9999)
        self.sb_stock.setValue(0)
        # product_data[11] = controla_stock del producto (puede no existir en tuplas antiguas)
        _controla_stock_producto = self.product_data[11] if len(self.product_data) > 11 else 1
        self.sin_stock = not producto_usa_stock(_controla_stock_producto)

        form_layout.addRow(f"{self.etiqueta}:", self.txt_talla)
        form_layout.addRow("Precio de venta:", self.dsb_precio)
        if not self.sin_stock:
            form_layout.addRow("Stock inicial:", self.sb_stock)
        layout.addLayout(form_layout)

        # Stock mínimo (sección colapsable)
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color:#E0E4E8;")
        layout.addWidget(sep)
        self.chk_min = QCheckBox("Activar stock mínimo")
        self.chk_min.toggled.connect(self._toggle_min)
        layout.addWidget(self.chk_min)
        self.min_frame = QFrame()
        min_form = QFormLayout(self.min_frame)
        min_form.setContentsMargins(0,2,0,0); min_form.setSpacing(6)
        self.sb_min_can = QSpinBox()
        self.sb_min_can.setRange(1, 99999); self.sb_min_can.setValue(3)
        min_form.addRow("Cantidad mínima:", self.sb_min_can)
        self.min_frame.setVisible(False)
        layout.addWidget(self.min_frame)

        hint = QLabel(f"* Puedes agregar múltiples {self.etiqueta.lower()}s separadas por coma.")
        hint.setStyleSheet("color: #7F8C8D; font-size: 11px;")
        layout.addWidget(hint)

        # Botones
        btn_layout = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("ModalBtnSecondary")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save = QPushButton(f"Confirmar {self.etiqueta}")
        self.btn_save.setObjectName("ModalBtnPrimary")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_variant)
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)

    def _toggle_min(self, checked):
        self.min_frame.setVisible(checked)
        self.adjustSize()

    def save_variant(self):
        input_vals = self.txt_talla.text().strip()
        precio = self.dsb_precio.value()
        stock = self.sb_stock.value()

        if not input_vals:
            self.txt_talla.setStyleSheet("border: 2px solid #E74C3C;")
            return

        valores = [v.strip() for v in input_vals.split(",") if v.strip()]
        duplicadas, agregadas = [], []
        for val in valores:
            if variant_exists(self.product_data[0], val):
                duplicadas.append(val)
            else:
                stock_min_activo = 1 if self.chk_min.isChecked() else 0
                stock_min_can = self.sb_min_can.value() if self.chk_min.isChecked() else 0
                add_variant(self.product_data[0], val, precio, stock,
                            stock_min_activo, stock_min_can)
                agregadas.append(val)

        msg = ""
        if agregadas:
            msg += f"✔ Agregadas: {', '.join(agregadas)}\n"
        if duplicadas:
            msg += f"⚠ Ya existían: {', '.join(duplicadas)}"
        QMessageBox.information(self, "Resultado", msg)
        app_signals.data_updated.emit()
        self.accept()
