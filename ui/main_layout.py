from PyQt5.QtWidgets import QWidget, QHBoxLayout, QStackedWidget
from ui.components.sidebar import Sidebar
from ui.views.dashboard_view import DashboardView
from ui.views.inventory_view import InventoryView
from ui.views.sales_view import VentasScreen
from ui.views.orders_view import OrdersView
from ui.views.clients_view import ClientsView
from ui.views.reports_view import ReportsView
from ui.views.config_view import ConfigView
from ui.views.fidelizacion_view import FidelizacionView
from ui.signals import app_signals


class MainLayout(QWidget):
    def __init__(self, logout_callback=None, user_rol='Cajero'):
        super().__init__()
        self.logout_callback = logout_callback
        self.user_rol = user_rol
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar(user_rol=user_rol)

        self.content_stack = QStackedWidget()

        self.dashboard_view = DashboardView()
        self.sales_view = VentasScreen()
        self.orders_view = OrdersView()
        self.inventory_view = InventoryView()
        self.clients_view = ClientsView()
        self.reports_view = ReportsView()
        self.config_view = ConfigView()
        self.fidelizacion_view = FidelizacionView()

        self.content_stack.addWidget(self.dashboard_view)  # 0
        self.content_stack.addWidget(self.sales_view)      # 1
        self.content_stack.addWidget(self.orders_view)     # 2
        self.content_stack.addWidget(self.inventory_view)  # 3
        self.content_stack.addWidget(self.clients_view)    # 4
        self.content_stack.addWidget(self.reports_view)    # 5
        self.content_stack.addWidget(self.config_view)       # 6
        self.content_stack.addWidget(self.fidelizacion_view)  # 7

        self.sidebar.nav_changed.connect(self.content_stack.setCurrentIndex)
        self.sidebar.nav_changed.connect(self.sidebar.set_active_button)
        app_signals.navigate_to.connect(self.content_stack.setCurrentIndex)
        app_signals.navigate_to.connect(self.sidebar.set_active_button)

        if self.logout_callback:
            self.sidebar.logout_requested.connect(self.logout_callback)

        app_signals.data_updated.connect(self.dashboard_view.refresh)
        app_signals.data_updated.connect(self.sales_view.refresh)
        app_signals.data_updated.connect(self.orders_view.refresh)
        app_signals.data_updated.connect(self.inventory_view.refresh)
        app_signals.data_updated.connect(self.clients_view.refresh)
        app_signals.data_updated.connect(self.reports_view.refresh)
        app_signals.data_updated.connect(self.config_view.refresh)
        app_signals.data_updated.connect(self.fidelizacion_view.refresh)

        self.sidebar.set_active_button(0)

        layout.addWidget(self.sidebar)
        layout.addWidget(self.content_stack)
