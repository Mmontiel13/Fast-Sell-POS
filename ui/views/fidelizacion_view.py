import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QScrollArea, QTableWidgetItem,
    QLineEdit, QComboBox, QMessageBox, QProgressBar, QSplitter
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor, QFont
from services.db_services import (
    get_promociones, add_promocion, update_promocion, delete_promocion,
    get_progreso_cliente, reset_progreso_cliente, get_ranking_fidelizacion,
    get_clients, get_config
)
from ui.modals.promo_modal import PromoModal
from ui.components.app_table import AppTable
from ui.signals import app_signals

PRIMARY   = "#1B263B"
ACCENT    = "#415A77"
SUCCESS   = "#27AE60"
WARNING   = "#E67E22"
DANGER    = "#E74C3C"
LIGHT_BG  = "#F5F7FA"
BORDER    = "#E0E4E8"


class FidelizacionView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.refresh()
        app_signals.data_updated.connect(self.refresh)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # Header
        hdr = QHBoxLayout()
        lbl = QLabel("Fidelización de Clientes")
        lbl.setObjectName("PageTitle")
        hdr.addWidget(lbl)
        hdr.addStretch()
        btn_nueva = QPushButton("+ Nueva Promoción")
        btn_nueva.setStyleSheet(
            f"background:{PRIMARY}; color:white; border-radius:8px; "
            "padding:8px 18px; font-weight:bold;")
        btn_nueva.clicked.connect(self._nueva_promo)
        hdr.addWidget(btn_nueva)
        layout.addLayout(hdr)

        # Splitter: izq = promociones, der = progreso/ranking
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background: #E0E4E8; }")

        # ── Panel izquierdo: Promociones ───────────────────────────
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 8, 0)
        ll.setSpacing(12)

        lbl_promos = QLabel("Promociones Activas")
        lbl_promos.setObjectName("SectionTitle")
        ll.addWidget(lbl_promos)

        self.promo_scroll = QScrollArea()
        self.promo_scroll.setWidgetResizable(True)
        self.promo_scroll.setStyleSheet("border:none;")
        self.promo_container = QWidget()
        self.promo_layout = QVBoxLayout(self.promo_container)
        self.promo_layout.setAlignment(Qt.AlignTop)
        self.promo_layout.setSpacing(10)
        self.promo_scroll.setWidget(self.promo_container)
        ll.addWidget(self.promo_scroll)
        splitter.addWidget(left)

        # ── Panel derecho: Clientes + Ranking ─────────────────────
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(8, 0, 0, 0)
        rl.setSpacing(12)

        # Búsqueda de cliente para ver progreso
        lbl_prog = QLabel("Progreso por Cliente")
        lbl_prog.setObjectName("SectionTitle")
        rl.addWidget(lbl_prog)

        search_row = QHBoxLayout()
        self.cb_cliente = QComboBox()
        self.cb_cliente.setStyleSheet("padding:7px; border:1px solid #DCDFE6; border-radius:8px;")
        self.cb_cliente.currentIndexChanged.connect(self._load_progreso)
        search_row.addWidget(self.cb_cliente, 1)
        rl.addLayout(search_row)

        self.progreso_scroll = QScrollArea()
        self.progreso_scroll.setWidgetResizable(True)
        self.progreso_scroll.setStyleSheet("border:none;")
        self.progreso_container = QWidget()
        self.progreso_layout = QVBoxLayout(self.progreso_container)
        self.progreso_layout.setAlignment(Qt.AlignTop)
        self.progreso_layout.setSpacing(8)
        self.progreso_scroll.setWidget(self.progreso_container)
        rl.addWidget(self.progreso_scroll, 2)

        # Ranking
        lbl_rank = QLabel("Ranking de Fidelización")
        lbl_rank.setObjectName("SectionTitle")
        rl.addWidget(lbl_rank)

        from PyQt5.QtWidgets import QHeaderView as _QHV, QAbstractItemView as _QAI
        self.tbl_ranking = AppTable(
            headers=["Cliente", "Tel.", "Premios", "Progreso total"],
            selection_mode=_QAI.NoSelection)
        self.tbl_ranking.setMaximumHeight(200)
        self.tbl_ranking.horizontalHeader().setSectionResizeMode(0, _QHV.Stretch)
        self.tbl_ranking.horizontalHeader().setSectionResizeMode(1, _QHV.ResizeToContents)
        self.tbl_ranking.horizontalHeader().setSectionResizeMode(2, _QHV.ResizeToContents)
        self.tbl_ranking.horizontalHeader().setSectionResizeMode(3, _QHV.ResizeToContents)
        rl.addWidget(self.tbl_ranking, 1)

        splitter.addWidget(right)
        splitter.setSizes([420, 480])
        layout.addWidget(splitter)

    # ── Carga de datos ─────────────────────────────────────────────
    def refresh(self):
        self._load_promociones()
        self._load_clientes_combo()
        self._load_ranking()

    def _load_promociones(self):
        self._clear(self.promo_layout)
        promos = get_promociones()
        if not promos:
            lbl = QLabel("No hay promociones creadas.\nHaz clic en '+ Nueva Promoción' para comenzar.")
            lbl.setStyleSheet("color:#7F8C8D; padding:20px; text-align:center;")
            lbl.setAlignment(Qt.AlignCenter)
            self.promo_layout.addWidget(lbl)
            return
        for p in promos:
            self.promo_layout.addWidget(self._promo_card(p))

    def _promo_card(self, p):
        id_p, nombre, desc, tipo, meta, premio, activa, f_ini, f_fin = p
        card = QFrame()
        inactive_style = " opacity: 0.7;" if not activa else ""
        card.setStyleSheet("background:white; border-radius:10px;" + inactive_style)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(6)

        top = QHBoxLayout()
        lbl_name = QLabel(nombre)
        lbl_name.setStyleSheet(f"font-weight:bold; font-size:14px; color:{PRIMARY};")
        badge_color = SUCCESS if activa else "#BDC3C7"
        badge = QLabel("Activa" if activa else "Inactiva")
        badge.setStyleSheet(
            f"background:{badge_color}; color:white; border-radius:10px; "
            "padding:2px 10px; font-size:11px; font-weight:bold;")
        top.addWidget(lbl_name)
        top.addStretch()
        top.addWidget(badge)
        cl.addLayout(top)

        tipo_lbl = "visitas" if tipo == "visitas" else "en compras ($)"
        cl.addWidget(QLabel(f"Meta: {meta} {tipo_lbl}   |   Premio: {premio}"))
        if desc:
            lbl_d = QLabel(desc)
            lbl_d.setStyleSheet("color:#7F8C8D; font-size:11px;")
            lbl_d.setWordWrap(True)
            cl.addWidget(lbl_d)
        if f_ini or f_fin:
            cl.addWidget(QLabel(
                f"Vigencia: {f_ini or '—'} → {f_fin or 'Sin fecha límite'}"))

        btns = QHBoxLayout()
        btns.addStretch()
        btn_edit = QPushButton("Editar")
        btn_edit.setStyleSheet(
            f"background:{ACCENT}; color:white; border-radius:6px; padding:5px 14px; font-size:12px;")
        btn_edit.clicked.connect(lambda _, pid=id_p: self._editar_promo(pid))
        btn_del = QPushButton("Eliminar")
        btn_del.setStyleSheet(
            f"background:#FDEDEC; color:{DANGER}; border:1px solid {DANGER}; "
            "border-radius:6px; padding:5px 14px; font-size:12px;")
        btn_del.clicked.connect(lambda _, pid=id_p: self._eliminar_promo(pid))
        btns.addWidget(btn_edit)
        btns.addWidget(btn_del)
        cl.addLayout(btns)
        return card

    def _load_clientes_combo(self):
        prev = self.cb_cliente.currentData()
        clients = get_clients("")
        self.cb_cliente.blockSignals(True)
        self.cb_cliente.clear()
        self.cb_cliente.addItem("— Selecciona un cliente —", None)
        for cl in clients:
            self.cb_cliente.addItem(f"{cl[1]}  ({cl[2] or 'sin tel.'})", cl[0])
        if prev is not None:
            idx = self.cb_cliente.findData(prev)
            if idx >= 0:
                self.cb_cliente.setCurrentIndex(idx)
        self.cb_cliente.blockSignals(False)
        self._load_progreso()

    def _load_progreso(self):
        self._clear(self.progreso_layout)
        id_cliente = self.cb_cliente.currentData()
        if not id_cliente:
            lbl = QLabel("Selecciona un cliente para ver su progreso.")
            lbl.setStyleSheet("color:#7F8C8D; padding:12px;")
            self.progreso_layout.addWidget(lbl)
            return

        progresos = get_progreso_cliente(id_cliente)
        if not progresos:
            lbl = QLabel("Sin promociones activas.")
            lbl.setStyleSheet("color:#7F8C8D; padding:12px;")
            self.progreso_layout.addWidget(lbl)
            return

        for pg in progresos:
            self.progreso_layout.addWidget(self._progreso_card(pg, id_cliente))

    def _progreso_card(self, pg, id_cliente):
        card = QFrame()
        card.setStyleSheet("background:white; border-radius:10px;")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 10, 14, 10)
        cl.setSpacing(6)

        top = QHBoxLayout()
        top.addWidget(QLabel(f"<b>{pg['nombre']}</b>"))
        top.addStretch()
        if pg['completado']:
            badge = QLabel("¡Premio listo!")
            badge.setStyleSheet(
                f"background:{SUCCESS}; color:white; border-radius:10px; "
                "padding:2px 10px; font-size:11px; font-weight:bold;")
            top.addWidget(badge)
        cl.addLayout(top)

        pct = min(100, int(pg['progreso'] / max(pg['meta'], 1) * 100))
        bar = QProgressBar()
        bar.setMaximum(100)
        bar.setValue(pct)
        bar.setTextVisible(True)
        bar.setFormat(f"{pg['progreso']} / {pg['meta']} ({pct}%)")
        chunk_color = SUCCESS if pg['completado'] else ACCENT
        bar.setStyleSheet(
            "QProgressBar { border:none; border-radius:6px; "
            "background:#EAECEE; height:16px; text-align:center; font-size:11px; }"
            "QProgressBar::chunk { background:" + chunk_color + "; border-radius:6px; }")
        cl.addWidget(bar)

        cl.addWidget(QLabel(
            f"Premio: <b>{pg['premio']}</b>  |  Tipo: {pg['tipo']}"))

        if pg['completado']:
            btn_reset = QPushButton("Marcar premio entregado (reiniciar)")
            btn_reset.setStyleSheet(
                f"background:{WARNING}; color:white; border-radius:6px; "
                "padding:5px 12px; font-size:12px;")
            btn_reset.clicked.connect(
                lambda _, idc=id_cliente, idp=pg['id_promo']: self._entregar_premio(idc, idp))
            cl.addWidget(btn_reset)
        return card

    def _load_ranking(self):
        rows = get_ranking_fidelizacion()
        self.tbl_ranking.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.tbl_ranking.setItem(i, 0, QTableWidgetItem(str(r[1])))
            self.tbl_ranking.setItem(i, 1, QTableWidgetItem(str(r[2] or '')))
            premio_item = QTableWidgetItem(str(r[5] or 0))
            premio_item.setForeground(QColor(SUCCESS))
            self.tbl_ranking.setItem(i, 2, premio_item)
            self.tbl_ranking.setItem(i, 3, QTableWidgetItem(str(r[4] or 0)))

    # ── Acciones ───────────────────────────────────────────────────
    def _nueva_promo(self):
        dlg = PromoModal(parent=self)
        if dlg.exec_():
            add_promocion(**dlg.get_data())
            self._load_promociones()

    def _editar_promo(self, id_promo):
        promos = {p[0]: p for p in get_promociones()}
        p = promos.get(id_promo)
        if not p:
            return
        dlg = PromoModal(parent=self, data=p)
        if dlg.exec_():
            data = dlg.get_data()
            update_promocion(id_promo, data['nombre'], data['descripcion'],
                             data['tipo'], data['meta'], data['premio'],
                             1, data['fecha_inicio'], data['fecha_fin'])
            self._load_promociones()

    def _eliminar_promo(self, id_promo):
        if QMessageBox.question(self, "Eliminar",
                "¿Eliminar esta promoción y todo su progreso?") == QMessageBox.Yes:
            delete_promocion(id_promo)
            self._load_promociones()
            self._load_progreso()
            self._load_ranking()

    def _entregar_premio(self, id_cliente, id_promo):
        if QMessageBox.question(self, "Entregar Premio",
                "¿Confirmas que entregaste el premio al cliente?\n"
                "El progreso se reiniciará.") == QMessageBox.Yes:
            reset_progreso_cliente(id_cliente, id_promo)
            self._load_progreso()
            self._load_ranking()

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

