from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QScrollArea,
    QPushButton, QLabel, QLineEdit, QComboBox, QFrame, QRadioButton, QMessageBox, QDialog
)
from PyQt5.QtCore import Qt
from ui.components.product_card import ProductCard
from ui.components.cart_item import CartItemWidget
from ui.components.search_bar import SearchBar
from ui.modals.variant_selector import VariantSelectorDialog
from ui.modals.add_client_modal import AddClientModal
from ui.modals.calculadora_cobro_modal import CalculadoraCobro
from ui.modals.anticipo_pedido_modal import AnticipoPedido
from services.db_services import (
    get_products, get_variants, get_clients, create_sale, add_sale_detail,
    update_stock, add_payment, get_config, producto_usa_stock
)
from ui.signals import app_signals


class VentasScreen(QWidget):
    SIN_STOCK_LIMIT = 999999  # límite "infinito" para negocios sin control de stock

    def __init__(self):
        super().__init__()
        self.carrito = []
        self.total = 0.0
        self._bloqueado = False
        self.init_ui()
        self.cargar_productos()
        self.load_clients()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        left_panel = QVBoxLayout()
        filters_layout = QHBoxLayout()
        self.combo_tipo = QComboBox()
        tipos = get_config('tipos_productos') or ''
        tipos_list = ["Todos los Tipos"] + ([t.strip() for t in tipos.split(',') if t.strip()] or ["General"])
        self.combo_tipo.addItems(tipos_list)
        self.combo_tipo.currentTextChanged.connect(self.renderizar_grid_productos)

        self.search_input = SearchBar("Buscar producto...")
        self.search_input.textChanged.connect(self.renderizar_grid_productos)
        filters_layout.addWidget(self.combo_tipo)
        filters_layout.addWidget(self.search_input)
        left_panel.addLayout(filters_layout)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background-color: transparent;")
        self.container = QWidget()
        self.grid = QGridLayout(self.container)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.grid.setSpacing(12)
        self.grid.setContentsMargins(8, 8, 8, 8)
        self.scroll.setWidget(self.container)
        left_panel.addWidget(self.scroll)
        main_layout.addLayout(left_panel, 6)

        # Carrito
        right_panel = QFrame()
        right_panel.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-radius: 16px; }")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # ── Header del panel de venta ──────────────────────────
        top_header = QFrame()
        top_header.setStyleSheet(
            "QFrame { background:#1B263B; border-radius:16px 16px 0 0; }")
        th_layout = QVBoxLayout(top_header)
        th_layout.setContentsMargins(20, 16, 20, 14)
        th_layout.setSpacing(8)

        lbl_title_cart = QLabel("Realizar Venta")
        lbl_title_cart.setStyleSheet(
            "font-size:18px; font-weight:bold; color:white; border:none;")
        th_layout.addWidget(lbl_title_cart)

        options_layout = QHBoxLayout()
        self.rb_rapida = QRadioButton("Venta Rápida")
        self.rb_pedido = QRadioButton("Apartado / Pedido")
        self.rb_rapida.setChecked(True)
        self.rb_rapida.toggled.connect(self.on_sale_type_changed)
        for rb in (self.rb_rapida, self.rb_pedido):
            rb.setStyleSheet(
                "QRadioButton { color:#94A3B8; font-size:12px; border:none; }"
                "QRadioButton::indicator { width:14px; height:14px; }"
                "QRadioButton:checked { color:white; font-weight:bold; }"
            )
        lbl_tipo = QLabel("Tipo:")
        lbl_tipo.setStyleSheet("color:#94A3B8; font-size:12px; border:none;")
        options_layout.addWidget(lbl_tipo)
        options_layout.addStretch()
        options_layout.addWidget(self.rb_rapida)
        options_layout.addWidget(self.rb_pedido)
        th_layout.addLayout(options_layout)
        right_layout.addWidget(top_header)

        self.client_widget = QWidget()
        client_layout = QVBoxLayout(self.client_widget)
        client_layout.setContentsMargins(16, 10, 16, 6)
        client_layout.setSpacing(6)
        self._lbl_cliente_hint = QLabel("Cliente (opcional — para fidelización)")
        self._lbl_cliente_hint.setStyleSheet("color:#7F8C8D; font-size:11px;")
        self._lbl_cliente_hint.setVisible(False)
        client_layout.addWidget(self._lbl_cliente_hint)
        search_client_layout = QHBoxLayout()
        self.client_search = SearchBar("Buscar cliente...")
        self.client_search.textChanged.connect(self.load_clients)
        search_client_layout.addWidget(QLabel("Cliente"))
        search_client_layout.addWidget(self.client_search)
        self.client_combo = QComboBox()
        self.client_combo.addItem("Selecciona un cliente", -1)
        btn_add_cliente = QPushButton("+ Agregar Cliente")
        btn_add_cliente.setStyleSheet(
            "QPushButton{background:#F1F5F9;color:#1B263B;border-radius:8px;"
            " padding:6px 14px;border:1px solid #CBD5E1;font-size:12px;font-weight:600;}"
            "QPushButton:hover{background:#E2E8F0;}")
        btn_add_cliente.setCursor(Qt.PointingHandCursor)
        btn_add_cliente.clicked.connect(self.open_add_client_modal)
        client_layout.addLayout(search_client_layout)
        client_layout.addWidget(self.client_combo)
        client_layout.addWidget(btn_add_cliente)
        from services.db_services import get_config as _gcfid
        self.client_widget.setVisible(_gcfid('usa_fidelizacion') == '1')
        right_layout.addWidget(self.client_widget)

        header_cart = QFrame()
        header_cart.setFixedHeight(32)
        header_cart.setStyleSheet(
            "QFrame { background:#F8FAFC; border-top:1px solid #E8ECF0;"            " border-bottom:1px solid #E8ECF0; }")
        hc_layout = QHBoxLayout(header_cart)
        hc_layout.setContentsMargins(14, 0, 14, 0)
        hc_layout.setSpacing(0)
        for txt, stretch, align in [
            ("Producto", 3, Qt.AlignLeft),
            ("Cantidad", 2, Qt.AlignCenter),
            ("Subtotal", 1, Qt.AlignRight)
        ]:
            lbl = QLabel(txt)
            lbl.setAlignment(align | Qt.AlignVCenter)
            lbl.setStyleSheet(
                "color:#94A3B8; font-weight:600; font-size:11px;"
                " letter-spacing:0.5px; border:none;")
            hc_layout.addWidget(lbl, stretch)
        right_layout.addWidget(header_cart)

        self.cart_scroll = QScrollArea()
        self.cart_scroll.setWidgetResizable(True)
        self.cart_scroll.setStyleSheet("QScrollArea { border:none; background:transparent; }")
        self.cart_container = QWidget()
        self.cart_container.setStyleSheet("background:white;")
        self.cart_layout = QVBoxLayout(self.cart_container)
        self.cart_layout.setAlignment(Qt.AlignTop)
        self.cart_layout.setContentsMargins(0, 0, 0, 0)
        self.cart_layout.setSpacing(0)
        self.cart_scroll.setWidget(self.cart_container)
        right_layout.addWidget(self.cart_scroll, 1)

        # ── Footer: total + botón ────────────────────────────────
        footer = QFrame()
        footer.setStyleSheet(
            "QFrame { background:#FAFBFC; border-top:1px solid #E8ECF0;"
            " border-radius: 0 0 16px 16px; }")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(20, 14, 20, 16)
        footer_layout.setSpacing(10)

        total_row = QHBoxLayout()
        lbl_total_txt = QLabel("Total")
        lbl_total_txt.setStyleSheet("font-size:13px; color:#64748B; border:none;")
        self.label_total = QLabel("$0.00")
        self.label_total.setStyleSheet(
            "font-size:22px; font-weight:800; color:#1B263B; border:none;")
        total_row.addWidget(lbl_total_txt, alignment=Qt.AlignBottom)
        total_row.addStretch()
        total_row.addWidget(self.label_total)
        footer_layout.addLayout(total_row)

        self.btn_vender = QPushButton("Confirmar Orden")
        self.btn_vender.setFixedHeight(48)
        self.btn_vender.setCursor(Qt.PointingHandCursor)
        self.btn_vender.setStyleSheet(
            "QPushButton{background:#1B263B;color:white;border-radius:12px;"
            " font-size:15px;font-weight:bold;border:none;}"
            "QPushButton:hover{background:#415A77;}"
            "QPushButton:pressed{background:#0D1B2A;}")
        self.btn_vender.clicked.connect(self.confirm_order)
        footer_layout.addWidget(self.btn_vender)
        right_layout.addWidget(footer)

        main_layout.addWidget(right_panel, 4)
        # NOTA: data_updated lo conecta main_layout externamente.
        # NO conectar aquí para evitar doble disparo y loop de renderizado.

    def refresh(self):
        self._bloqueado = True
        self.cargar_productos()
        self.load_clients()
        self.renderizar_carrito()
        self._bloqueado = False

    def on_sale_type_changed(self):
        from services.db_services import get_config as _gc
        # Mostrar cliente si es pedido O si fidelización está activa (para registrar visitas)
        mostrar = self.rb_pedido.isChecked() or _gc('usa_fidelizacion') == '1'
        self.client_widget.setVisible(mostrar)
        # En venta rápida el cliente es opcional — cambiar label
        if hasattr(self, '_lbl_cliente_hint'):
            self._lbl_cliente_hint.setVisible(not self.rb_pedido.isChecked() and mostrar)

    def cargar_productos(self):
        self.todos_los_productos = get_products("")
        self.renderizar_grid_productos()

    def load_clients(self):
        query = self.client_search.text().strip() if hasattr(self, 'client_search') else ""
        clients = get_clients(query)
        current_id = self.client_combo.currentData() if hasattr(self, 'client_combo') else -1
        self.client_combo.clear()
        self.client_combo.addItem("Selecciona un cliente", -1)
        for client in clients:
            self.client_combo.addItem(f"{client[1]} ({client[2] or 'sin tel.'})", client[0])
        if current_id is not None:
            idx = self.client_combo.findData(current_id)
            if idx >= 0:
                self.client_combo.setCurrentIndex(idx)

    def open_add_client_modal(self):
        modal = AddClientModal(self)
        if modal.exec_():
            # Refrescar SOLO el combo de clientes.
            # No emitir data_updated para evitar el loop:
            # data_updated → refresh() → cargar_productos() → renderizar_grid_productos()
            # → destruir/recrear widgets → resizeEvent → renderizar_grid_productos() de nuevo.
            self.load_clients()
            # Auto-seleccionar el cliente recién agregado (siempre es el último en la lista)
            if self.client_combo.count() > 1:
                self.client_combo.setCurrentIndex(self.client_combo.count() - 1)
            QMessageBox.information(self, "Cliente agregado",
                                    "El cliente fue registrado correctamente.")

    def renderizar_grid_productos(self):
        for i in reversed(range(self.grid.count())):
            w = self.grid.itemAt(i).widget()
            if w:
                w.setParent(None)

        ancho = self.scroll.viewport().width() if self.scroll.viewport() else self.scroll.width()
        CARD_W = 224   # ancho fijo de cada card + margen
        SPACING = 12
        columnas = max(4, min(2, (ancho - SPACING) // (CARD_W + SPACING)))
        tipo = self.combo_tipo.currentText()
        query = self.search_input.text().lower()

        fila, columna = 0, 0
        for p in self.todos_los_productos:
            if tipo != "Todos los Tipos" and p[2] != tipo:
                continue
            if query and query not in str(p[1]).lower():
                continue
            variants = get_variants(p[0])
            precio_base = variants[0][2] if variants else 0.0
            card = ProductCard(p, precio_base, self.abrir_selector)
            self.grid.addWidget(card, fila, columna)
            columna += 1
            if columna >= columnas:
                columna = 0
                fila += 1

    def abrir_selector(self, product_data):
        variants = get_variants(product_data[0])
        if variants:
            dialog = VariantSelectorDialog(product_data, variants, self)
            if dialog.exec_():
                self.agregar_al_carrito(product_data, dialog.selected_variant)

    def agregar_al_carrito(self, product_data, variant_data):
        # product_data[11] = controla_stock del producto (puede no existir en tuplas antiguas)
        controla_stock_producto = product_data[11] if len(product_data) > 11 else 1
        usa_stock = producto_usa_stock(controla_stock_producto)
        limite = variant_data[3] if usa_stock else self.SIN_STOCK_LIMIT

        for item in self.carrito:
            if item["id_variante"] == variant_data[0]:
                if item["cantidad"] < limite:
                    item["cantidad"] += 1
                    self.renderizar_carrito()
                return
        self.carrito.append({
            "id_variante": variant_data[0],
            "nombre": product_data[1],
            "talla": variant_data[1],
            "precio": variant_data[2],
            "cantidad": 1,
            "foto": product_data[5],
            "stock_max": limite,
            "usa_stock": usa_stock,   # determina si esta línea descuenta inventario al vender
        })
        self.renderizar_carrito()

    def renderizar_carrito(self):
        for i in reversed(range(self.cart_layout.count())):
            w = self.cart_layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        self.total = 0.0
        for item in self.carrito[:]:
            if item["cantidad"] <= 0:
                self.carrito.remove(item)
                continue
            item_widget = CartItemWidget(item)
            item_widget.quantity_changed.connect(self.actualizar_cantidad)
            self.cart_layout.addWidget(item_widget)
            self.total += item["precio"] * item["cantidad"]
        self.label_total.setText(f"${self.total:.2f}")

    def actualizar_cantidad(self, id_variante, nueva_cantidad):
        for item in self.carrito:
            if item["id_variante"] == id_variante:
                item["cantidad"] = nueva_cantidad
                break
        self.renderizar_carrito()

    def confirm_order(self):
        if not self.carrito:
            QMessageBox.warning(self, "Carrito vacío", "Agrega al menos un producto.")
            return

        es_pedido = self.rb_pedido.isChecked()
        selected_client = self.client_combo.currentData() if hasattr(self, "client_combo") else -1
        anticipo = 0

        if es_pedido:
            selected_client = self.client_combo.currentData()
            if selected_client is None or selected_client == -1:
                QMessageBox.warning(self, "Cliente requerido", "Selecciona un cliente para el apartado.")
                return

        # Para venta rápida: calculadora de cambio
        if not es_pedido:
            calc = CalculadoraCobro(self.total, self)
            if calc.exec_() != QDialog.Accepted:
                return
        else:
            # Para pedido: anticipo opcional
            anticipo_dlg = AnticipoPedido(self.total, self)
            if anticipo_dlg.exec_() != QDialog.Accepted:
                return
            anticipo = anticipo_dlg.get_anticipo()
            selected_client = self.client_combo.currentData()

        try:
            sale_type = "Pedido" if es_pedido else "Venta"
            status = "En Fabricación" if es_pedido else "Pagado"
            # Capturar total ANTES de limpiar el carrito
            total_venta = self.total

            # Pasar el cliente seleccionado también en ventas rápidas,
            # para que quede registrado en el historial del cliente y
            # funcione la fidelización correctamente.
            _id_cliente_venta = selected_client if (selected_client and selected_client != -1) else None
            sale_id = create_sale(
                fecha=None, tipo_venta=sale_type,
                id_cliente=_id_cliente_venta,
                estado_pedido=status, total_venta=total_venta
            )

            for item in list(self.carrito):
                if item.get("cantidad", 0) <= 0:
                    continue
                add_sale_detail(sale_id, item["id_variante"], item["cantidad"], item["precio"])
                # Stock: solo descontar en ventas rápidas, y solo si el producto controla stock.
                # En pedidos se descuenta al cambiar estado a Listo/Entregado.
                if not es_pedido and item.get("usa_stock", True):
                    update_stock(item["id_variante"], -item["cantidad"])

            # Abono automático
            if not es_pedido:
                add_payment(sale_id, total_venta, None)
            elif anticipo > 0:
                add_payment(sale_id, anticipo, None)

            # Fidelización: registrar visita si el cliente está identificado
            from services.db_services import registrar_visita_fidelizacion, get_config as _gc
            if _gc('usa_fidelizacion') == '1' and not es_pedido:
                _cliente_id = self.client_combo.currentData() if hasattr(self, 'client_combo') else None
                if _cliente_id and _cliente_id != -1:
                    completadas = registrar_visita_fidelizacion(_cliente_id, self.total)
                    for promo in completadas:
                        QMessageBox.information(
                            self, "Premio alcanzado",
                            f"El cliente completó la promoción:\n"
                            f"<b>{promo['nombre']}</b>\n\nPremio: {promo['premio']}")

            self.carrito.clear()
            self.renderizar_carrito()
            app_signals.data_updated.emit()

            if es_pedido:
                if anticipo > 0:
                    anticipo_txt = (f"Anticipo: ${anticipo:.2f}\n"
                                    f"Saldo pendiente: ${total_venta - anticipo:.2f}")
                else:
                    anticipo_txt = "Sin anticipo registrado."
                QMessageBox.information(self, "Pedido registrado",
                    f"Pedido registrado correctamente.\n"
                    f"Total: ${total_venta:.2f}\n{anticipo_txt}\n\n"
                    f"El stock se descontará al marcar el pedido como Listo.")
            else:
                QMessageBox.information(self, "¡Venta registrada!", "Transacción registrada correctamente.")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"No se pudo registrar: {exc}")

    def resizeEvent(self, event):
        if not getattr(self, '_bloqueado', False):
            self.renderizar_grid_productos()
        super().resizeEvent(event)