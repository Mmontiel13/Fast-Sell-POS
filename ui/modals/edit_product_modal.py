from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QFileDialog, QWidget
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from services.db_services import update_product, get_config, get_full_image_path
from ui.signals import app_signals


class EditProductModal(QDialog):
    def __init__(self, parent, product_data):
        super().__init__(parent)
        self.product_data = product_data  # (id, nombre, tipo, cat1, cat2, foto_ruta, ...)
        self.image_path = product_data[5] or ""
        self.setWindowTitle("Editar Producto")
        self.setFixedSize(480, 600)
        self.init_ui()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Imagen arriba con previsualización
        img_section = QWidget()
        img_section.setStyleSheet("background:#F8F9FA; border-bottom:1px solid #E0E4E8;")
        img_layout = QVBoxLayout(img_section)
        img_layout.setContentsMargins(28, 20, 28, 20)
        img_layout.setSpacing(12)
        
        # Previsualización
        self.lbl_img_preview = QLabel()
        self.lbl_img_preview.setFixedSize(120, 120)
        self.lbl_img_preview.setScaledContents(True)
        self.lbl_img_preview.setAlignment(Qt.AlignCenter)
        self.lbl_img_preview.setStyleSheet(
            "background:#ECF0F1; border-radius:8px; border:2px solid #BDC3C7;")
        self.lbl_img_preview.setText("Sin\nFoto")
        self._update_image_preview()
        
        # Botón cambiar imagen
        btn_img = QPushButton("Cambiar imagen")
        btn_img.setStyleSheet("QPushButton { background-color: #1B263B; color: #FFFFFF; border-radius: 12px; font-weight: bold; font-size: 12px; } QPushButton:hover { background-color: #415A77; color: #FFFFFF; }")
        btn_img.setMaximumWidth(150)
        btn_img.clicked.connect(self._select_image)
        
        # Ruta de imagen
        self.lbl_img_path = QLabel(self.image_path or "Sin imagen")
        self.lbl_img_path.setStyleSheet("color:#7F8C8D; font-size:11px;")
        self.lbl_img_path.setWordWrap(True)
        
        img_layout.addWidget(self.lbl_img_preview, alignment=Qt.AlignCenter)
        img_layout.addWidget(btn_img, alignment=Qt.AlignCenter)
        img_layout.addWidget(self.lbl_img_path)
        outer.addWidget(img_section)

        # Contenido principal
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 20, 28, 16)
        layout.setSpacing(12)
        outer.addWidget(content)

        title = QLabel("Editar Producto")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1B263B;")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self.txt_nombre = QLineEdit(self.product_data[1])

        self.cb_tipo = QComboBox()
        tipos = get_config('tipos_productos') or 'General'
        self.cb_tipo.addItems([t.strip() for t in tipos.split(',') if t.strip()])
        self.cb_tipo.setCurrentText(self.product_data[2] or '')
        self.cb_tipo.currentTextChanged.connect(self._on_tipo_changed)

        form.addRow("Nombre:", self.txt_nombre)
        form.addRow("Tipo:", self.cb_tipo)
        layout.addLayout(form)

        # Categorías opcionales (cat1 / cat2) — solo visibles si están activas
        self.usa_cat1 = get_config('usa_cat1') == '1'
        self.usa_cat2 = get_config('usa_cat2') == '1'
        self.etiqueta_cat1 = get_config('etiqueta_cat1') or 'Categoría 1'
        self.etiqueta_cat2 = get_config('etiqueta_cat2') or 'Categoría 2'
        valores_cat1 = get_config('valores_cat1') or ''
        valores_cat2 = get_config('valores_cat2') or ''

        self.cat_form = QFormLayout()
        self.cat_form.setSpacing(8)

        # cat1
        if self.usa_cat1:
            vals1 = [v.strip() for v in valores_cat1.split(',') if v.strip()]
            if vals1:
                self.widget_cat1 = QComboBox()
                self.widget_cat1.addItem("— Sin asignar —", "")
                self.widget_cat1.addItems(vals1)
                current1 = self.product_data[3] or ''
                idx = self.widget_cat1.findText(current1)
                if idx >= 0:
                    self.widget_cat1.setCurrentIndex(idx)
            else:
                self.widget_cat1 = QLineEdit(self.product_data[3] or '')
                self.widget_cat1.setPlaceholderText(f"Valor de {self.etiqueta_cat1}...")
            self.cat_form.addRow(f"{self.etiqueta_cat1}:", self.widget_cat1)
        else:
            self.widget_cat1 = None

        # cat2
        if self.usa_cat2:
            vals2 = [v.strip() for v in valores_cat2.split(',') if v.strip()]
            if vals2:
                self.widget_cat2 = QComboBox()
                self.widget_cat2.addItem("— Sin asignar —", "")
                self.widget_cat2.addItems(vals2)
                current2 = self.product_data[4] or ''
                idx = self.widget_cat2.findText(current2)
                if idx >= 0:
                    self.widget_cat2.setCurrentIndex(idx)
            else:
                self.widget_cat2 = QLineEdit(self.product_data[4] or '')
                self.widget_cat2.setPlaceholderText(f"Valor de {self.etiqueta_cat2}...")
            self.cat_form.addRow(f"{self.etiqueta_cat2}:", self.widget_cat2)
        else:
            self.widget_cat2 = None

        self.cat_widget = QWidget()
        self.cat_widget.setLayout(self.cat_form)
        self.cat_widget.setStyleSheet(
            "background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8; padding:4px;")
        self.cat_widget.setVisible(self.usa_cat1 or self.usa_cat2)
        layout.addWidget(self.cat_widget)

        # Control de stock por producto — solo visible en modo "Híbrido"
        from PyQt5.QtWidgets import QCheckBox
        self.modo_stock = get_config('modo_stock') or 'estandar'
        self.chk_controla_stock = QCheckBox("Este producto controla stock")
        self.chk_controla_stock.setToolTip(
            "Desactívalo si este producto se prepara/fabrica al momento\n"
            "y no necesitas llevar un conteo de inventario.")
        # product_data[11] = controla_stock
        controla_stock_actual = self.product_data[11] if len(self.product_data) > 11 else 1
        self.chk_controla_stock.setChecked(bool(controla_stock_actual))
        self.chk_controla_stock.setVisible(self.modo_stock == 'hibrido')
        layout.addWidget(self.chk_controla_stock)

        layout.addStretch()

        # Footer
        footer = QWidget()
        footer.setStyleSheet("background:white; border-top:1px solid #E0E4E8;")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(28, 10, 28, 10)
        f_layout.setSpacing(10)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setStyleSheet("QPushButton { background-color: #1B263B; color: #FFFFFF; border-radius: 12px; font-weight: bold; font-size: 16px; } QPushButton:hover { background-color: #415A77; color: #FFFFFF; }")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Guardar Cambios")
        btn_save.setStyleSheet("QPushButton { background-color: #1B263B; color: #FFFFFF; border-radius: 12px; font-weight: bold; font-size: 16px; } QPushButton:hover { background-color: #415A77; color: #FFFFFF; }")
        btn_save.clicked.connect(self._save)
        f_layout.addStretch()
        f_layout.addWidget(btn_cancel)
        f_layout.addWidget(btn_save)
        outer.addWidget(footer)

    def _on_tipo_changed(self, tipo):
        # Las categorías se muestran siempre que estén activas, sin depender del tipo
        self.cat_widget.setVisible(self.usa_cat1 or self.usa_cat2)
        self.adjustSize()

    def _select_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Imagen", "", "Imágenes (*.png *.jpg *.jpeg)")
        if path:
            self.image_path = path
            self.lbl_img_path.setText(path)
            self._update_image_preview()

    def _update_image_preview(self):
        if self.image_path:
            try:
                full_path = get_full_image_path(self.image_path)
                pixmap = QPixmap(full_path)
                if not pixmap.isNull():
                    self.lbl_img_preview.setPixmap(pixmap)
                    self.lbl_img_preview.setStyleSheet("")
                else:
                    self.lbl_img_preview.setText("Error\nde imagen")
                    self.lbl_img_preview.setStyleSheet(
                        "background:#ECF0F1; border-radius:8px; border:2px solid #E74C3C;")
            except:
                self.lbl_img_preview.setText("Ruta\ninválida")
                self.lbl_img_preview.setStyleSheet(
                    "background:#ECF0F1; border-radius:8px; border:2px solid #E74C3C;")
        else:
            self.lbl_img_preview.setText("Sin\nFoto")
            self.lbl_img_preview.setStyleSheet(
                "background:#ECF0F1; border-radius:8px; border:2px solid #BDC3C7;")

    def _get_val(self, widget):
        if widget is None:
            return ''
        if isinstance(widget, QComboBox):
            return widget.currentData() if widget.currentData() != "" else widget.currentText()
        return widget.text().strip()

    def _save(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            self.txt_nombre.setStyleSheet("border:2px solid #E74C3C;")
            return
        # Preservar valores existentes que este modal no edita directamente
        tiene_variantes = bool(self.product_data[8]) if len(self.product_data) > 8 else True
        precio_base     = self.product_data[9]  if len(self.product_data) > 9  else 0.0
        stock_base      = self.product_data[10] if len(self.product_data) > 10 else 0

        if self.modo_stock == 'estandar':
            controla_stock = 1
        elif self.modo_stock == 'sin_stock':
            controla_stock = 0
        else:  # hibrido
            controla_stock = 1 if self.chk_controla_stock.isChecked() else 0

        update_product(
            self.product_data[0],
            nombre,
            self.cb_tipo.currentText(),
            self._get_val(self.widget_cat1),
            self._get_val(self.widget_cat2),
            self.image_path,
            tiene_variantes,
            precio_base,
            stock_base,
            controla_stock,
        )
        app_signals.data_updated.emit()
        self.accept()
