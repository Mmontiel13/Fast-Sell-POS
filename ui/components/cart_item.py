from PyQt5.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QPixmap
import os
from services.db_services import get_full_image_path


class CartItemWidget(QFrame):
    quantity_changed = pyqtSignal(int, int)  # id_variante, nueva_cantidad

    def __init__(self, item_data):
        super().__init__()
        self.item_data = item_data
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet(
            "QFrame {"
            "  background-color: #FFFFFF;"
            "  border-bottom: 1px solid #F0F2F5;"
            "  border-radius: 0px;"
            "}"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        # ── Imagen ────────────────────────────────────────────
        lbl_img = QLabel()
        lbl_img.setFixedSize(46, 46)
        lbl_img.setScaledContents(True)
        lbl_img.setAlignment(Qt.AlignCenter)

        foto = self.item_data.get("foto", "")
        full_path = get_full_image_path(foto) if foto else ""
        if full_path and os.path.exists(full_path):
            pix = QPixmap(full_path).scaled(
                46, 46, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            lbl_img.setPixmap(pix)
            lbl_img.setStyleSheet(
                "border-radius: 8px; border: 1px solid #E8ECF0;"
            )
        else:
            lbl_img.setText("📦")
            lbl_img.setStyleSheet(
                "background:#F4F7F9; border-radius:8px;"
                " border:1px solid #E8ECF0; font-size:18px;"
            )
        layout.addWidget(lbl_img)

        # ── Nombre + variante ─────────────────────────────────
        info = QVBoxLayout()
        info.setSpacing(2)

        lbl_name = QLabel(self.item_data["nombre"])
        lbl_name.setStyleSheet(
            "font-weight:600; font-size:13px; color:#1B263B; border:none;"
        )
        lbl_name.setWordWrap(False)
        info.addWidget(lbl_name)

        talla_val = self.item_data.get("talla", "")
        if talla_val and talla_val not in ("—", "U"):
            from services.db_services import get_config as _gc
            etiqueta = _gc("etiqueta_variante") or "Talla"
            lbl_var = QLabel(f"{etiqueta}: {talla_val}")
            lbl_var.setStyleSheet(
                "font-size:11px; color:#7F8C8D; border:none;"
            )
            info.addWidget(lbl_var)

        layout.addLayout(info, 1)

        # ── Controles +/- ─────────────────────────────────────
        qty_row = QHBoxLayout()
        qty_row.setSpacing(4)

        btn_minus = QPushButton("−")
        btn_minus.setFixedSize(60, 60)
        btn_minus.setCursor(Qt.PointingHandCursor)
        btn_minus.setStyleSheet(
            "QPushButton{background:#EEF1F4;color:#1B263B;border-radius:8px;"
            " font-weight:bold;font-size:15px;border:none;}"
            "QPushButton:hover{background:#D8DFE8;}"
        )
        btn_minus.clicked.connect(self.decrease_qty)

        self.lbl_qty = QLabel(str(self.item_data["cantidad"]))
        self.lbl_qty.setFixedWidth(26)
        self.lbl_qty.setAlignment(Qt.AlignCenter)
        self.lbl_qty.setStyleSheet(
            "font-weight:bold;font-size:13px;color:#1B263B;border:none;"
        )

        btn_plus = QPushButton("+")
        btn_plus.setFixedSize(60, 60)
        btn_plus.setCursor(Qt.PointingHandCursor)
        btn_plus.setStyleSheet(
            "QPushButton{background:#1B263B;color:white;border-radius:8px;"
            " font-weight:bold;font-size:15px;border:none;}"
            "QPushButton:hover{background:#415A77;}"
        )
        btn_plus.clicked.connect(self.increase_qty)

        qty_row.addWidget(btn_minus)
        qty_row.addWidget(self.lbl_qty)
        qty_row.addWidget(btn_plus)
        layout.addLayout(qty_row)

        # ── Precio subtotal ───────────────────────────────────
        subtotal = self.item_data["precio"] * self.item_data["cantidad"]
        self.lbl_price = QLabel(f"${subtotal:.2f}")
        self.lbl_price.setFixedWidth(68)
        self.lbl_price.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.lbl_price.setStyleSheet(
            "font-weight:700;font-size:13px;color:#1B263B;border:none;"
        )
        layout.addWidget(self.lbl_price)

        # ── Eliminar ──────────────────────────────────────────
        btn_del = QPushButton("✕")
        btn_del.setFixedSize(50, 50)
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.setStyleSheet(
            "QPushButton{background:transparent;color:#CBD5E1;"
            " border-radius:6px;font-size:11px;border:none;}"
            "QPushButton:hover{background:#FEE2E2;color:#E74C3C;}"
        )
        btn_del.clicked.connect(self.remove_item)
        layout.addWidget(btn_del)

    # ── Lógica ────────────────────────────────────────────────
    def _update_price_label(self):
        subtotal = self.item_data["precio"] * self.item_data["cantidad"]
        self.lbl_price.setText(f"${subtotal:.2f}")

    def increase_qty(self):
        if self.item_data["cantidad"] < self.item_data["stock_max"]:
            self.item_data["cantidad"] += 1
            self.lbl_qty.setText(str(self.item_data["cantidad"]))
            self._update_price_label()
            self.quantity_changed.emit(
                self.item_data["id_variante"], self.item_data["cantidad"]
            )

    def decrease_qty(self):
        self.item_data["cantidad"] -= 1
        self.lbl_qty.setText(str(self.item_data["cantidad"]))
        self._update_price_label()
        self.quantity_changed.emit(
            self.item_data["id_variante"], self.item_data["cantidad"]
        )

    def remove_item(self):
        self.quantity_changed.emit(self.item_data["id_variante"], 0)
