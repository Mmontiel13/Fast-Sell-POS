from PyQt5.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
import os
from services.db_services import get_full_image_path

class ProductCard(QFrame):
    def __init__(self, product_data, base_price, on_add_clicked):
        super().__init__()
        # product_data = (id, nombre, tipo, cat1, cat2, foto_ruta, total_stock, total_variants)
        self.product_data = product_data
        self.base_price = base_price
        self.on_add_clicked = on_add_clicked
        self.init_ui()

    def init_ui(self):
        self.setFixedSize(220, 320)
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 12px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)

        # Imagen
        self.lbl_image = QLabel()
        self.lbl_image.setFixedSize(190, 150)
        self.lbl_image.setAlignment(Qt.AlignCenter)
        self.lbl_image.setStyleSheet("border: none; background-color: transparent;")
        
        foto_ruta = self.product_data[5]
        full_path = get_full_image_path(foto_ruta) if foto_ruta else ""
        if full_path and os.path.exists(full_path):
            pixmap = QPixmap(full_path).scaled(190, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.lbl_image.setPixmap(pixmap)
        else:
            self.lbl_image.setText("Sin Imagen")
            self.lbl_image.setStyleSheet("background-color: #F4F7F9; color: #7F8C8D; border-radius: 8px; border: none;")

        layout.addWidget(self.lbl_image)

        # Título
        lbl_title = QLabel(self.product_data[1])
        lbl_title.setStyleSheet("font-weight: bold; font-size: 14px; border: none;")
        lbl_title.setWordWrap(True)
        layout.addWidget(lbl_title)

        # Datos (Tipo, Escuela y Rango)
        details_layout = QVBoxLayout()
        
        tipo_label = QLabel(f"<span style='color: #7F8C8D; font-size: 11px;'>Tipo: {self.product_data[2]}</span>")
        details_layout.addWidget(tipo_label)
        
        from services.db_services import get_config as _gc
        def _val_valido(v):
            return v and not str(v).startswith('— Sin')
        if _gc('usa_cat1') == '1' and _val_valido(self.product_data[3]):
            lbl1 = _gc('etiqueta_cat1') or 'Cat1'
            details_layout.addWidget(QLabel(
                f"<span style='color:#7F8C8D;font-size:11px;'>{lbl1}: {self.product_data[3]}</span>"))
        if _gc('usa_cat2') == '1' and _val_valido(self.product_data[4]):
            lbl2 = _gc('etiqueta_cat2') or 'Cat2'
            details_layout.addWidget(QLabel(
                f"<span style='color:#7F8C8D;font-size:11px;'>{lbl2}: {self.product_data[4]}</span>"))
        
        stock_label = QLabel(f"<span style='color: #7F8C8D; font-size: 11px;'>Stock: {self.product_data[6] or 0} un.</span>")
        details_layout.addWidget(stock_label)
        layout.addLayout(details_layout)

        layout.addStretch()

        # Precio y Botón Agregar
        bottom_layout = QHBoxLayout()
        lbl_price = QLabel(f"${self.base_price:.2f}")
        lbl_price.setStyleSheet("font-weight: bold; font-size: 14px; color: #2C3E50; border: none;")
        
        btn_add = QPushButton("Agregar")
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.setStyleSheet("""
            QPushButton {
                background-color: #415A77;
                color: white;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover { background-color: #1B263B; }
        """)
        btn_add.clicked.connect(lambda: self.on_add_clicked(self.product_data))
        
        bottom_layout.addWidget(lbl_price)
        bottom_layout.addStretch()
        bottom_layout.addWidget(btn_add)
        
        layout.addLayout(bottom_layout)