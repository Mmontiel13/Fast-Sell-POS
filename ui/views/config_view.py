from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
                             QTableWidgetItem, QPushButton, QLineEdit, QFrame,
                             QMessageBox, QScrollArea, QAbstractItemView, QCheckBox, QFormLayout, QHeaderView)
from PyQt5.QtCore import Qt
from services.db_services import (get_users, delete_user, get_config, update_config,
                                   get_backup_info, backup_database, restore_database,
                                   export_app_data, import_app_data, get_app_size_info)
from ui.modals.add_user_modal import AddUserModal
from ui.modals.edit_user_modal import EditUserModal
from ui.components.icons import svg_icon, svg_pixmap, ICONS
from ui.signals import app_signals


class ConfigView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_users()
        self.load_configs()
        app_signals.data_updated.connect(self.refresh)

    def init_ui(self):
        # Scroll principal
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(24)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        header = QLabel("Configuración del Sistema")
        header.setObjectName("PageTitle")
        layout.addWidget(header)

        # ── SECCIÓN NEGOCIO ──────────────────────────────────────────
        layout.addWidget(self._section_label("Perfil del Negocio", icon_key="store"))
        biz_frame = self._card()
        biz_layout = QVBoxLayout(biz_frame)

        row_nombre = QHBoxLayout()
        row_nombre.addWidget(QLabel("Nombre del negocio:"))
        self.txt_nombre_negocio = QLineEdit()
        self.txt_nombre_negocio.setPlaceholderText("Ej: Mi Cafetería")
        row_nombre.addWidget(self.txt_nombre_negocio)
        biz_layout.addLayout(row_nombre)

        row_etiqueta = QHBoxLayout()
        row_etiqueta.addWidget(QLabel("Etiqueta de variante:"))
        self.txt_etiqueta = QLineEdit()
        self.txt_etiqueta.setPlaceholderText("Ej: Talla, Tamaño, Sabor, Color")
        hint = QLabel("(Define cómo se llaman las opciones de tu producto)")
        hint.setStyleSheet("color: #7F8C8D; font-size: 11px;")
        row_etiqueta.addWidget(self.txt_etiqueta)
        biz_layout.addLayout(row_etiqueta)
        biz_layout.addWidget(hint)

        self.chk_fidelizacion = QCheckBox("Activar módulo de Fidelización de clientes")
        self.chk_fidelizacion.setStyleSheet("font-size:13px;")
        biz_layout.addWidget(self.chk_fidelizacion)

        # Modo de control de stock: estandar | sin_stock | hibrido
        lbl_modo_stock = QLabel("Control de inventario")
        lbl_modo_stock.setStyleSheet("font-size:13px; font-weight:bold; color:#1B263B; margin-top:8px;")
        biz_layout.addWidget(lbl_modo_stock)

        from PyQt5.QtWidgets import QRadioButton, QButtonGroup
        self.rb_modo_estandar = QRadioButton("Estándar — todos los productos controlan stock")
        self.rb_modo_sin_stock = QRadioButton("Sin stock — producción bajo pedido (ninguno controla stock)")
        self.rb_modo_hibrido = QRadioButton("Híbrido — configurar el control de stock por producto")
        for rb in (self.rb_modo_estandar, self.rb_modo_sin_stock, self.rb_modo_hibrido):
            rb.setStyleSheet("font-size:13px;")
            biz_layout.addWidget(rb)
        self.grp_modo_stock = QButtonGroup(self)
        self.grp_modo_stock.addButton(self.rb_modo_estandar)
        self.grp_modo_stock.addButton(self.rb_modo_sin_stock)
        self.grp_modo_stock.addButton(self.rb_modo_hibrido)

        btn_save_biz = QPushButton("Guardar Perfil")
        btn_save_biz.setObjectName("BtnPrimary")
        btn_save_biz.clicked.connect(self.save_biz_config)
        biz_layout.addWidget(btn_save_biz, alignment=Qt.AlignRight)
        layout.addWidget(biz_frame)

        # ── SECCIÓN CATÁLOGO ─────────────────────────────────────────
        layout.addWidget(self._section_label("Configuraciones de Catálogo", icon_key="package"))
        cat_frame = self._card()
        cat_layout = QVBoxLayout(cat_frame)

        # Tipos de productos
        row_tipos = QHBoxLayout()
        row_tipos.addWidget(QLabel("Tipos de productos (separados por coma):"))
        self.tipos_input = QLineEdit()
        self.tipos_input.setPlaceholderText("Ej: General, Bebidas, Ropa...")
        row_tipos.addWidget(self.tipos_input)
        cat_layout.addLayout(row_tipos)

        sep = QLabel("─" * 50)
        sep.setStyleSheet("color: #BDC3C7; margin: 4px 0;")
        cat_layout.addWidget(sep)
        lbl_cats = QLabel("Categorías adicionales por producto (opcionales)")
        lbl_cats.setStyleSheet("font-weight: bold; color: #415A77; font-size: 13px;")
        cat_layout.addWidget(lbl_cats)
        hint = QLabel("Actívalas si tus productos necesitan clasificación extra "
                      "(ej: Escuela, Nivel, Origen, Campus...)")
        hint.setStyleSheet("color: #7F8C8D; font-size: 11px;")
        hint.setWordWrap(True)
        cat_layout.addWidget(hint)

        # Categoría 1
        self.chk_cat1 = QCheckBox("Activar Categoria 1")
        self.chk_cat1.toggled.connect(lambda checked: self.cat1_frame.setVisible(checked))
        cat_layout.addWidget(self.chk_cat1)

        self.cat1_frame = QFrame()
        self.cat1_frame.setStyleSheet("background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8; padding:4px;")
        cat1_form = QFormLayout(self.cat1_frame)
        cat1_form.setSpacing(8)
        self.txt_etiqueta_cat1 = QLineEdit()
        self.txt_etiqueta_cat1.setPlaceholderText("Ej: Escuela, Campus, Origen, Cliente...")
        self.txt_valores_cat1 = QLineEdit()
        self.txt_valores_cat1.setPlaceholderText("Valores separados por coma (vacío = campo libre)")
        cat1_form.addRow("Nombre del campo:", self.txt_etiqueta_cat1)
        cat1_form.addRow("Valores posibles:", self.txt_valores_cat1)
        cat_layout.addWidget(self.cat1_frame)

        # Categoría 2
        self.chk_cat2 = QCheckBox("Activar Categoría 2")
        self.chk_cat2.toggled.connect(lambda checked: self.cat2_frame.setVisible(checked))
        cat_layout.addWidget(self.chk_cat2)

        self.cat2_frame = QFrame()
        self.cat2_frame.setStyleSheet("background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8; padding:4px;")
        cat2_form = QFormLayout(self.cat2_frame)
        cat2_form.setSpacing(8)
        self.txt_etiqueta_cat2 = QLineEdit()
        self.txt_etiqueta_cat2.setPlaceholderText("Ej: Nivel, Grado, Talla base, Región...")
        self.txt_valores_cat2 = QLineEdit()
        self.txt_valores_cat2.setPlaceholderText("Valores separados por coma (vacío = campo libre)")
        cat2_form.addRow("Nombre del campo:", self.txt_etiqueta_cat2)
        cat2_form.addRow("Valores posibles:", self.txt_valores_cat2)
        cat_layout.addWidget(self.cat2_frame)

        btn_save_cat = QPushButton("Guardar Catálogo")
        btn_save_cat.setObjectName("BtnPrimary")
        btn_save_cat.clicked.connect(self.save_catalog_config)
        cat_layout.addWidget(btn_save_cat, alignment=Qt.AlignRight)
        layout.addWidget(cat_frame)

        # ── SECCIÓN USUARIOS ─────────────────────────────────────────
        layout.addWidget(self._section_label("Gestión de Usuarios", icon_key="users"))
        user_frame = self._card()
        user_layout = QVBoxLayout(user_frame)

        user_controls = QHBoxLayout()
        self.user_search = QLineEdit()
        self.user_search.setPlaceholderText("Buscar usuario...")
        self.user_search.textChanged.connect(self.load_users)
        btn_add_user = QPushButton("Agregar Usuario")
        btn_add_user.setObjectName("BtnPrimary")
        btn_add_user.clicked.connect(self.add_user)
        user_controls.addWidget(self.user_search)
        user_controls.addWidget(btn_add_user)
        user_layout.addLayout(user_controls)

        self.users_table = QTableWidget()
        self.users_table.setColumnCount(4)
        self.users_table.setHorizontalHeaderLabels(["ID", "Usuario", "Rol", "Estado"])
        self.users_table.setAlternatingRowColors(True)
        self.users_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.users_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.users_table.setMinimumHeight(160)
        self.users_table.setMaximumHeight(220)
        # Columnas: ID fijo, resto se expanden
        self.users_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setStretchLastSection(False)
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.setShowGrid(False)
        self.users_table.setStyleSheet("""
            QTableWidget {
                border-radius: 10px; border: 1px solid #E0E4E8;
                gridline-color: transparent;
            }
            QHeaderView::section {
                background-color: #F5F7FA; padding: 8px;
                border: none; font-weight: bold; color: #415A77;
                text-align: center;
            }
            QTableWidget::item { padding: 6px 10px; text-align: center; }
            QTableWidget::item:selected { background-color: #1B263B; color: white; }
        """)
        user_layout.addWidget(self.users_table)

        user_actions = QHBoxLayout()
        btn_edit = QPushButton("Editar Usuario")
        btn_edit.setObjectName("BtnPrimary")
        btn_edit.clicked.connect(self.edit_user)
        btn_del = QPushButton("Eliminar Usuario")
        btn_del.setStyleSheet("background-color: #E74C3C; color: white; border-radius: 8px; padding: 8px 16px;")
        btn_del.clicked.connect(self.delete_user)
        user_actions.addWidget(btn_edit)
        user_actions.addWidget(btn_del)
        user_actions.addStretch()
        user_layout.addLayout(user_actions)
        layout.addWidget(user_frame)

        

        # ── SECCIÓN DATOS ─────────────────────────────────────────────────────
        layout.addWidget(self._section_label("Copias de Seguridad y Exportación", icon_key="save"))
        data_frame = self._card()
        data_layout = QVBoxLayout(data_frame)

        self.lbl_ultimo_backup = QLabel("Último backup: —")
        self.lbl_ultima_export = QLabel("Última exportación: —")
        self.lbl_ultimo_backup.setStyleSheet("color:#7F8C8D; font-size:12px;")
        self.lbl_ultima_export.setStyleSheet("color:#7F8C8D; font-size:12px;")
        data_layout.addWidget(self.lbl_ultimo_backup)
        data_layout.addWidget(self.lbl_ultima_export)

        btn_row1 = QHBoxLayout()
        btn_backup = QPushButton(" Hacer Backup de BD")
        btn_backup.setIcon(svg_icon(ICONS["save"], color="#FFFFFF", size=15))
        btn_backup.setObjectName("BtnAccent")
        btn_backup.clicked.connect(self._hacer_backup)
        btn_restore = QPushButton(" Restaurar BD")
        btn_restore.setIcon(svg_icon(ICONS["restore"], color="#1B263B", size=15))
        btn_restore.setStyleSheet("background:#F5F7FA; color:#1B263B; border-radius:8px;"
                                   " padding:8px 14px; border:1px solid #DCDFE6; font-weight:bold;")
        btn_restore.clicked.connect(self._restaurar_backup)
        btn_row1.addWidget(btn_backup)
        btn_row1.addWidget(btn_restore)
        btn_row1.addStretch()
        data_layout.addLayout(btn_row1)

        sep_data = QLabel("─" * 50)
        sep_data.setStyleSheet("color:#BDC3C7;")
        data_layout.addWidget(sep_data)

        lbl_exp = QLabel("Exportar / Importar (BD + imágenes)")
        lbl_exp.setStyleSheet("font-size:13px; font-weight:bold; color:#1B263B;")
        lbl_exp_hint = QLabel("Usa esto para mover la app a otro dispositivo.")
        lbl_exp_hint.setStyleSheet("color:#7F8C8D; font-size:11px;")
        data_layout.addWidget(lbl_exp)
        data_layout.addWidget(lbl_exp_hint)

        btn_row2 = QHBoxLayout()
        btn_export = QPushButton(" Exportar Datos")
        btn_export.setIcon(svg_icon(ICONS["download"], color="#FFFFFF", size=15))
        btn_export.setObjectName("BtnPrimary")
        btn_export.clicked.connect(self._exportar_datos)
        btn_import = QPushButton(" Importar Datos")
        btn_import.setIcon(svg_icon(ICONS["upload"], color="#1B263B", size=15))
        btn_import.setStyleSheet("background:#F5F7FA; color:#1B263B; border-radius:8px;"
                                  " padding:8px 14px; border:1px solid #DCDFE6; font-weight:bold;")
        btn_import.clicked.connect(self._importar_datos)
        btn_row2.addWidget(btn_export)
        btn_row2.addWidget(btn_import)
        btn_row2.addStretch()
        data_layout.addLayout(btn_row2)
        layout.addWidget(data_frame)

        # ── SECCIÓN ESPACIO ──────────────────────────────────────────────────────
        layout.addWidget(self._section_label("Espacio Utilizado", icon_key="chart"))
        size_frame = self._card()
        size_layout = QVBoxLayout(size_frame)
        self.lbl_size_db    = QLabel("Base de datos: —")
        self.lbl_size_img   = QLabel("Imágenes de productos: —")
        self.lbl_size_otros = QLabel("Otros recursos (logos, iconos): —")
        self.lbl_size_tot   = QLabel("Total: —")
        for lbl in [self.lbl_size_db, self.lbl_size_img, self.lbl_size_otros, self.lbl_size_tot]:
            lbl.setStyleSheet("font-size:13px; color:#415A77;")
            size_layout.addWidget(lbl)
        self.lbl_size_tot.setStyleSheet("font-size:14px; font-weight:bold; color:#1B263B;")
        btn_refresh_size = QPushButton("Actualizar")
        btn_refresh_size.setStyleSheet(
            "background:#F5F7FA; color:#1B263B; border-radius:8px;"
            " padding:6px 14px; border:1px solid #DCDFE6;")
        btn_refresh_size.clicked.connect(self._load_size)
        size_layout.addWidget(btn_refresh_size, alignment=Qt.AlignLeft)
        layout.addWidget(size_frame)

        layout.addStretch()

        # ── SECCIÓN SOPORTE ──────────────────────────────────────────────
        layout.addWidget(self._section_label("Apoyar el Proyecto", icon_key="heart"))
        support_frame = self._card()
        s_layout = QVBoxLayout(support_frame)

        import os as _os
        from PyQt5.QtGui import QPixmap as _QPixmap
        from PyQt5.QtWidgets import QHBoxLayout as _QHL

        kofi_row = _QHL()
        kofi_row.setSpacing(16)

        
        kofi_text = QVBoxLayout()
        lbl_k1 = QLabel("Fast Sale es un proyecto gratuito.")
        lbl_k1.setStyleSheet("font-size:13px; color:#1B263B; font-weight:bold;")
        lbl_k2 = QLabel(
            "Si te ha sido útil, considera apoyar su desarrollo con un café "
            "en Ko-fi. ¡Cada contribución ayuda a mantener el proyecto vivo!")
        lbl_k2.setWordWrap(True)
        lbl_k2.setStyleSheet("font-size:12px; color:#7F8C8D;")
        kofi_text.addWidget(lbl_k1)
        kofi_text.addWidget(lbl_k2)
        kofi_row.addLayout(kofi_text, 1)
        s_layout.addLayout(kofi_row)

        btn_kofi = QPushButton("  Apoyar en Ko-fi")
        btn_kofi.setIcon(svg_icon(ICONS["heart"], color="#FFFFFF", size=15))
        btn_kofi.setStyleSheet(
            "background:#FF5E5B; color:white; border-radius:10px; "
            "padding:10px 24px; font-size:14px; font-weight:bold;")
        btn_kofi.setCursor(Qt.PointingHandCursor)
        btn_kofi.clicked.connect(self._open_kofi)
        s_layout.addWidget(btn_kofi, alignment=Qt.AlignLeft)
        layout.addWidget(support_frame)

    def _section_label(self, text, icon_key=None):
        """Crea un encabezado de sección con icono SVG (sin emojis) + texto."""
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        if icon_key and icon_key in ICONS:
            icon_lbl = QLabel()
            icon_lbl.setPixmap(svg_pixmap(ICONS[icon_key], color="#1B263B", size=18))
            row.addWidget(icon_lbl)
        text_lbl = QLabel(text)
        text_lbl.setObjectName("SectionTitle")
        row.addWidget(text_lbl)
        row.addStretch()
        return container

    def _card(self):
        frame = QFrame()
        frame.setObjectName("CardFrame")
        frame.setStyleSheet("QFrame#CardFrame { background: white; border-radius: 12px; border: 1px solid #E0E4E8; padding: 16px; }")
        return frame

    def _load_backup_info(self):
        info = get_backup_info()
        self.lbl_ultimo_backup.setText(f"Último backup: {info['ultimo_backup']}")
        self.lbl_ultima_export.setText(f"Última exportación: {info['ultima_exportacion']}")

    def _load_size(self):
        info = get_app_size_info()
        self.lbl_size_db.setText(f"Base de datos: {info['db']}")
        self.lbl_size_img.setText(f"Imágenes de productos: {info['imagenes']}")
        self.lbl_size_otros.setText(f"Otros recursos (logos, iconos): {info['otros']}")
        self.lbl_size_tot.setText(f"Total: {info['total']}")

    def _hacer_backup(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar Backup", "fast_sale_backup.db", "SQLite DB (*.db)")
        if path:
            if backup_database(path):
                QMessageBox.information(self, "Backup", f"Backup guardado en:\n{path}")
                self._load_backup_info()
            else:
                QMessageBox.critical(self, "Error", "No se pudo crear el backup.")

    def _restaurar_backup(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir Backup", "", "SQLite DB (*.db)")
        if not path:
            return
        confirm = QMessageBox.question(
            self, "Restaurar",
            "¿Restaurar la BD desde este backup?\n"
            "Se reemplazarán TODOS los datos actuales.\n"
            "La app se cerrará para aplicar los cambios.",
            QMessageBox.Yes | QMessageBox.Cancel)
        if confirm == QMessageBox.Yes:
            if restore_database(path):
                QMessageBox.information(
                    self, "Listo",
                    "BD restaurada. Reinicia la aplicación para ver los cambios.")
            else:
                QMessageBox.critical(self, "Error", "No se pudo restaurar el backup.")

    def _exportar_datos(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Datos", "fast_sale_export.zip", "ZIP (*.zip)")
        if path:
            if export_app_data(path):
                QMessageBox.information(
                    self, "Exportado",
                    f"Datos exportados en:\n{path}\n\n"
                    "Usa este archivo para importar en otro dispositivo.")
                self._load_backup_info()
            else:
                QMessageBox.critical(self, "Error", "No se pudo exportar.")

    def _importar_datos(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, "Importar Datos", "", "ZIP (*.zip)")
        if not path:
            return
        confirm = QMessageBox.question(
            self, "Importar",
            "¿Importar datos desde este archivo?\n"
            "Se reemplazarán TODOS los datos actuales.",
            QMessageBox.Yes | QMessageBox.Cancel)
        if confirm == QMessageBox.Yes:
            ok, msg = import_app_data(path)
            if ok:
                QMessageBox.information(self, "Importado", msg)
            else:
                QMessageBox.critical(self, "Error", msg)

    def _open_kofi(self):
        import webbrowser
        webbrowser.open("https://ko-fi.com/xheliodev")

    def refresh(self):
        self.load_users()
        self.load_configs()
        self._load_backup_info()
        self._load_size()

    # ── NEGOCIO ──────────────────────────────────────────────────────
    def load_configs(self):
        self.txt_nombre_negocio.setText(get_config('nombre_negocio') or '')
        self.txt_etiqueta.setText(get_config('etiqueta_variante') or 'Talla')
        self.chk_fidelizacion.setChecked(get_config('usa_fidelizacion') == '1')
        modo_stock = get_config('modo_stock') or 'estandar'
        if modo_stock == 'sin_stock':
            self.rb_modo_sin_stock.setChecked(True)
        elif modo_stock == 'hibrido':
            self.rb_modo_hibrido.setChecked(True)
        else:
            self.rb_modo_estandar.setChecked(True)
        self.tipos_input.setText(get_config('tipos_productos') or '')
        # Categorías
        usa1 = get_config('usa_cat1') == '1'
        usa2 = get_config('usa_cat2') == '1'
        self.chk_cat1.setChecked(usa1)
        self.cat1_frame.setVisible(usa1)
        self.txt_etiqueta_cat1.setText(get_config('etiqueta_cat1') or '')
        self.txt_valores_cat1.setText(get_config('valores_cat1') or '')
        self.chk_cat2.setChecked(usa2)
        self.cat2_frame.setVisible(usa2)
        self.txt_etiqueta_cat2.setText(get_config('etiqueta_cat2') or '')
        self.txt_valores_cat2.setText(get_config('valores_cat2') or '')

    def save_biz_config(self):
        nombre = self.txt_nombre_negocio.text().strip()
        etiqueta = self.txt_etiqueta.text().strip()
        if nombre:
            update_config('nombre_negocio', nombre)
        if etiqueta:
            update_config('etiqueta_variante', etiqueta)
        update_config('usa_fidelizacion', '1' if self.chk_fidelizacion.isChecked() else '0')
        if self.rb_modo_sin_stock.isChecked():
            update_config('modo_stock', 'sin_stock')
        elif self.rb_modo_hibrido.isChecked():
            update_config('modo_stock', 'hibrido')
        else:
            update_config('modo_stock', 'estandar')
        QMessageBox.information(self, "Guardado", "Perfil del negocio actualizado.\nReinicia la app para aplicar todos los cambios.")
        app_signals.data_updated.emit()

    def save_catalog_config(self):
        tipos = self.tipos_input.text().strip()
        if tipos:
            update_config('tipos_productos', tipos)
        # cat1
        usa1 = self.chk_cat1.isChecked()
        update_config('usa_cat1', '1' if usa1 else '0')
        update_config('etiqueta_cat1', self.txt_etiqueta_cat1.text().strip() or 'Categoría 1')
        update_config('valores_cat1', self.txt_valores_cat1.text().strip())
        # cat2
        usa2 = self.chk_cat2.isChecked()
        update_config('usa_cat2', '1' if usa2 else '0')
        update_config('etiqueta_cat2', self.txt_etiqueta_cat2.text().strip() or 'Categoría 2')
        update_config('valores_cat2', self.txt_valores_cat2.text().strip())
        QMessageBox.information(self, "Guardado", "Configuraciones de catálogo guardadas.")
        app_signals.data_updated.emit()

    # ── USUARIOS ─────────────────────────────────────────────────────
    def load_users(self):
        search = self.user_search.text().strip() if hasattr(self, 'user_search') else ""
        users = get_users(search)
        self.users_table.setRowCount(len(users))
        for row, user in enumerate(users):
            for col, value in enumerate(user):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
                self.users_table.setItem(row, col, item)

    def add_user(self):
        modal = AddUserModal(self)
        if modal.exec_():
            app_signals.data_updated.emit()

    def edit_user(self):
        row = self.users_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Sin selección", "Selecciona un usuario para editar.")
            return
        user_id = int(self.users_table.item(row, 0).text())
        username = self.users_table.item(row, 1).text()
        role = self.users_table.item(row, 2).text()
        status = self.users_table.item(row, 3).text()
        modal = EditUserModal(self, user=(user_id, username, "", role, status))
        if modal.exec_():
            app_signals.data_updated.emit()

    def delete_user(self):
        row = self.users_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Sin selección", "Selecciona un usuario para eliminar.")
            return
        user_id = int(self.users_table.item(row, 0).text())
        confirm = QMessageBox.question(self, "Eliminar Usuario", "¿Deseas eliminar este usuario?")
        if confirm == QMessageBox.Yes:
            delete_user(user_id)
            app_signals.data_updated.emit()

    # ── LICENCIA ─────────────────────────────────────────────────────

