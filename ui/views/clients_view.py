from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QPushButton, QFrame, QMessageBox,
    QAbstractItemView, QComboBox,
    QDoubleSpinBox, QDateEdit, QHeaderView
)

from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor

from services.db_services import (
    get_clients,
    delete_client,
    get_orders_by_client,
    get_order_details,
    get_order_payments,
    add_payment,
    cancel_order,
    update_order_status,
    get_config
)

from ui.modals.add_client_modal import AddClientModal
from ui.modals.edit_client_modal import EditClientModal
from ui.components.search_bar import SearchBar
from ui.components.app_table import AppTable
from ui.signals import app_signals


class ClientsView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_clients()

    # =========================================================
    # UTILIDADES
    # =========================================================

    def safe_float(self, value):
        """
        Convierte cualquier valor a float de forma segura.
        Evita crashes si SQLite devuelve strings o valores nulos.
        """
        try:
            if value is None:
                return 0.0

            # Quitar símbolos raros si vienen desde DB
            if isinstance(value, str):
                value = value.replace("$", "").replace(",", "").strip()

            return float(value)

        except (ValueError, TypeError):
            return 0.0

    # =========================================================
    # CLIENTES
    # =========================================================

    def load_clients(self):
        search = self.search_input.text().strip()
        clients = get_clients(search)

        self.table.setRowCount(len(clients))

        for row, client in enumerate(clients):
            for col, data in enumerate(client):
                self.table.setItem(row, col, QTableWidgetItem(str(data)))

    def on_client_selected(self):
        selected_row = self.table.currentRow()

        if selected_row < 0:
            self.lbl_client_details.setText(
                "Selecciona un cliente para ver detalles"
            )
            self.orders_table.setRowCount(0)
            self.order_details_frame.setVisible(False)
            self.order_items_table.setRowCount(0)
            self.payments_table.setRowCount(0)
            return

        client_id = int(self.table.item(selected_row, 0).text())
        client_name = self.table.item(selected_row, 1).text()
        client_phone = self.table.item(selected_row, 2).text()

        self.lbl_client_details.setText(
            f"Cliente: {client_name}\n"
            f"Teléfono: {client_phone}"
        )

        self.load_client_orders(client_id)

    # =========================================================
    # UI
    # =========================================================

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # =====================================================
        # PANEL IZQUIERDO
        # =====================================================

        left_panel = QVBoxLayout()

        header = QLabel("Gestión de Clientes")
        header.setObjectName("PageTitle")

        left_panel.addWidget(header)

        # Barra de búsqueda
        search_layout = QHBoxLayout()

        self.search_input = SearchBar(
            "Buscar cliente por nombre o teléfono...",
            on_change=self.load_clients)

        btn_add_client = QPushButton("Agregar Cliente")
        btn_add_client.setObjectName("BtnPrimary")
        btn_add_client.clicked.connect(self.add_client)

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(btn_add_client)

        left_panel.addLayout(search_layout)

        # Tabla clientes
        self.table = QTableWidget()
        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Nombre",
            "Teléfono"
        ])

        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setStyleSheet(
            "QHeaderView::section { background-color: #F5F7FA; padding: 10px; border: none; font-weight: bold; }"
        )
        self.table.setStyleSheet("""
            QTableWidget {
                border-radius: 12px;
                border: 1px solid #E0E4E8;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 8px;
            }
        """)

        self.table.itemSelectionChanged.connect(
            self.on_client_selected
        )

        left_panel.addWidget(self.table)

        # Botones
        actions_layout = QHBoxLayout()

        btn_edit = QPushButton("Editar Cliente")
        btn_edit.setObjectName("BtnPrimary")
        btn_edit.clicked.connect(self.edit_client)

        btn_delete = QPushButton("Eliminar Cliente")
        btn_delete.setObjectName("BtnPrimary")
        btn_delete.clicked.connect(self.delete_client)

        actions_layout.addWidget(btn_edit)
        actions_layout.addWidget(btn_delete)
        actions_layout.addStretch()

        left_panel.addLayout(actions_layout)

        main_layout.addLayout(left_panel, 1)

        # =====================================================
        # PANEL DERECHO
        # =====================================================

        right_panel = QFrame()

        right_panel.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 12px;
                border: 1px solid #E0E4E8;
            }
        """)

        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(20, 20, 20, 20)

        self.lbl_client_details = QLabel(
            "Selecciona un cliente para ver detalles"
        )

        self.lbl_client_details.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
        """)

        right_layout.addWidget(self.lbl_client_details)

        # =====================================================
        # TABLA PEDIDOS
        # =====================================================

        self.orders_table = QTableWidget()

        self.orders_table.setColumnCount(4)

        self.orders_table.setHorizontalHeaderLabels([
            "ID Pedido",
            "Productos",
            "Estado",
            "Total"
        ])

        self.orders_table.setAlternatingRowColors(True)
        self.orders_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.orders_table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.orders_table.horizontalHeader().setStyleSheet(
            "QHeaderView::section { background-color: #F5F7FA; padding: 10px; border: none; font-weight: bold; }"
        )
        self.orders_table.setStyleSheet("""
            QTableWidget {
                border-radius: 12px;
                border: 1px solid #E0E4E8;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 8px;
            }
        """)

        self.orders_table.itemSelectionChanged.connect(
            self.on_order_selected
        )

        right_layout.addWidget(self.orders_table)

        # =====================================================
        # DETALLES PEDIDO
        # =====================================================

        self.order_details_frame = QFrame()
        self.order_details_frame.setVisible(False)

        order_details_layout = QVBoxLayout(
            self.order_details_frame
        )

        self.lbl_order_info = QLabel()
        self.lbl_order_info.setStyleSheet("font-size: 15px; margin-bottom: 12px;")
        order_details_layout.addWidget(self.lbl_order_info)

        self.lbl_balance = QLabel("Saldo pendiente: $0.00")
        self.lbl_balance.setStyleSheet("font-size: 14px; color: #2D7D9A; margin-bottom: 18px;")
        order_details_layout.addWidget(self.lbl_balance)

        order_details_layout.addWidget(QLabel("Productos del pedido:"))
        self.order_items_table = QTableWidget()
        self.order_items_table.setColumnCount(4)
        _etiqueta_v = get_config("etiqueta_variante") or "Talla"
        self.order_items_table.setHorizontalHeaderLabels([
            "Producto",
            _etiqueta_v,
            "Cantidad",
            "Precio unitario"
        ])
        self.order_items_table.setAlternatingRowColors(True)
        self.order_items_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.order_items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.order_items_table.horizontalHeader().setStyleSheet(
            "QHeaderView::section { background-color: #F5F7FA; padding: 10px; border: none; font-weight: bold; }"
        )
        self.order_items_table.setStyleSheet("""
            QTableWidget {
                border-radius: 12px;
                border: 1px solid #E0E4E8;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 8px;
            }
        """)
        order_details_layout.addWidget(self.order_items_table)

        # =====================================================
        # TABLA ABONOS
        # =====================================================

        self.payments_table = QTableWidget()

        self.payments_table.setColumnCount(3)

        self.payments_table.setHorizontalHeaderLabels([
            "Fecha",
            "Monto",
            "ID Abono"
        ])

        self.payments_table.setAlternatingRowColors(True)
        self.payments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.payments_table.horizontalHeader().setStyleSheet(
            "QHeaderView::section { background-color: #F5F7FA; padding: 10px; border: none; font-weight: bold; }"
        )
        self.payments_table.setStyleSheet("""
            QTableWidget {
                border-radius: 12px;
                border: 1px solid #E0E4E8;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 8px;
            }
        """)

        order_details_layout.addWidget(self.payments_table)

        # =====================================================
        # BOTONES PEDIDO
        # =====================================================

        order_buttons_layout = QHBoxLayout()

        self.btn_add_payment = QPushButton("Agregar Abono")
        self.btn_add_payment.setObjectName("BtnPrimary")
        self.btn_add_payment.clicked.connect(self.add_payment)

        self.btn_change_status = QPushButton("Cambiar Estado")
        self.btn_change_status.setObjectName("BtnPrimary")
        self.btn_change_status.clicked.connect(
            self.change_order_status
        )

        self.btn_cancel_order = QPushButton("Cancelar Pedido")
        self.btn_cancel_order.setObjectName("BtnPrimary")
        self.btn_cancel_order.clicked.connect(self.cancel_order)

        order_buttons_layout.addWidget(self.btn_add_payment)
        order_buttons_layout.addWidget(self.btn_change_status)
        order_buttons_layout.addWidget(self.btn_cancel_order)

        order_details_layout.addLayout(order_buttons_layout)

        right_layout.addWidget(self.order_details_frame)

        main_layout.addWidget(right_panel, 1)

    # =========================================================
    # PEDIDOS
    # =========================================================

    def load_client_orders(self, client_id):
        orders = get_orders_by_client(client_id)

        self.orders_table.setRowCount(len(orders))

        for row, order in enumerate(orders):
            total = self.safe_float(order[5])
            order_id = order[0]
            
            # Get payment info to check if unpaid
            payments_data = get_order_payments(order_id)
            paid = self.safe_float(payments_data['total_abonos'])
            balance = max(total - paid, 0.0)
            is_unpaid = balance > 0.0

            self.orders_table.setItem(
                row,
                0,
                QTableWidgetItem(str(order[0]))
            )

            self.orders_table.setItem(
                row,
                1,
                QTableWidgetItem(str(order[2]))
            )
            
            status_item = QTableWidgetItem(str(order[3]))
            if is_unpaid:
                status_item.setText(f"{order[3]} ⚠️")
                status_item.setBackground(QColor("#FFF3CD"))
            self.orders_table.setItem(row, 2, status_item)

            total_item = QTableWidgetItem(f"${total:.2f}")
            if is_unpaid:
                total_item.setText(f"${total:.2f} (Adeuda: ${balance:.2f})")
                total_item.setBackground(QColor("#FFF3CD"))
            self.orders_table.setItem(row, 3, total_item)
        
        # Auto-select first order if available
        if self.orders_table.rowCount() > 0:
            self.orders_table.selectRow(0)
            self.on_order_selected()
        else:
            self.order_details_frame.setVisible(False)
            self.order_items_table.setRowCount(0)
            self.payments_table.setRowCount(0)

    def on_order_selected(self):
        selected_row = self.orders_table.currentRow()

        if selected_row < 0:
            self.order_details_frame.setVisible(False)
            return

        try:
            order_id = int(
                self.orders_table.item(selected_row, 0).text()
            )

            self.show_order_details(order_id)

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"Error al cargar pedido:\n{str(e)}"
            )

    def show_order_details(self, order_id):

        try:
            client_id = int(
                self.table.item(
                    self.table.currentRow(),
                    0
                ).text()
            )

            orders = get_orders_by_client(client_id)
            order = next(
                (o for o in orders if o[0] == order_id),
                None
            )
            order_details = get_order_details(order_id)
            payments_data = get_order_payments(order_id)
            paid = self.safe_float(payments_data['total_abonos'])

            if order:
                total = self.safe_float(order[5])
                balance = max(total - paid, 0.0)
                self.lbl_order_info.setText(
                    f"Pedido ID: {order[0]}"
                    f"\nFecha: {order[4]}"
                    f"\nTotal: ${total:.2f}"
                    f"\nEstado: {order[3]}"
                )
                self.lbl_balance.setText(
                    f"Adelantos: ${paid:.2f} — Saldo pendiente: ${balance:.2f}"
                )
            else:
                self.lbl_order_info.setText("Pedido seleccionado")
                self.lbl_balance.setText(
                    f"Adelantos: ${paid:.2f} — Saldo pendiente: ${0.0:.2f}"
                )

            self.order_items_table.setRowCount(len(order_details))
            for row, item in enumerate(order_details):
                self.order_items_table.setItem(row, 0, QTableWidgetItem(str(item['producto'])))
                self.order_items_table.setItem(row, 1, QTableWidgetItem(str(item['talla'])))
                self.order_items_table.setItem(row, 2, QTableWidgetItem(str(item['cantidad'])))
                self.order_items_table.setItem(row, 3, QTableWidgetItem(f"${self.safe_float(item['precio_unitario']):.2f}"))

            payments = payments_data['payments']
            self.payments_table.setRowCount(len(payments))
            for row, payment in enumerate(payments):
                amount = self.safe_float(payment[1])
                self.payments_table.setItem(row, 0, QTableWidgetItem(str(payment[2])))
                self.payments_table.setItem(row, 1, QTableWidgetItem(f"${amount:.2f}"))
                self.payments_table.setItem(row, 2, QTableWidgetItem(str(payment[0])))

            self.order_details_frame.setVisible(True)

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"Error al mostrar detalles:\n{str(e)}"
            )

    # =========================================================
    # ABONOS
    # =========================================================

    def add_payment(self):

        selected_row = self.orders_table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Seleccionar Pedido",
                "Selecciona un pedido para agregar abono."
            )
            return

        order_id = int(
            self.orders_table.item(selected_row, 0).text()
        )

        from PyQt5.QtWidgets import (
            QDialog,
            QFormLayout,
            QDialogButtonBox
        )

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

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok |
            QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        layout.addWidget(buttons)

        if dialog.exec_():
            amount = amount_spin.value()

            date = date_edit.date().toString(
                "yyyy-MM-dd"
            )

            add_payment(order_id, amount, date)

            app_signals.data_updated.emit()

    # =========================================================
    # ESTADO PEDIDO
    # =========================================================

    def change_order_status(self):

        selected_row = self.orders_table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Seleccionar Pedido",
                "Selecciona un pedido para cambiar estado."
            )
            return

        order_id = int(
            self.orders_table.item(selected_row, 0).text()
        )

        current_status = self.orders_table.item(
            selected_row,
            2
        ).text()

        from PyQt5.QtWidgets import (
            QDialog,
            QDialogButtonBox
        )

        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Cambiar Estado del Pedido"
        )

        layout = QVBoxLayout(dialog)

        combo = QComboBox()

        combo.addItems([
            "Pendiente",
            "Pagado",
            "Cancelado",
            "Listo para entregar"
        ])

        combo.setCurrentText(current_status)

        layout.addWidget(QLabel("Nuevo Estado:"))
        layout.addWidget(combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok |
            QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        layout.addWidget(buttons)

        if dialog.exec_():
            new_status = combo.currentText()

            update_order_status(
                order_id,
                new_status
            )

            app_signals.data_updated.emit()

    # =========================================================
    # CANCELAR PEDIDO
    # =========================================================

    def cancel_order(self):

        selected_row = self.orders_table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Seleccionar Pedido",
                "Selecciona un pedido para cancelar."
            )
            return

        order_id = int(
            self.orders_table.item(selected_row, 0).text()
        )

        confirm = QMessageBox.question(
            self,
            "Cancelar Pedido",
            "¿Deseas cancelar este pedido?"
        )

        if confirm == QMessageBox.Yes:
            cancel_order(order_id)
            app_signals.data_updated.emit()

    # =========================================================
    # CLIENTES CRUD
    # =========================================================

    def add_client(self):

        modal = AddClientModal(self)

        if modal.exec_():
            self.load_clients()

    def edit_client(self):

        selected_row = self.table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Seleccionar Cliente",
                "Selecciona un cliente para editar."
            )
            return

        client_id = int(
            self.table.item(selected_row, 0).text()
        )

        nombre = self.table.item(
            selected_row,
            1
        ).text()

        telefono = self.table.item(
            selected_row,
            2
        ).text()

        modal = EditClientModal(
            self,
            client=(client_id, nombre, telefono)
        )

        if modal.exec_():
            self.load_clients()

    def delete_client(self):

        selected_row = self.table.currentRow()

        if selected_row < 0:
            QMessageBox.warning(
                self,
                "Seleccionar Cliente",
                "Selecciona un cliente para eliminar."
            )
            return

        client_id = int(
            self.table.item(selected_row, 0).text()
        )

        confirm = QMessageBox.question(
            self,
            "Eliminar Cliente",
            "¿Deseas eliminar este cliente?"
        )

        if confirm == QMessageBox.Yes:
            delete_client(client_id)
            app_signals.data_updated.emit()

    # =========================================================
    # REFRESH
    # =========================================================

    def refresh(self):

        _etiqueta_v = get_config("etiqueta_variante") or "Talla"
        self.order_items_table.setHorizontalHeaderLabels(
            ["Producto", _etiqueta_v, "Cantidad", "Precio unitario"])

        self.load_clients()

        if self.table.currentRow() >= 0:

            client_id = int(
                self.table.item(
                    self.table.currentRow(),
                    0
                ).text()
            )

            self.load_client_orders(client_id)

            if self.orders_table.currentRow() >= 0:

                order_id = int(
                    self.orders_table.item(
                        self.orders_table.currentRow(),
                        0
                    ).text()
                )

                self.show_order_details(order_id)
                self.show_order_details(order_id)

        # Evita refrescos duplicados innecesarios
        # self.load_clients()  ← esto ya no es necesario