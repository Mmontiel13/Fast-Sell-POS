from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QFormLayout, QFileDialog, QCheckBox, QDoubleSpinBox,
    QSpinBox, QWidget, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from services.db_services import add_base_product, get_config
from ui.signals import app_signals


class AddProductModal(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo Producto")
        self.image_path = ""
        self.etiqueta_variante = get_config('etiqueta_variante') or 'Talla'
        self.usa_cat1      = get_config('usa_cat1') == '1'
        self.usa_cat2      = get_config('usa_cat2') == '1'
        self.etiqueta_cat1 = get_config('etiqueta_cat1') or 'Categoría 1'
        self.etiqueta_cat2 = get_config('etiqueta_cat2') or 'Categoría 2'
        self.valores_cat1  = get_config('valores_cat1') or ''
        self.valores_cat2  = get_config('valores_cat2') or ''
        self.modo_stock    = get_config('modo_stock') or 'estandar'
        self.init_ui()
        # Ajustar tamaño al contenido real
        self.adjustSize()
        self.setFixedSize(self.sizeHint())

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 18)
        layout.setSpacing(12)

        # ── Título ─────────────────────────────────────────────────
        title = QLabel("Registrar Producto")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1B263B;")
        layout.addWidget(title)

        # ── Imagen ─────────────────────────────────────────────────
        img_row = QHBoxLayout()
        img_row.setSpacing(12)
        self.lbl_img = QLabel()
        self.lbl_img.setFixedSize(72, 72)
        self.lbl_img.setScaledContents(True)
        self.lbl_img.setStyleSheet(
            "background:#ECF0F1; border-radius:8px; border:2px dashed #BDC3C7;")
        self.lbl_img.setAlignment(Qt.AlignCenter)
        self.lbl_img.setText("Sin\nFoto")
        btn_img = QPushButton("Seleccionar imagen")
        btn_img.setObjectName("BtnPrimary")
        btn_img.clicked.connect(self._select_image)
        img_row.addWidget(self.lbl_img)
        img_row.addWidget(btn_img)
        img_row.addStretch()
        layout.addLayout(img_row)

        # ── Campos base ────────────────────────────────────────────
        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.txt_nombre = QLineEdit()
        self.txt_nombre.setPlaceholderText("Escribe el nombre del producto...")
        self.txt_nombre.setMinimumWidth(260)

        tipos_raw = get_config('tipos_productos') or 'General'
        self.cb_tipo = QComboBox()
        self.cb_tipo.addItems([t.strip() for t in tipos_raw.split(',') if t.strip()])

        form.addRow("Nombre *:", self.txt_nombre)
        form.addRow("Tipo:", self.cb_tipo)
        layout.addLayout(form)

        # ── Categorías opcionales ──────────────────────────────────
        self.widget_cat1 = None
        self.widget_cat2 = None
        if self.usa_cat1 or self.usa_cat2:
            cat_frame = QFrame()
            cat_frame.setStyleSheet(
                "background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8;")
            cat_layout = QFormLayout(cat_frame)
            cat_layout.setContentsMargins(10, 8, 10, 8)
            cat_layout.setSpacing(8)
            if self.usa_cat1:
                self.widget_cat1 = self._build_cat_widget(
                    self.etiqueta_cat1, self.valores_cat1, cat_layout)
            if self.usa_cat2:
                self.widget_cat2 = self._build_cat_widget(
                    self.etiqueta_cat2, self.valores_cat2, cat_layout)
            layout.addWidget(cat_frame)

        # ── Separador ─────────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #E0E4E8;")
        layout.addWidget(sep)

        # ── Toggle variantes ───────────────────────────────────────
        _ej_variantes = {
            "Talla":        "ej: S, M, L, XL",
            "Tamaño":       "ej: Chico, Mediano, Grande",
            "Sabor":        "ej: Vainilla, Chocolate",
            "Color":        "ej: Rojo, Azul, Negro",
            "Presentación": "ej: 250 ml, 1 L",
            "Tipo":         "ej: Simple, Doble",
        }.get(self.etiqueta_variante,
               f"ej: {self.etiqueta_variante} 1, {self.etiqueta_variante} 2")
        self.chk_variantes = QCheckBox(
            f"Tiene {self.etiqueta_variante.lower()}s  ({_ej_variantes})")
        self.chk_variantes.setChecked(True)
        self.chk_variantes.toggled.connect(self._toggle_simple)
        layout.addWidget(self.chk_variantes)

        # Control de stock por producto — solo visible en modo "Híbrido"
        self.chk_controla_stock = QCheckBox("Este producto controla stock")
        self.chk_controla_stock.setChecked(True)
        self.chk_controla_stock.setToolTip(
            "Desactívalo si este producto se prepara/fabrica al momento\n"
            "y no necesitas llevar un conteo de inventario.")
        self.chk_controla_stock.setVisible(self.modo_stock == 'hibrido')
        layout.addWidget(self.chk_controla_stock)

        # ── Campos producto simple ─────────────────────────────────
        self.simple_frame = QFrame()
        simple_form = QFormLayout(self.simple_frame)
        simple_form.setContentsMargins(0, 4, 0, 0)
        simple_form.setSpacing(8)
        self.dsb_precio = QDoubleSpinBox()
        self.dsb_precio.setRange(0.01, 999999)
        self.dsb_precio.setPrefix("$")
        self.sb_stock = QSpinBox()
        self.sb_stock.setRange(0, 9999)
        simple_form.addRow("Precio:", self.dsb_precio)
        simple_form.addRow("Stock inicial:", self.sb_stock)
        self.simple_frame.setVisible(False)
        layout.addWidget(self.simple_frame)

        # ── Botones ────────────────────────────────────────────────
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet("color: #E0E4E8;")
        layout.addWidget(sep2)

        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("ModalBtnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Guardar Producto")
        btn_save.setObjectName("ModalBtnPrimary")
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

    def _build_cat_widget(self, etiqueta, valores_raw, form):
        vals = [v.strip() for v in valores_raw.split(',') if v.strip()]
        if vals:
            w = QComboBox()
            w.addItem(f"— Sin {etiqueta} —", "")
            w.addItems(vals)
        else:
            w = QLineEdit()
            w.setPlaceholderText(f"Escribe el/la {etiqueta}...")
        form.addRow(f"{etiqueta}:", w)
        return w

    def _toggle_simple(self, checked):
        self.simple_frame.setVisible(not checked)
        self.adjustSize()
        self.setFixedSize(self.sizeHint())

    def _get_val(self, widget):
        if widget is None:
            return ''
        if isinstance(widget, QComboBox):
            d = widget.currentData()
            return d if d else widget.currentText()
        return widget.text().strip()

    def _save(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            self.txt_nombre.setStyleSheet(
                "border:2px solid #E74C3C; border-radius:6px; padding:6px;")
            return
        tiene_variantes = self.chk_variantes.isChecked()
        # Filter out placeholder values
        cat1_val = self._get_val(self.widget_cat1)
        cat2_val = self._get_val(self.widget_cat2)
        if cat1_val.startswith('— Sin'):
            cat1_val = ''
        if cat2_val.startswith('— Sin'):
            cat2_val = ''
        if self.modo_stock == 'estandar':
            controla_stock = 1
        elif self.modo_stock == 'sin_stock':
            controla_stock = 0
        else:  # hibrido
            controla_stock = 1 if self.chk_controla_stock.isChecked() else 0

        add_base_product(
            nombre,
            self.cb_tipo.currentText(),
            cat1_val,
            cat2_val,
            self.image_path,
            tiene_variantes,
            self.dsb_precio.value() if not tiene_variantes else 0.0,
            self.sb_stock.value()   if not tiene_variantes else 0,
            controla_stock,
        )
        app_signals.data_updated.emit()
        self.accept()

    def _select_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Imagen", "", "Imágenes (*.png *.jpg *.jpeg)")
        if path:
            self.image_path = path
            pix = QPixmap(path)
            if not pix.isNull():
                self.lbl_img.setPixmap(pix)
                self.lbl_img.setText("")
