import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
    QPushButton, QScrollArea, QSizePolicy
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtChart import QChart, QChartView, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis
from PyQt5.QtGui import QPainter, QColor
from services.db_services import (
    get_total_sales_today, get_orders_count, get_clients_count,
    get_products_count, get_weekly_sales_data, get_recent_activity,
    get_dashboard_extra, get_low_stock_variants
)
from ui.signals import app_signals

PRIMARY  = "#1B263B"
ACCENT   = "#415A77"
SUCCESS  = "#27AE60"
WARNING  = "#E67E22"
DANGER   = "#E74C3C"
INFO     = "#2980B9"
LIGHT_BG = "#F5F7FA"
BORDER   = "#E0E4E8"


class DashboardView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.refresh()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none; background:" + LIGHT_BG)
        content = QWidget()
        self._main = QVBoxLayout(content)
        self._main.setContentsMargins(28, 24, 28, 28)
        self._main.setSpacing(24)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        # Header
        today_str = datetime.date.today().strftime("%A %d de %B, %Y")
        lbl_h = QLabel("Dashboard")
        lbl_h.setObjectName("PageTitle")
        lbl_d = QLabel(today_str.capitalize())
        lbl_d.setObjectName("MetaLabel")
        self._main.addWidget(lbl_h)
        self._main.addWidget(lbl_d)

        # KPI grid
        self._kpi_grid = QGridLayout()
        self._kpi_grid.setSpacing(14)
        self._main.addLayout(self._kpi_grid)

        # Alerta de stock bajo
        self._stock_alert_section = self._section("⚠ Stock Bajo")
        self._stock_alert_section.setStyleSheet(
            "font-size:15px; font-weight:bold; color:#E74C3C;")
        self._main.addWidget(self._stock_alert_section)
        self._stock_alert_layout = QVBoxLayout()
        self._stock_alert_layout.setSpacing(4)
        self._main.addLayout(self._stock_alert_layout)

        # Acciones rápidas
        self._main.addWidget(self._section("Acciones Rápidas"))
        actions = QHBoxLayout()
        actions.setSpacing(10)
        for label, idx, color in [
            ("Nueva Venta",      1, PRIMARY),
            ("Nuevo Pedido",     1, ACCENT),
            ("Ver Inventario",   3, INFO),
            ("Ver Reportes",     5, SUCCESS),
        ]:
            btn = QPushButton(label)
            btn.setMinimumHeight(40)
            btn.setStyleSheet(
                f"background:{color}; color:white; border-radius:8px; "
                "padding:8px 16px; font-weight:bold;")
            btn.clicked.connect(lambda _, i=idx: app_signals.navigate_to.emit(i))
            actions.addWidget(btn)
        actions.addStretch()
        self._main.addLayout(actions)

        # Actividad reciente
        self._main.addWidget(self._section("Actividad Reciente"))
        self._activity_layout = QVBoxLayout()
        self._activity_layout.setSpacing(6)
        self._main.addLayout(self._activity_layout)

        # Gráfica
        self._main.addWidget(self._section("Ventas de los últimos 7 días"))
        self._chart_view = QChartView()
        self._chart_view.setRenderHint(QPainter.Antialiasing)
        self._chart_view.setMinimumHeight(220)
        self._main.addWidget(self._chart_view)
        self._main.addStretch()

    def refresh(self):
        self._update_kpis()
        self._update_stock_alerts()
        self._update_activity()
        self._update_chart()

    def _update_stock_alerts(self):
        self._clear_layout(self._stock_alert_layout)
        low = get_low_stock_variants()
        self._stock_alert_section.setVisible(bool(low))
        if not low:
            return
        for nombre, talla, stock, min_can, _ in low:
            row = QFrame()
            row.setStyleSheet(
                "background:#FDEDEC; border-radius:8px; border-left:4px solid #E74C3C;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 6, 12, 6)
            lbl = QLabel(
                f"<b>{nombre}</b> — {talla}: "
                f"<span style='color:#E74C3C;'>{stock} unidades</span> "
                f"(mínimo {min_can})")
            lbl.setStyleSheet("font-size:13px;")
            rl.addWidget(lbl)
            rl.addStretch()
            self._stock_alert_layout.addWidget(row)

    def _update_kpis(self):
        extra = get_dashboard_extra()
        kpis = [
            # (título, valor, subtítulo, color_acento, col, row)
            ("Ventas Hoy",           f"${get_total_sales_today():,.2f}",
             "ingresos del día",          PRIMARY,  0, 0),
            ("Ventas del Mes",       f"${extra['ventas_mes']:,.2f}",
             "acumulado mensual",         ACCENT,   1, 0),
            ("Ticket Promedio",      f"${extra['ticket_promedio']:,.2f}",
             "por transacción hoy",       INFO,     2, 0),
            ("Pedidos Activos",      str(get_orders_count()),
             "en proceso",               WARNING,  0, 1),
            ("Clientes",             str(get_clients_count()),
             "registrados",              SUCCESS,  1, 1),
            ("Productos",            str(get_products_count()),
             "en catálogo",              PRIMARY,  2, 1),
            ("Stock Crítico",        str(extra['stock_critico']),
             "variantes bajo mínimo",    DANGER,   3, 0),
            ("Pedidos Pendientes",   str(extra['pedidos_pendientes']),
             "por entregar",             WARNING,  3, 1),
        ]
        self._clear_grid(self._kpi_grid)
        for titulo, valor, sub, color, col, row in kpis:
            self._kpi_grid.addWidget(
                self._kpi_card(titulo, valor, sub, color), row, col)

    def _update_activity(self):
        self._clear_layout(self._activity_layout)
        activities = get_recent_activity(5)
        if not activities:
            lbl = QLabel("Sin actividad reciente.")
            lbl.setStyleSheet("color:#7F8C8D; padding:8px;")
            self._activity_layout.addWidget(lbl)
            return
        for act in activities:
            row = QFrame()
            row.setStyleSheet("background:white; border-radius:8px;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(14, 8, 14, 8)
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{ACCENT}; font-size:10px;")
            lbl = QLabel(act)
            lbl.setStyleSheet("font-size:13px;")
            rl.addWidget(dot)
            rl.addWidget(lbl)
            rl.addStretch()
            self._activity_layout.addWidget(row)

    def _update_chart(self):
        sales_map = get_weekly_sales_data()
        categories, values = [], []
        for i in range(6, -1, -1):
            date = QDate.currentDate().addDays(-i)
            categories.append(date.toString('dd/MM'))
            values.append(sales_map.get(date.toString('yyyy-MM-dd'), 0))

        bar_set = QBarSet("Ventas")
        bar_set.setColor(QColor(ACCENT))
        bar_set.append(values)
        series = QBarSeries()
        series.append(bar_set)

        chart = QChart()
        chart.addSeries(series)
        chart.setTitle("")
        chart.setBackgroundVisible(False)
        chart.setAnimationOptions(QChart.SeriesAnimations)
        chart.legend().hide()

        ax = QBarCategoryAxis()
        ax.append(categories)
        chart.addAxis(ax, Qt.AlignBottom)
        series.attachAxis(ax)

        ay = QValueAxis()
        ay.setRange(0, max(values) * 1.3 if any(v > 0 for v in values) else 100)
        ay.setLabelFormat("$%.0f")
        chart.addAxis(ay, Qt.AlignLeft)
        series.attachAxis(ay)

        self._chart_view.setChart(chart)

    # ── Helpers ────────────────────────────────────────────────────
    def _kpi_card(self, titulo, valor, subtitulo, color):
        card = QFrame()
        card.setStyleSheet("background:white; border-radius:12px;")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(4)

        accent_bar = QFrame()
        accent_bar.setFixedSize(32, 4)
        accent_bar.setStyleSheet(f"background:{color}; border-radius:2px;")
        cl.addWidget(accent_bar)

        lbl_v = QLabel(valor)
        lbl_v.setObjectName("ValueLabel")
        cl.addWidget(lbl_v)

        lbl_t = QLabel(titulo)
        lbl_t.setStyleSheet(f"font-size:13px; font-weight:bold; color:{color};")
        lbl_s = QLabel(subtitulo)
        lbl_s.setStyleSheet("font-size:11px; color:#7F8C8D;")
        cl.addWidget(lbl_t)
        cl.addWidget(lbl_s)
        return card

    def _section(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("SectionTitle")
        return lbl

    def _clear_grid(self, grid):
        while grid.count():
            item = grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
