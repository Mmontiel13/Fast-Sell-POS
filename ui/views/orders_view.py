from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QComboBox, QPushButton, QFrame, QMessageBox, QAbstractItemView,
    QTextEdit, QHeaderView, QDialog, QFormLayout, QDialogButtonBox,
    QDoubleSpinBox, QDateEdit
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor
from services.db_services import (
    get_orders,
    update_order_status,
    get_order_details,
    get_order_payments,
    add_payment,
    cancel_order,
    get_config
)
from ui.modals.update_order_status_modal import UpdateOrderStatusModal
from ui.components.search_bar import SearchBar
from ui.components.app_table import AppTable
from ui.signals import app_signals

class OrdersView(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_order_id = None
        self.init_ui()
        self.load_orders()
        app_signals.data_updated.connect(self.refresh)

    def safe_float(self, value):
        try:
            if value is None:
                return 0.0
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    def init_ui(self):
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(30, 30, 30, 30)
        root_layout.setSpacing(20)

        left_panel = QVBoxLayout()
        header = QLabel("Seguimiento de Pedidos")
        header.setObjectName("PageTitle")
        left_panel.addWidget(header)

        filters_layout = QHBoxLayout()
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Todos", "En Fabricación", "Listo", "Entregado"])
        self.status_filter.currentTextChanged.connect(self.load_orders)

        self.search_input = SearchBar("Buscar por cliente o producto...", on_change=self.load_orders)

        filters_layout.addWidget(QLabel("Estado:"))
        filters_layout.addWidget(self.status_filter)
        filters_layout.addWidget(self.search_input)
        filters_layout.addStretch()
        left_panel.addLayout(filters_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID Pedido", "Cliente", "Producto", "Estado", "Fecha", "Total"])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setObjectName("AppTable")
        # Explicit selection palette so selected row is clearly visible
        from PyQt5.QtGui import QPalette, QColor
        pal = self.table.palette()
        pal.setColor(QPalette.Highlight,     QColor("#1B263B"))
        pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
        self.table.setPalette(pal)
        
        self.table.itemSelectionChanged.connect(self.on_order_selected)
        left_panel.addWidget(self.table)

        btn_add_payment = QPushButton("Agregar Abono")
        btn_add_payment.setObjectName("BtnPrimary")
        btn_add_payment.clicked.connect(self.add_payment)

        btn_update_status = QPushButton("Actualizar Estado")
        btn_update_status.setObjectName("BtnPrimary")
        btn_update_status.clicked.connect(self.update_status)

        btn_cancel_order = QPushButton("Cancelar Pedido")
        btn_cancel_order.setObjectName("BtnPrimary")
        btn_cancel_order.clicked.connect(self.cancel_order)

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(btn_add_payment)
        actions_layout.addWidget(btn_update_status)
        actions_layout.addWidget(btn_cancel_order)
        actions_layout.addStretch()
        left_panel.addLayout(actions_layout)

        root_layout.addLayout(left_panel, 7)

        details_panel = QFrame()
        details_panel.setObjectName("CardFrame")
        details_layout = QVBoxLayout(details_panel)
        details_layout.setContentsMargins(20, 20, 20, 20)

        details_header = QLabel("Detalle del Pedido")
        details_header.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 15px;")
        details_layout.addWidget(details_header)

        self.lbl_client = QLabel("Cliente: -")
        self.lbl_status = QLabel("Estado: -")
        self.lbl_date = QLabel("Fecha: -")
        self.lbl_total = QLabel("Total: -")
        self.lbl_payments = QLabel("Adelantos: -")
        self.lbl_pending = QLabel("Saldo pendiente: -")

        for widget in [self.lbl_client, self.lbl_status, self.lbl_date]:
            widget.setStyleSheet("font-size: 14px; margin-bottom: 8px;")
            details_layout.addWidget(widget)
        
        # Highlight total
        self.lbl_total.setStyleSheet("font-size: 18px; font-weight: bold; color: #1B263B; margin-bottom: 12px; padding: 10px; background-color: #F5F7FA; border-radius: 6px;")
        details_layout.addWidget(self.lbl_total)
        
        # Highlight status and balance
        self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 8px;")
        
        for widget in [self.lbl_payments, self.lbl_pending]:
            widget.setStyleSheet("font-size: 14px; margin-bottom: 8px;")
            details_layout.addWidget(widget)

        details_layout.addWidget(QLabel("Productos asociados:"))
        self.detail_table = QTableWidget()
        self.detail_table.setColumnCount(4)
        _etiqueta_v = get_config("etiqueta_variante") or "Talla"
        self.detail_table.setHorizontalHeaderLabels(["Producto", _etiqueta_v, "Cantidad", "Precio unitario"])
        self.detail_table.setAlternatingRowColors(True)
        self.detail_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.detail_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.detail_table.setObjectName("AppTable")
        
        details_layout.addWidget(self.detail_table)

        details_layout.addWidget(QLabel("Abonos registrados:"))
        self.payments_table = QTableWidget()
        self.payments_table.setColumnCount(3)
        self.payments_table.setHorizontalHeaderLabels(["Fecha", "Monto", "ID Abono"])
        self.payments_table.setAlternatingRowColors(True)
        self.payments_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.payments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.payments_table.setObjectName("AppTable")
        
        details_layout.addWidget(self.payments_table)

        root_layout.addWidget(details_panel, 5)

    def refresh(self):
        _etiqueta_v = get_config("etiqueta_variante") or "Talla"
        self.detail_table.setHorizontalHeaderLabels(
            ["Producto", _etiqueta_v, "Cantidad", "Precio unitario"])
        self.load_orders()
        if self.selected_order_id:
            self.show_order_details(self.selected_order_id)

    def load_orders(self):
        status_filter = self.status_filter.currentText()
        search = self.search_input.text().strip()
        orders = get_orders(search, status_filter)

        self.table.setRowCount(len(orders))
        for row, order in enumerate(orders):
            order_id = order[0]
            total = self.safe_float(order[5])
            status = order[3]
            
            # Get payment info to check if unpaid
            payments_data = get_order_payments(order_id)
            paid = self.safe_float(payments_data['total_abonos'])
            balance = max(total - paid, 0.0)
            is_unpaid = balance > 0.0
            
            for col, value in enumerate(order):
                if col == 3:  # Status column
                    status_item = QTableWidgetItem(f"{status} ⚠️" if is_unpaid else status)
                    if is_unpaid:
                        status_item.setBackground(QColor("#FFF3CD"))
                    self.table.setItem(row, col, status_item)
                elif col == 5:  # Total column
                    total_item = QTableWidgetItem(f"${total:.2f}")
                    if is_unpaid:
                        total_item.setText(f"${total:.2f} | Adeuda: ${balance:.2f}")
                        total_item.setBackground(QColor("#FFF3CD"))
                    self.table.setItem(row, col, total_item)
                else:
                    self.table.setItem(row, col, QTableWidgetItem(str(value)))

        if self.table.rowCount() > 0:
            self.table.selectRow(0)
            self.on_order_selected()

    def on_order_selected(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            return

        order_id = int(self.table.item(selected_row, 0).text())
        self.selected_order_id = order_id
        self.show_order_details(order_id)

    def show_order_details(self, order_id):
        details = get_order_details(order_id)
        payments = get_order_payments(order_id)

        if details:
            self.lbl_client.setText(f"Cliente: {details[0]['cliente']}")
            paid = self.safe_float(payments['total_abonos'])
            pending = max(self.safe_float(details[0]['total_venta']) - paid, 0.0)
            
            # Style status based on payment status
            is_unpaid = pending > 0.0
            status_text = details[0]['estado']
            if is_unpaid:
                status_text += " ⚠️"
                self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 8px; color: #d9534f;")
            else:
                self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 8px; color: #5cb85c;")
            
            self.lbl_status.setText(f"Estado: {status_text}")
            self.lbl_date.setText(f"Fecha: {details[0]['fecha']}")
            self.lbl_total.setText(f"Total: ${details[0]['total_venta']:.2f}")
            self.lbl_payments.setText(f"Adelantos: ${paid:.2f}")
            self.lbl_pending.setText(f"Saldo pendiente: ${pending:.2f}")
        else:
            self.lbl_client.setText("Cliente: -")
            self.lbl_status.setText("Estado: -")
            self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 8px;")
            self.lbl_date.setText("Fecha: -")
            self.lbl_total.setText("Total: -")
            self.lbl_payments.setText("Adelantos: -")
            self.lbl_pending.setText("Saldo pendiente: -")

        self.detail_table.setRowCount(len(details))
        for row, item in enumerate(details):
            self.detail_table.setItem(row, 0, QTableWidgetItem(item['producto']))
            self.detail_table.setItem(row, 1, QTableWidgetItem(item['talla']))
            self.detail_table.setItem(row, 2, QTableWidgetItem(str(item['cantidad'])))
            self.detail_table.setItem(row, 3, QTableWidgetItem(f"${item['precio_unitario']:.2f}"))

        payments_list = payments['payments']
        self.payments_table.setRowCount(len(payments_list))
        for row, payment in enumerate(payments_list):
            amount = self.safe_float(payment[1])
            self.payments_table.setItem(row, 0, QTableWidgetItem(str(payment[2])))
            self.payments_table.setItem(row, 1, QTableWidgetItem(f"${amount:.2f}"))
            self.payments_table.setItem(row, 2, QTableWidgetItem(str(payment[0])))

    def add_payment(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seleccionar Pedido", "Selecciona un pedido para agregar abono.")
            return

        order_id = int(self.table.item(selected_row, 0).text())
        # Bloquear abonos a pedidos ya pagados o cancelados
        estado_raw = self.table.item(selected_row, 3).text()
        estado = estado_raw.replace("⚠️", "").strip()
        if estado in ("Pagado", "Cancelado"):
            QMessageBox.information(self, "No permitido",
                f"Este pedido ya está en estado '{estado}'.\nSolo puedes actualizar su estado.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Agregar Abono")

        layout = QVBoxLayout(dialog)
        form = QFormLayout()

        amount_spin = QDoubleSpinBox()
        amount_spin.setRange(0, 1000000)
        amount_spin.setPrefix("$")

        date_edit = QDateEdit()
        date_edit.setDate(QDate.currentDate())

        form.addRow("Monto:", amount_spin)
        form.addRow("Fecha:", date_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec_():
            amount = amount_spin.value()
            date = date_edit.date().toString("yyyy-MM-dd")
            add_payment(order_id, amount, date)
            app_signals.data_updated.emit()

    def update_status(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seleccionar Pedido", "Selecciona un pedido para actualizar su estado.")
            return

        order_id = int(self.table.item(selected_row, 0).text())
        current_status = self.table.item(selected_row, 3).text()

        modal = UpdateOrderStatusModal(self, current_status)
        if modal.exec_():
            new_status = modal.selected_status()
            update_order_status(order_id, new_status)
            # Descontar stock cuando el pedido pasa a Listo o Entregado
            # (solo para productos que controlan stock, según el modo configurado)
            if new_status in ("Listo", "Entregado") and current_status not in ("Listo", "Entregado"):
                from services.db_services import get_connection, producto_usa_stock
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "SELECT dv.id_variante, dv.cantidad, COALESCE(pb.controla_stock, 1) "
                    "FROM Detalle_Venta dv "
                    "LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante "
                    "LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base "
                    "WHERE dv.id_venta=?",
                    (order_id,))
                items = cur.fetchall()
                conn.close()
                from services.db_services import update_stock
                for var_id, qty, controla_stock_producto in items:
                    if var_id and producto_usa_stock(controla_stock_producto):
                        update_stock(var_id, -qty)
            app_signals.data_updated.emit()

    def cancel_order(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seleccionar Pedido", "Selecciona un pedido para cancelar.")
            return

        order_id = int(self.table.item(selected_row, 0).text())
        confirm = QMessageBox.question(self, "Cancelar Pedido", "¿Deseas cancelar este pedido?")
        if confirm == QMessageBox.Yes:
            cancel_order(order_id)
            app_signals.data_updated.emit()
