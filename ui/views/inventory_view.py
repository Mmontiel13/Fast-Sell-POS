from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QScrollArea, QTableWidget, QTableWidgetItem,
    QLabel, QHeaderView, QFrame, QMessageBox, QFileDialog
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QIcon
from services.db_services import get_products, get_variants, add_base_product, get_full_image_path, delete_variant, update_stock, delete_product, get_config
from ui.components.search_bar import SearchBar
from ui.signals import app_signals


# Widget personalizado para la "tarjeta" de producto en la lista izquierda
class ProductCard(QFrame):
    clicked = pyqtSignal(object) # Señal que emite el producto completo al hacer clic
    
    def __init__(self, product_data):
        super().__init__()
        self.product_data = product_data # (id, nombre, tipo, cat1, cat2, foto_ruta, total_stock, total_variants)
        if self.product_data[5]:
            full_path = get_full_image_path(self.product_data[5])
            pixmap = QPixmap(full_path)
        self.init_ui()

    def init_ui(self):
        self.setObjectName("ProductCard")
        # Estilos específicos para la tarjeta (puedes mover esto a style.qss)
        # Styles defined in style.qss via QFrame#ProductCard
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Imagen (Icono)
        self.lbl_image = QLabel()
        self.lbl_image.setFixedSize(60, 60)
        self.lbl_image.setScaledContents(True)
        if self.product_data[5]: # foto_ruta
            full_path = get_full_image_path(self.product_data[5])
            pixmap = QPixmap(full_path)
            if not pixmap.isNull():
                self.lbl_image.setPixmap(pixmap)
            else:
                 self.lbl_image.setStyleSheet("background-color: #BDC3C7; border-radius: 4px;") # Placeholder
        else:
            self.lbl_image.setStyleSheet("background-color: #BDC3C7; border-radius: 4px;") # Placeholder
        layout.addWidget(self.lbl_image)
        
        # Detalles de texto
        details = QVBoxLayout()
        name = QLabel(self.product_data[1]) # nombre
        name.setStyleSheet("font-weight: bold; font-size: 15px; color: #1B263B;")
        
        type_school = QLabel(self.product_data[2])  # tipo
        type_school.setStyleSheet("color: #7F8C8D; font-size: 12px;")
        
        stock_total = self.product_data[6] or 0
        total_variants = self.product_data[7]
        etiqueta_v = get_config("etiqueta_variante") or "Talla"
        if total_variants == 0:
            totals_text = f"{stock_total} unidades"
        elif total_variants == 1:
            totals_text = f"{stock_total} unidades | 1 {etiqueta_v}"
        else:
            totals_text = f"{stock_total} unidades | {total_variants} {etiqueta_v}s"
        totals = QLabel(totals_text)
        totals.setStyleSheet("color: #2C3E50; font-size: 13px; font-weight: 500;")
        
        details.addWidget(name)
        details.addWidget(type_school)
        details.addWidget(totals)
        layout.addLayout(details)
        layout.addStretch() # Empuja el icono de flecha

        # Icono de selección
        lbl_arrow = QLabel("▶")
        lbl_arrow.setStyleSheet("color: #415A77; font-size: 18px;")
        layout.addWidget(lbl_arrow)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.product_data)


class InventoryView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_products()
        app_signals.data_updated.connect(self.refresh)

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # --- PANEL IZQUIERDO: Catálogo ---
        left_panel = QVBoxLayout()
        
        header_left = QHBoxLayout()
        header_left.addWidget(QLabel("<b>Catálogo</b>"))
        header_left.addStretch()
        self.btn_add_product = QPushButton("+ Nuevo Producto")
        self.btn_add_product.setCursor(Qt.PointingHandCursor)
        self.btn_add_product.clicked.connect(self.open_add_product_modal)
        header_left.addWidget(self.btn_add_product)
        
        self.search_bar = SearchBar("Buscar producto...", on_change=self.load_products)
        
        # ScrollArea para la lista de tarjetas
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("background-color: transparent; border: none;")
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setAlignment(Qt.AlignTop)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(0)
        self.scroll_area.setWidget(self.list_container)
        
        left_panel.addLayout(header_left)
        left_panel.addWidget(self.search_bar)
        left_panel.addWidget(self.scroll_area)

        # --- PANEL DERECHO: Detalles (El editor) ---
        self.details_panel = QFrame()
        self.details_panel.setObjectName("DetailPanel")
        right_layout = QVBoxLayout(self.details_panel)
        right_layout.setContentsMargins(20, 20, 20, 20)

        # Cabecera Detalles
        header_right = QHBoxLayout()
        header_right.addWidget(QLabel("<b style='font-size: 18px;'>Detalles del Producto</b>"))
        header_right.addStretch()
        # Etiqueta dinámica para el botón de variante
        from services.db_services import get_config as _gcfg
        _etiqueta = _gcfg('etiqueta_variante') or 'Talla'

        self.btn_add_variant = QPushButton(f"＋ {_etiqueta}")
        self.btn_add_variant.setToolTip(f"Agregar nueva {_etiqueta.lower()} al producto")
        self.btn_add_variant.setCursor(Qt.PointingHandCursor)
        self.btn_add_variant.setObjectName("BtnPrimary")
        self.btn_add_variant.setDisabled(True)
        self.btn_add_variant.clicked.connect(self.open_add_variant_modal)

        self.btn_edit_product = QPushButton("✏ Editar Producto")
        self.btn_edit_product.setToolTip("Editar nombre, tipo y categorías")
        self.btn_edit_product.setCursor(Qt.PointingHandCursor)
        self.btn_edit_product.setObjectName("BtnAccent")
        self.btn_edit_product.setDisabled(True)
        self.btn_edit_product.clicked.connect(self.open_edit_product_modal)

        self.btn_delete_product = QPushButton("🗑 Eliminar")
        self.btn_delete_product.setToolTip("Eliminar producto y todas sus variantes")
        self.btn_delete_product.setCursor(Qt.PointingHandCursor)
        self.btn_delete_product.setObjectName("BtnDanger")
        self.btn_delete_product.setDisabled(True)
        self.btn_delete_product.clicked.connect(self.delete_product)

        header_right.addWidget(self.btn_add_variant)
        header_right.addWidget(self.btn_edit_product)
        header_right.addWidget(self.btn_delete_product)
        right_layout.addLayout(header_right)

        # Área de Información Principal con IMAGEN GRANDE
        info_layout = QHBoxLayout()
        
        self.lbl_large_image = QLabel()
        self.lbl_large_image.setFixedSize(150, 150)
        self.lbl_large_image.setScaledContents(True)
        self.lbl_large_image.setStyleSheet("background-color: #BDC3C7; border-radius: 8px;") # Placeholder
        info_layout.addWidget(self.lbl_large_image)
        
        details_text_layout = QVBoxLayout()
        self.lbl_product_name = QLabel("Selecciona un producto")
        self.lbl_product_name.setStyleSheet("font-size: 22px; font-weight: bold;")
        
        self.lbl_product_meta = QLabel("-")
        self.lbl_product_meta.setStyleSheet("color: #7F8C8D; font-size: 14px;")
        
        details_text_layout.addWidget(self.lbl_product_name)
        details_text_layout.addWidget(self.lbl_product_meta)
        details_text_layout.addStretch()
        info_layout.addLayout(details_text_layout)
        right_layout.addLayout(info_layout)

        # Tabla de tallas
        right_layout.addWidget(QLabel("<b>Variantes disponibles:</b>"))
        self.table_variants = QTableWidget()
        self.table_variants.setColumnCount(4)
        _etiqueta_v_init = get_config("etiqueta_variante") or "Talla"
        self.table_variants.setHorizontalHeaderLabels([_etiqueta_v_init, "Precio", "Stock", "Acciones"])
        self.table_variants.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_variants.setAlternatingRowColors(True)
        right_layout.addWidget(self.table_variants)
        
        right_layout.addStretch()

        # Unir paneles
        main_layout.addLayout(left_panel, 2) # Proporción 2
        main_layout.addWidget(self.details_panel, 3) # Proporción 3

    def load_products(self):
        """Carga los productos en la lista izquierda como tarjetas."""
        # Limpiar lista anterior
        for i in reversed(range(self.list_layout.count())): 
            self.list_layout.itemAt(i).widget().setParent(None)
            
        query = self.search_bar.text()
        products = get_products(query)
        
        for p in products:
            card = ProductCard(p)
            card.clicked.connect(self.show_product_details)
            self.list_layout.addWidget(card)

    def show_product_details(self, product_data):
        """Actualiza el panel derecho con el producto seleccionado."""
        self.selected_product = product_data # Guardar para referencia
        # Unpack los 12 valores de get_products()
        (id, nombre, tipo, cat1, cat2, foto_ruta, total_stock, total_variants,
         tiene_variantes, precio_base, stock_base, controla_stock) = product_data
        
        # Mantener el header de la tabla de variantes sincronizado con la etiqueta actual
        _etiqueta_v = get_config("etiqueta_variante") or "Talla"
        self.table_variants.setHorizontalHeaderLabels([_etiqueta_v, "Precio", "Stock", "Acciones"])

        # 1. Actualizar Información Principal
        self.lbl_product_name.setText(nombre)
        lbl1 = get_config('etiqueta_cat1') or 'Cat1'
        lbl2 = get_config('etiqueta_cat2') or 'Cat2'
        usa1 = get_config('usa_cat1') == '1'
        usa2 = get_config('usa_cat2') == '1'
        meta_parts = [tipo]
        if usa1 and cat1: meta_parts.append(f"{lbl1}: {cat1}")
        if usa2 and cat2: meta_parts.append(f"{lbl2}: {cat2}")
        # Indicador visual: producto sin control de stock (modo híbrido)
        from services.db_services import get_modo_stock
        if get_modo_stock() == 'hibrido' and not controla_stock:
            meta_parts.append("Sin control de stock")
        self.lbl_product_meta.setText(" | ".join(meta_parts))
        
        # Cargar imagen grande
        if foto_ruta:
            full_path = get_full_image_path(foto_ruta)
            pixmap = QPixmap(full_path)
            if not pixmap.isNull():
                self.lbl_large_image.setPixmap(pixmap)
                self.lbl_large_image.setStyleSheet("")
            else:
                self.lbl_large_image.clear()
                self.lbl_large_image.setStyleSheet("background-color: #BDC3C7; border-radius: 8px;")
        else:
            self.lbl_large_image.clear()
            self.lbl_large_image.setStyleSheet("background-color: #BDC3C7; border-radius: 8px;")

        
        #Boton de Editar Producto
        self.btn_edit_product.setEnabled(True)
        self.btn_delete_product.setEnabled(True)
        
        # 2. Cargar Tabla de Tallas
        
        variants = get_variants(id)
        self.table_variants.setRowCount(len(variants))
        for row, v in enumerate(variants):
            var_tuple = v
            variant_id = var_tuple[0]
            talla      = var_tuple[1]
            precio     = var_tuple[2]
            stock      = var_tuple[3]
            min_activo = var_tuple[4] if len(var_tuple) > 4 else 0
            min_can    = var_tuple[5] if len(var_tuple) > 5 else 0

            talla_display = "Única (sin variantes)" if talla == "U" else str(talla)
            self.table_variants.setItem(row, 0, QTableWidgetItem(talla_display))
            self.table_variants.setItem(row, 1, QTableWidgetItem(f"${precio:.2f}"))
            stock_text = str(stock)
            if min_activo and stock < min_can:
                stock_text = f"{stock}  ⚠ (mín {min_can})"
            stock_item = QTableWidgetItem(stock_text)
            if min_activo and stock < min_can:
                from PyQt5.QtGui import QColor
                stock_item.setForeground(QColor("#E74C3C"))
            self.table_variants.setItem(row, 2, stock_item)

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)

            # Botón agregar stock
            btn_add = QPushButton("＋ Stock")
            btn_add.setToolTip("Agregar unidades al stock")
            btn_add.setFixedHeight(28)
            btn_add.setStyleSheet("""
                QPushButton { background-color: #1B263B; color: white;
                    border-radius: 6px; font-size: 11px; font-weight: bold; padding: 0 8px; }
                QPushButton:hover { background-color: #415A77; }
            """)
            # Botón editar variante
            btn_edit = QPushButton("✏ Editar")
            btn_edit.setToolTip("Editar talla, precio y stock")
            btn_edit.setFixedHeight(28)
            btn_edit.setStyleSheet("""
                QPushButton { background-color: #415A77; color: white;
                    border-radius: 6px; font-size: 11px; font-weight: bold; padding: 0 8px; }
                QPushButton:hover { background-color: #1B263B; }
            """)
            # Botón eliminar variante
            btn_delete = QPushButton("🗑 Quitar")
            btn_delete.setToolTip("Eliminar esta variante")
            btn_delete.setFixedHeight(28)
            btn_delete.setStyleSheet("""
                QPushButton { background-color: #FDEDEC; color: #E74C3C;
                    border-radius: 6px; font-size: 11px; font-weight: bold; padding: 0 8px;
                    border: 1px solid #E74C3C; }
                QPushButton:hover { background-color: #E74C3C; color: white; }
            """)

            btn_add.clicked.connect(lambda _, vid=variant_id: self.add_stock_dialog(vid))
            btn_edit.clicked.connect(lambda _, vid=variant_id: self.edit_variant(vid))
            btn_delete.clicked.connect(lambda _, vid=variant_id: self.delete_variant(vid))

            action_layout.addWidget(btn_add)
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            action_layout.addStretch()

            self.table_variants.setCellWidget(row, 3, action_widget)

        self.btn_add_variant.setEnabled(True)

    def open_add_product_modal(self):
        from ui.modals.add_product_modal import AddProductModal
        modal = AddProductModal(self)
        if modal.exec_():
            self.load_products()

    def open_add_variant_modal(self):
        from ui.modals.add_variant_modal import AddVariantModal
        modal = AddVariantModal(self, self.selected_product)
        if modal.exec_():
            self.show_product_details(self.selected_product)

    def add_stock_dialog(self, variant_id):
        """Abre un diálogo para ingresar la cantidad a agregar al stock."""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QSpinBox, QHBoxLayout, QDialogButtonBox
        dlg = QDialog(self)
        dlg.setWindowTitle("Agregar Stock")
        dlg.setFixedSize(280, 150)
        dlg.setStyleSheet("QDialog { background: white; }")
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(20, 20, 20, 20)
        form = QFormLayout()
        spin = QSpinBox()
        spin.setRange(1, 9999)
        spin.setValue(1)
        spin.setStyleSheet("padding: 6px; font-size: 14px;")
        form.addRow("Unidades a agregar:", spin)
        layout.addLayout(form)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Guardar")
        btns.button(QDialogButtonBox.Cancel).setText("Cancelar")
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addWidget(btns)
        if dlg.exec_() == QDialog.Accepted:
            cantidad = spin.value()
            update_stock(variant_id, cantidad)
            app_signals.data_updated.emit()
            self.show_product_details(self.selected_product)

    def delete_variant(self, variant_id):
        confirm = QMessageBox.question(self, "Confirmar", "¿Eliminar esta talla?")
        if confirm == QMessageBox.Yes:
            delete_variant(variant_id)
            self.show_product_details(self.selected_product)
        
    def edit_variant(self, variant_id):
        from ui.modals.edit_variant_modal import EditVariantModal
        
        modal = EditVariantModal(self, variant_id)
        if modal.exec_():
            self.show_product_details(self.selected_product)

    def delete_product(self):
        if not hasattr(self, 'selected_product') or self.selected_product is None:
            QMessageBox.warning(self, "Sin selección", "Selecciona un producto para eliminar.")
            return
        confirm = QMessageBox.question(self, "Confirmar",
            f"¿Eliminar '{self.selected_product[1]}' y todas sus variantes?")
        if confirm == QMessageBox.Yes:
            delete_product(self.selected_product[0])
            self.selected_product = None
            self.btn_delete_product.setDisabled(True)
            self.btn_edit_product.setDisabled(True)
            self.btn_add_variant.setDisabled(True)
            self.load_products()

    def open_edit_product_modal(self):
        from ui.modals.edit_product_modal import EditProductModal
        
        modal = EditProductModal(self, self.selected_product)
        if modal.exec_():
            self.load_products()
            self.show_product_details(self.selected_product)

    def refresh(self):
        self.load_products()
        if hasattr(self, 'selected_product'):
            self.show_product_details(self.selected_product)