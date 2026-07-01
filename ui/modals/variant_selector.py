from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QGridLayout, QWidget)
from PyQt5.QtCore import Qt
from services.db_services import get_config, producto_usa_stock


class VariantSelectorDialog(QDialog):
    def __init__(self, product_data, variants, parent=None):
        super().__init__(parent)
        self.product_data = product_data
        self.variants = variants          # (id, talla, precio, stock, min_activo, min_can)
        self.selected_variant = None
        self.variant_buttons = []
        self.btn_add = None
        self._auto_select = False
        self.etiqueta = get_config('etiqueta_variante') or 'Talla'
        # product_data[11] = controla_stock del producto (puede no existir en tuplas antiguas)
        _controla_stock_producto = product_data[11] if len(product_data) > 11 else 1
        self.sin_stock = not producto_usa_stock(_controla_stock_producto)
        self.setWindowTitle(f"Selección de {self.etiqueta}")
        self.setFixedSize(420, 300)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(f"Selección de {self.etiqueta}")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        main_h = QHBoxLayout()

        # Grid de opciones
        left = QVBoxLayout()
        left.addWidget(QLabel(f"<b>{self.etiqueta}</b>"), alignment=Qt.AlignCenter)
        grid = QGridLayout()
        grid.setSpacing(12)
        row, col = 0, 0

        for variant in self.variants:
            # Soporte para tuplas de 4 o 6 elementos
            var_id  = variant[0]
            talla   = variant[1]
            precio  = variant[2]
            stock   = variant[3]

            inner = QVBoxLayout()
            inner.setSpacing(2)

            # Productos sin variantes tienen talla "U" — mostrar precio directamente
            btn_label = f"${precio:.0f}" if talla == "U" else str(talla)
            btn = QPushButton(btn_label)
            btn.setFixedSize(72, 50)
            btn.setCursor(Qt.PointingHandCursor)

            lbl_stock = QLabel()
            lbl_stock.setAlignment(Qt.AlignCenter)

            # En modo sin stock, todos los botones están disponibles
            disponible = self.sin_stock or stock > 0

            if disponible:
                btn.setStyleSheet(self._btn_style())
                if self.sin_stock:
                    lbl_stock.setText("Disponible")
                    lbl_stock.setStyleSheet("font-size:10px; color:#27AE60;")
                else:
                    lbl_stock.setText(f"Stock {stock}")
                    lbl_stock.setStyleSheet("font-size:10px; color:#27AE60;")
                btn.clicked.connect(lambda _, v=variant, b=btn: self.select_variant(v, b))
            else:
                btn.setStyleSheet(self._btn_style(disabled=True))
                btn.setEnabled(False)
                lbl_stock.setText("Agotado")
                lbl_stock.setStyleSheet("font-size:10px; color:#E74C3C;")

            inner.addWidget(btn)
            inner.addWidget(lbl_stock)
            gw = QWidget()
            gw.setLayout(inner)
            grid.addWidget(gw, row, col)
            self.variant_buttons.append((btn, variant))

            col += 1
            if col > 2:
                col = 0
                row += 1

        left.addLayout(grid)
        left.addStretch()
        # (Auto-select is handled after the price panel so labels exist)

        # Panel precio
        right = QVBoxLayout()
        right.addWidget(QLabel("<b>Precio</b>"), alignment=Qt.AlignCenter)
        self.lbl_precio = QLabel("$0.00")
        self.lbl_precio.setStyleSheet(
            "font-size:22px; font-weight:bold; color:#1B263B;")
        self.lbl_precio.setAlignment(Qt.AlignCenter)
        right.addWidget(self.lbl_precio)
        right.addStretch()

        # Auto-seleccionar si solo hay una variante "U" (producto sin variantes)
        if len(self.variants) == 1 and self.variants[0][1] == "U":
            self._auto_select = True
            v = self.variants[0]
            if self.variant_buttons:
                self.select_variant(v, self.variant_buttons[0][0])

        main_h.addLayout(left)
        main_h.addLayout(right)
        layout.addLayout(main_h)

        # Botones
        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("Agregar al carrito")
        self.btn_add.setObjectName("ModalBtnPrimary")
        self.btn_add.setEnabled(False)
        self.btn_add.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("ModalBtnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    def select_variant(self, variant, selected_btn):
        self.selected_variant = variant
        self.lbl_precio.setText(f"${variant[2]:.2f}")
        if getattr(self, 'btn_add', None):
            self.btn_add.setEnabled(True)
        for btn, var in self.variant_buttons:
            disponible = self.sin_stock or var[3] > 0
            if disponible:
                btn.setStyleSheet(self._btn_style(selected=(btn == selected_btn)))

    def _btn_style(self, selected=False, disabled=False):
        if disabled:
            return ("background:#BDC3C7; color:#666; border-radius:8px;"
                    " border:none; font-size:13px; font-weight:bold;")
        if selected:
            return ("background:#1B263B; color:white; border-radius:8px;"
                    " border:2px solid #34495E; font-size:13px; font-weight:bold;")
        return ("background:white; color:black; border-radius:8px;"
                " border:1px solid #DCDFE6; font-size:13px; font-weight:bold;")
