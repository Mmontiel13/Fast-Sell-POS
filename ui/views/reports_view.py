import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QScrollArea, QTabWidget, QHeaderView, QSizePolicy,
    QDateEdit
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtChart import QChart, QChartView, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis
from PyQt5.QtGui import QPainter, QColor, QFont
from services.db_services import (
    get_daily_report_full, get_monthly_report_full,
    get_config, get_pending_orders_balance
)
from ui.signals import app_signals

PRIMARY   = "#1B263B"
ACCENT    = "#415A77"
SUCCESS   = "#27AE60"
WARNING   = "#E67E22"
DANGER    = "#E74C3C"
LIGHT_BG  = "#F5F7FA"
CARD_BG   = "#FFFFFF"
BORDER    = "#E0E4E8"


class ReportsView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.refresh()
        app_signals.data_updated.connect(self.refresh)

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # Tabs: Diario | Mensual
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: none; background: {LIGHT_BG}; }}
            QTabBar::tab {{ padding: 10px 20px; font-weight: bold; color: {ACCENT}; background: white; border-bottom: 3px solid transparent; font-size: 12px; }}
            QTabBar::tab:selected {{ color: {PRIMARY}; border-bottom: 3px solid {PRIMARY}; }}
        """)

        self.tab_diario   = self._build_daily_tab()
        self.tab_mensual  = self._build_monthly_tab()
        self.tabs.addTab(self.tab_diario, "Reporte Diario")
        self.tabs.addTab(self.tab_mensual, "Reporte Mensual")
        outer.addWidget(self.tabs)

    # ─── PESTAÑA DIARIA ───────────────────────────────────────────────
    def _build_daily_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar fecha
        toolbar = QWidget()
        toolbar.setStyleSheet(f"background:{CARD_BG}; border-bottom:1px solid {BORDER};")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(24, 12, 24, 12)
        tb_layout.addWidget(QLabel("📅  Fecha:"))
        self.date_diario = QDateEdit()
        self.date_diario.setDate(QDate.currentDate())
        self.date_diario.setCalendarPopup(True)
        self.date_diario.setStyleSheet("padding:6px; border:1px solid #DCDFE6; border-radius:8px;")
        self.date_diario.dateChanged.connect(self._load_daily)
        tb_layout.addWidget(self.date_diario)
        tb_layout.addStretch()
        btn_pdf = QPushButton("⬇ Exportar PDF")
        btn_pdf.setStyleSheet("background-color: #1B263B; color: #FFFFFF; border-radius:8px; padding:8px 16px;")
        btn_pdf.clicked.connect(self.export_daily_pdf)
        tb_layout.addWidget(btn_pdf)
        layout.addWidget(toolbar)

        # Contenido scrollable
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none; background:" + LIGHT_BG)
        self._daily_content = QWidget()
        self._daily_layout  = QVBoxLayout(self._daily_content)
        self._daily_layout.setContentsMargins(24, 20, 24, 24)
        self._daily_layout.setSpacing(20)
        scroll.setWidget(self._daily_content)
        layout.addWidget(scroll)
        return widget

    def _load_daily(self):
        date_str = self.date_diario.date().toString("yyyy-MM-dd")
        data = get_daily_report_full(date_str)
        nombre_local = get_config('nombre_negocio') or 'Fast Sale'
        self._clear(self._daily_layout)

        # ── ENCABEZADO ────────────────────────────────────────────────
        header = self._make_header(
            nombre_local,
            f"Reporte Diario — {date_str}"
        )
        self._daily_layout.addWidget(header)

        # ── RESUMEN ───────────────────────────────────────────────────
        resumen_frame = self._card()
        r_layout = QVBoxLayout(resumen_frame)
        r_layout.addWidget(self._section_lbl("Resumen del Día"))

        grid = QGridLayout()
        grid.setSpacing(12)
        cards = [
            ("Ventas rápidas",    f"${data['total_ventas_rapidas']:,.2f}", PRIMARY),
            ("Abonos de pedidos", f"${data['total_abonos']:,.2f}",         ACCENT),
            ("Ingresos totales",  f"${data['total_ingresos']:,.2f}",       SUCCESS),
            ("# Transacciones",   str(data['num_ventas'] + data['num_abonos']), WARNING),
        ]
        for i, (t, v, c) in enumerate(cards):
            grid.addWidget(self._kpi_card(t, v, c), 0, i)
        r_layout.addLayout(grid)
        self._daily_layout.addWidget(resumen_frame)

        # ── TABLA VENTAS RÁPIDAS ──────────────────────────────────────
        v_frame = self._card()
        v_layout = QVBoxLayout(v_frame)
        v_layout.addWidget(self._section_lbl(f"Ventas Rápidas ({data['num_ventas']})"))

        vtable = self._make_table(["ID", "Artículos", "# Items", "Total"], min_h=140)
        vtable.setRowCount(len(data['ventas']))
        total_global = 0
        for row, v in enumerate(data['ventas']):
            vtable.setItem(row, 0, QTableWidgetItem(str(v['id_venta'])))
            vtable.setItem(row, 1, QTableWidgetItem(str(v['articulos'] or '—')))
            vtable.setItem(row, 2, QTableWidgetItem(str(v['num_articulos'])))
            item_total = QTableWidgetItem(f"${(v['total'] or 0):,.2f}")
            item_total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            vtable.setItem(row, 3, item_total)
            total_global += v['total'] or 0
        # Fila total
        row_total = len(data['ventas'])
        vtable.setRowCount(row_total + 1)
        lbl_t = QTableWidgetItem("TOTAL")
        lbl_t.setFont(QFont("", -1, QFont.Bold))
        lbl_t.setBackground(QColor(LIGHT_BG))
        vtable.setItem(row_total, 2, lbl_t)
        val_t = QTableWidgetItem(f"${total_global:,.2f}")
        val_t.setFont(QFont("", -1, QFont.Bold))
        val_t.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        val_t.setBackground(QColor(LIGHT_BG))
        vtable.setItem(row_total, 3, val_t)
        self._fit_table_height(vtable, row_total + 1, max_visible_rows=10)
        v_layout.addWidget(vtable)
        self._daily_layout.addWidget(v_frame)

        # ── TABLA ABONOS PEDIDOS ──────────────────────────────────────
        a_frame = self._card()
        a_layout = QVBoxLayout(a_frame)
        a_layout.addWidget(self._section_lbl(f"Abonos de Pedidos ({data['num_abonos']})"))

        atable = self._make_table(["Pedido #", "Cliente", "Artículos", "Monto"], min_h=120)
        atable.setRowCount(len(data['abonos_pedidos']))
        total_abonos = 0
        for row, a in enumerate(data['abonos_pedidos']):
            atable.setItem(row, 0, QTableWidgetItem(str(a['id_venta'])))
            atable.setItem(row, 1, QTableWidgetItem(a['cliente']))
            atable.setItem(row, 2, QTableWidgetItem(str(a['articulos'] or '—')))
            m = QTableWidgetItem(f"${(a['monto'] or 0):,.2f}")
            m.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            atable.setItem(row, 3, m)
            total_abonos += a['monto'] or 0
        row_total = len(data['abonos_pedidos'])
        atable.setRowCount(row_total + 1)
        lt = QTableWidgetItem("TOTAL")
        lt.setFont(QFont("", -1, QFont.Bold))
        lt.setBackground(QColor(LIGHT_BG))
        atable.setItem(row_total, 2, lt)
        vt = QTableWidgetItem(f"${total_abonos:,.2f}")
        vt.setFont(QFont("", -1, QFont.Bold))
        vt.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        vt.setBackground(QColor(LIGHT_BG))
        atable.setItem(row_total, 3, vt)
        a_layout.addWidget(atable)
        self._daily_layout.addWidget(a_frame)

        # ── PEDIDOS PENDIENTES (al día actual) ─────────────────────────
        self._daily_layout.addWidget(self._build_pedidos_pendientes())
        self._daily_layout.addStretch()

    # ─── PESTAÑA MENSUAL ──────────────────────────────────────────────
    def _build_monthly_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        toolbar = QWidget()
        toolbar.setStyleSheet(f"background:{CARD_BG}; border-bottom:1px solid {BORDER};")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(24, 12, 24, 12)

        from PyQt5.QtWidgets import QSpinBox
        tb_layout.addWidget(QLabel("📆  Mes:"))
        self.spin_month = QSpinBox()
        self.spin_month.setRange(1, 12)
        self.spin_month.setValue(datetime.date.today().month)
        self.spin_month.setStyleSheet("padding:6px; border:1px solid #DCDFE6; border-radius:8px;")
        self.spin_year = QSpinBox()
        self.spin_year.setRange(2020, 2040)
        self.spin_year.setValue(datetime.date.today().year)
        self.spin_year.setStyleSheet("padding:6px; border:1px solid #DCDFE6; border-radius:8px;")
        tb_layout.addWidget(self.spin_month)
        tb_layout.addWidget(QLabel("/"))
        tb_layout.addWidget(self.spin_year)
        # btn_go = QPushButton("Ver")
        # btn_go.setStyleSheet("background-color: #1B263B; color: #FFFFFF; border-radius:8px; padding:8px 16px;")
        # btn_go.clicked.connect(self._load_monthly)
        # tb_layout.addWidget(btn_go)
        tb_layout.addStretch()
        btn_pdf = QPushButton("⬇ Exportar PDF")
        btn_pdf.setStyleSheet("background-color: #1B263B; color: #FFFFFF; border-radius:8px; padding:8px 16px;")
        btn_pdf.clicked.connect(self.export_monthly_pdf)
        tb_layout.addWidget(btn_pdf)
        layout.addWidget(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none; background:" + LIGHT_BG)
        self._monthly_content = QWidget()
        self._monthly_layout  = QVBoxLayout(self._monthly_content)
        self._monthly_layout.setContentsMargins(24, 20, 24, 24)
        self._monthly_layout.setSpacing(20)
        scroll.setWidget(self._monthly_content)
        layout.addWidget(scroll)
        return widget

    def _load_monthly(self):
        month = self.spin_month.value()
        year  = self.spin_year.value()
        data = get_monthly_report_full(year, month)
        nombre_local = get_config('nombre_negocio') or 'Fast Sale'
        meses_es = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                    'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        self._clear(self._monthly_layout)

        header = self._make_header(nombre_local,
            f"Reporte Mensual — {meses_es[month-1]} {year}")
        self._monthly_layout.addWidget(header)

        # KPIs
        resumen = self._card()
        r_layout = QVBoxLayout(resumen)
        r_layout.addWidget(self._section_lbl("Resumen del Período"))
        periodo_lbl = QLabel(
            f"Período: {data['month_label']}-01 → {data['month_label']}-{self._last_day(year,month):02d}   |   "
            f"Días con actividad: {data['num_dias']}   |   "
            f"Ingresos totales: <b>${data['total_mes']:,.2f}</b>"
        )
        periodo_lbl.setStyleSheet("font-size: 13px; color: #34495E; padding: 8px 0;")
        r_layout.addWidget(periodo_lbl)

        grid = QGridLayout()
        grid.setSpacing(12)
        kpis = [
            ("Ingresos del mes",   f"${data['total_mes']:,.2f}",          PRIMARY),
            ("Pedidos activos",    str(data['pedidos_activos']),            ACCENT),
            ("Adeudos pendientes", f"${data['adeudos']:,.2f}",             DANGER),
            ("Pedidos pagados",    str(data['pedidos_pagados']),            SUCCESS),
        ]
        for i, (t, v, c) in enumerate(kpis):
            grid.addWidget(self._kpi_card(t, v, c), 0, i)
        r_layout.addLayout(grid)
        self._monthly_layout.addWidget(resumen)

        # Tabla días
        dias_frame = self._card()
        d_layout = QVBoxLayout(dias_frame)
        d_layout.addWidget(self._section_lbl("Desglose por Día"))

        dtable = self._make_table(["Fecha", "Ventas", "Total Ventas", "Artículos", "Abonos Cobrados", "Total Día"], min_h=200)
        dtable.setRowCount(len(data['dias']) + 1)
        sum_ventas = sum_art = sum_abonos = sum_total = 0
        for row, d in enumerate(data['dias']):
            dtable.setItem(row, 0, QTableWidgetItem(d['fecha']))
            dtable.setItem(row, 1, QTableWidgetItem(str(d['num_ventas'])))
            t_v = QTableWidgetItem(f"${d['total_ventas']:,.2f}")
            t_v.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            dtable.setItem(row, 2, t_v)
            dtable.setItem(row, 3, QTableWidgetItem(str(d['articulos'])))
            t_a = QTableWidgetItem(f"${d['total_abonos']:,.2f}")
            t_a.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            dtable.setItem(row, 4, t_a)
            t_d = QTableWidgetItem(f"${d['total_dia']:,.2f}")
            t_d.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            dtable.setItem(row, 5, t_d)
            sum_ventas += d['num_ventas']; sum_art += d['articulos']
            sum_abonos += d['total_abonos']; sum_total += d['total_dia']
        # Fila totales
        r = len(data['dias'])
        for col, val in enumerate(["TOTAL", str(sum_ventas), f"${sum(d['total_ventas'] for d in data['dias']):,.2f}",
                                    str(sum_art), f"${sum_abonos:,.2f}", f"${sum_total:,.2f}"]):
            item = QTableWidgetItem(val)
            item.setFont(QFont("", -1, QFont.Bold))
            item.setBackground(QColor(LIGHT_BG))
            if col in [2, 4, 5]:
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            dtable.setItem(r, col, item)

        self._fit_table_height(dtable, len(data['dias']) + 1, max_visible_rows=7)
        d_layout.addWidget(dtable)
        self._monthly_layout.addWidget(dias_frame)

        # Pedidos pendientes
        self._monthly_layout.addWidget(self._build_pedidos_pendientes())
        self._monthly_layout.addStretch()

    def _build_pedidos_pendientes(self):
        frame = self._card()
        layout = QVBoxLayout(frame)
        layout.addWidget(self._section_lbl("📋 Estado de Pedidos Pendientes"))

        orders = get_pending_orders_balance()
        table = self._make_table(["Pedido #", "Cliente", "Total", "Pagado", "Adeudo"], min_h=120)
        table.setRowCount(len(orders))
        total_adeudos = 0
        for row, o in enumerate(orders):
            table.setItem(row, 0, QTableWidgetItem(str(o[0])))
            table.setItem(row, 1, QTableWidgetItem(str(o[1])))
            t = QTableWidgetItem(f"${(o[2] or 0):,.2f}")
            t.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            table.setItem(row, 2, t)
            p = QTableWidgetItem(f"${(o[3] or 0):,.2f}")
            p.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            table.setItem(row, 3, p)
            adeudo = o[4] or 0
            a = QTableWidgetItem(f"${adeudo:,.2f}")
            a.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if adeudo > 0:
                a.setForeground(QColor(DANGER))
            table.setItem(row, 4, a)
            total_adeudos += adeudo

        lbl_adeudo = QLabel(f"Total adeudos (ingresos próximos): <b>${total_adeudos:,.2f}</b>")
        lbl_adeudo.setStyleSheet(f"color:{DANGER}; font-size:13px; padding:6px 0;")
        layout.addWidget(table)
        layout.addWidget(lbl_adeudo)
        return frame

    # ─── EXPORTACIÓN PDF ──────────────────────────────────────────────
    def export_daily_pdf(self):
        date_str = self.date_diario.date().toString("yyyy-MM-dd")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar reporte diario", f"reporte_diario_{date_str}.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
        except ImportError:
            QMessageBox.warning(self, "Dependencia", "Instala reportlab:\npip install reportlab")
            return

        data = get_daily_report_full(date_str)
        nombre_local = get_config('nombre_negocio') or 'Fast Sale'
        doc = SimpleDocTemplate(path, pagesize=letter, topMargin=0.5*inch)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('title', fontSize=18, fontName='Helvetica-Bold',
                                      textColor=colors.HexColor(PRIMARY), spaceAfter=4)
        sub_style   = ParagraphStyle('sub', fontSize=11, textColor=colors.HexColor(ACCENT), spaceAfter=12)
        sec_style   = ParagraphStyle('sec', fontSize=13, fontName='Helvetica-Bold',
                                      textColor=colors.HexColor(PRIMARY), spaceBefore=12, spaceAfter=6)

        story = [
            Paragraph("Fast Sale POS", title_style),
            Paragraph(""),
            Paragraph(f"¡Hola, {nombre_local}! Este es tu Reporte Diario — {date_str}", sub_style),
            Spacer(1, 0.1*inch),
            Paragraph("Resumen del Día", sec_style),
        ]

        # Tabla resumen
        summary_data = [
            ["Métrica", "Valor"],
            ["Ventas rápidas",    f"${data['total_ventas_rapidas']:,.2f}"],
            ["Abonos de pedidos", f"${data['total_abonos']:,.2f}"],
            ["Ingresos totales",  f"${data['total_ingresos']:,.2f}"],
            ["# Transacciones",   str(data['num_ventas'] + data['num_abonos'])],
        ]
        t = Table(summary_data, colWidths=[3.3*inch, 3.3*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor(PRIMARY)),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F5F7FA')]),
            
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.15*inch))

        # Tabla ventas
        story.append(Paragraph(f"Ventas Rápidas ({data['num_ventas']})", sec_style))
        vdata = [["ID", "Artículos", "# Items", "Total"]]
        for v in data['ventas']:
            vdata.append([str(v['id_venta']), str(v['articulos'] or '—'),
                          str(v['num_articulos']), f"${(v['total'] or 0):,.2f}"])
        vdata.append(["", "", "TOTAL", f"${data['total_ventas_rapidas']:,.2f}"])
        vt = Table(vdata, colWidths=[0.6*inch, 3.5*inch, 0.8*inch, 1.1*inch])
        vt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor(ACCENT)),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME',   (0,-1),(-1,-1),'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#F5F7FA')]),
            ('BACKGROUND', (0,-1),(-1,-1), colors.HexColor('#EBF5FB')),
            
            ('ALIGN', (3,0), (3,-1), 'RIGHT'),
        ]))
        story.append(vt)
        story.append(Spacer(1, 0.1*inch))

        # Pedidos pendientes
        orders = get_pending_orders_balance()
        story.append(Paragraph("Pedidos Pendientes", sec_style))
        odata = [["Pedido #", "Cliente", "Total", "Pagado", "Adeudo"]]
        total_ad = 0
        for o in orders:
            odata.append([str(o[0]), str(o[1]), f"${(o[2] or 0):,.2f}",
                          f"${(o[3] or 0):,.2f}", f"${(o[4] or 0):,.2f}"])
            total_ad += o[4] or 0
        odata.append(["","","","Total adeudos", f"${total_ad:,.2f}"])
        ot = Table(odata, colWidths=[0.7*inch, 2*inch, 1.1*inch, 1.1*inch, 1.1*inch])
        ot.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor(PRIMARY)),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME',   (0,-1),(-1,-1),'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0,1),(-1,-2), [colors.white, colors.HexColor('#F5F7FA')]),
            ('BACKGROUND', (0,-1),(-1,-1), colors.HexColor('#FDEDEC')),
            
            ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
        ]))
        story.append(ot)

        doc.build(story)
        QMessageBox.information(self, "Exportado", f"Reporte guardado en:\n{path}")

    def export_monthly_pdf(self):
        month = self.spin_month.value()
        year  = self.spin_year.value()
        path, _ = QFileDialog.getSaveFileName(self, "Guardar reporte mensual",
                    f"reporte_mensual_{year}_{month:02d}.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
        except ImportError:
            QMessageBox.warning(self, "Dependencia", "Instala reportlab:\npip install reportlab")
            return

        data = get_monthly_report_full(year, month)
        nombre_local = get_config('nombre_negocio') or 'Fast Sale'
        meses = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                 'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
        doc = SimpleDocTemplate(path, pagesize=letter, topMargin=0.5*inch)
        styles = getSampleStyleSheet()
        title_s = ParagraphStyle('t', fontSize=18, fontName='Helvetica-Bold',
                                  textColor=colors.HexColor(PRIMARY), spaceAfter=4)
        sub_s   = ParagraphStyle('s', fontSize=11, textColor=colors.HexColor(ACCENT), spaceAfter=12)
        sec_s   = ParagraphStyle('sec', fontSize=13, fontName='Helvetica-Bold',
                                  textColor=colors.HexColor(PRIMARY), spaceBefore=12, spaceAfter=6)
        story = [
            Paragraph("Fast Sale POS", title_s),
            Paragraph(""),
            Paragraph(f"¡Hola, {nombre_local}! Este es tu Reporte Mensual — {meses[month-1]} {year}", sub_s),
            Paragraph("Resumen del Período", sec_s),
        ]
        sdata = [["Métrica","Valor"],
                 ["Ingresos del mes", f"${data['total_mes']:,.2f}"],
                 ["Días con actividad", str(data['num_dias'])],
                 ["Pedidos activos", str(data['pedidos_activos'])],
                 ["Adeudos pendientes", f"${data['adeudos']:,.2f}"],
                 ["Pedidos pagados", str(data['pedidos_pagados'])],
                 ["Pedidos entregados", str(data['pedidos_entregados'])]]
        st = Table(sdata, colWidths=[3.3*inch, 3.3*inch])
        st.setStyle(TableStyle([
            ('BACKGROUND', (0,0),(-1,0), colors.HexColor(PRIMARY)),
            ('TEXTCOLOR',  (0,0),(-1,0), colors.white),
            ('FONTNAME',   (0,0),(-1,0), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F7FA')]),
            
            ('ALIGN',(1,0),(1,-1),'RIGHT'),
        ]))
        story.append(st)
        story.append(Spacer(1,0.15*inch))
        story.append(Paragraph("Desglose por Día", sec_s))
        ddata = [["Fecha","Ventas","Total Ventas","Artículos","Abonos","Total Día"]]
        for d in data['dias']:
            ddata.append([d['fecha'], str(d['num_ventas']),
                          f"${d['total_ventas']:,.2f}", str(d['articulos']),
                          f"${d['total_abonos']:,.2f}", f"${d['total_dia']:,.2f}"])
        ddata.append(["TOTAL","","","","",f"${data['total_mes']:,.2f}"])
        dt = Table(ddata, colWidths=[1.1*inch]*6)
        dt.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor(ACCENT)),
            ('TEXTCOLOR', (0,0),(-1,0),colors.white),
            ('FONTNAME',  (0,0),(-1,0),'Helvetica-Bold'),
            ('FONTNAME',  (0,-1),(-1,-1),'Helvetica-Bold'),
            ('ROWBACKGROUNDS',(0,1),(-1,-2),[colors.white,colors.HexColor('#F5F7FA')]),
            ('BACKGROUND',(0,-1),(-1,-1),colors.HexColor('#EBF5FB')),
            
            ('ALIGN',(2,0),(-1,-1),'RIGHT'),
        ]))
        story.append(dt)
        doc.build(story)
        QMessageBox.information(self, "Exportado", f"Reporte guardado en:\n{path}")

    # ─── HELPERS ──────────────────────────────────────────────────────
    def refresh(self):
        self._load_daily()
        # Solo cargar mensual si los spinboxes ya fueron creados
        if hasattr(self, 'spin_month') and hasattr(self, 'spin_year'):
            self._load_monthly()

    def _make_header(self, nombre, subtitle):
        frame = QFrame()
        frame.setStyleSheet(f"background: {PRIMARY}; border-radius: 12px;")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(24, 20, 24, 20)
        import os
        from PyQt5.QtGui import QPixmap
        top_row = QHBoxLayout()
        logo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'white-logo.png')
        logo_img = QLabel()
        pix = QPixmap(logo_path)
        if not pix.isNull():
            logo_img.setPixmap(pix.scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top_row.addWidget(logo_img)
        top_row.addStretch()
        layout.addLayout(top_row)
        title = QLabel(f"¡Hola, {nombre}!")
        title.setStyleSheet("color: white; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)
        sub = QLabel(subtitle)
        sub.setStyleSheet("color: #A8C4D8; font-size: 14px;")
        layout.addWidget(sub)
        return frame

    def _kpi_card(self, title, value, color):
        frame = QFrame()
        frame.setStyleSheet(f"background: {CARD_BG}; border-radius: 10px;")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        t = QLabel(title)
        t.setStyleSheet(f"color: {ACCENT}; font-size: 12px; font-weight: bold;")
        v = QLabel(value)
        v.setStyleSheet(f"color: {color}; font-size: 22px; font-weight: bold;")
        layout.addWidget(t)
        layout.addWidget(v)
        return frame

    def _card(self):
        f = QFrame()
        f.setStyleSheet(f"background:{CARD_BG}; border-radius:12px;")
        return f

    def _section_lbl(self, text):
        l = QLabel(text)
        l.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {PRIMARY}; padding: 4px 0 8px 0;")
        return l

    def _make_table(self, headers, min_h=150):
        t = QTableWidget()
        t.setColumnCount(len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.setMinimumHeight(min_h)
        t.setSizePolicy(
            t.sizePolicy().horizontalPolicy(),
            t.sizePolicy().verticalPolicy())
        t.setAlternatingRowColors(True)
        t.setSelectionMode(QTableWidget.NoSelection)
        t.setEditTriggers(QTableWidget.NoEditTriggers)
        t.verticalHeader().setVisible(False)
        t.setShowGrid(False)
        hdr = t.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Stretch)
        hdr.setStretchLastSection(True)
        hdr.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hdr.setStyleSheet(
            "QHeaderView::section { background-color: #1B263B; color: white;"
            " padding: 8px; border: none; font-weight: bold; }")
        t.setStyleSheet(
            "QTableWidget { border: none; border-radius: 8px; }"
            "QTableWidget::item { padding: 8px; border-bottom: 1px solid #F0F0F0; }"
            "QTableWidget::item:alternate { background: #F9FAFB; }")
        return t

    def _fit_table_height(self, table, num_rows, max_visible_rows=10,
                          row_h=36, header_h=38):
        """
        Ajusta la altura de la tabla al número real de filas, hasta un máximo
        de `max_visible_rows`. Si hay más filas, la tabla mantiene esa altura
        y permite scroll interno (comportamiento por defecto de QTableWidget).
        """
        visible_rows = max(1, min(num_rows, max_visible_rows))
        height = header_h + visible_rows * row_h + 4
        table.setMinimumHeight(height)
        table.setMaximumHeight(height)

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
            elif item.layout():
                self._clear(item.layout())

    def _last_day(self, year, month):
        import calendar
        return calendar.monthrange(year, month)[1]
