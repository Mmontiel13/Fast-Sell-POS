"""
Pantalla de configuración inicial. Se muestra la primera vez que se abre la app.
Se marca como completada en Configuraciones con clave 'setup_completado' = '1'.
"""
import os
import sys
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QWidget, QStackedWidget, QFrame,
    QCheckBox, QMessageBox
)
from PyQt5.QtCore import Qt
from services.db_services import get_config, update_config


def resource_path(relative_path: str) -> str:
    """Resuelve ruta de recursos para desarrollo y PyInstaller (onefile/onedir)."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS  # PyInstaller onefile
    elif getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)  # PyInstaller onedir
    else:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative_path)


STEPS = ["Bienvenida", "Tu Negocio", "Catálogo", "Variantes", "Extras", "Listo"]


class SetupWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración Inicial — Fast Sale")
        self.setFixedSize(800, 700)
        self.setStyleSheet("QDialog { background-color: #F5F7FA; }")
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
        self.setWindowModality(Qt.ApplicationModal)
        self.current_step = 0
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header con pasos
        self.header = QWidget()
        self.header.setStyleSheet("background-color: #1B263B;")
        self.header.setFixedHeight(64)
        h_layout = QHBoxLayout(self.header)
        h_layout.setContentsMargins(24, 0, 24, 0)
        self.lbl_step_title = QLabel("Paso 1 de 5")
        self.lbl_step_title.setStyleSheet("color: #8EADCE; font-size: 13px;")
        self.lbl_step_name = QLabel(STEPS[0])
        self.lbl_step_name.setStyleSheet("color: white; font-size: 18px; font-weight: bold;")
        h_layout.addWidget(self.lbl_step_name)
        h_layout.addStretch()
        h_layout.addWidget(self.lbl_step_title)
        layout.addWidget(self.header)

        # Contenido por paso
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: #F5F7FA;")
        self.stack.addWidget(self._step_bienvenida())
        self.stack.addWidget(self._step_negocio())
        self.stack.addWidget(self._step_catalogo())
        self.stack.addWidget(self._step_variantes())
        self.stack.addWidget(self._step_extras())
        self.stack.addWidget(self._step_listo())
        layout.addWidget(self.stack, 1)

        # Footer navegación
        footer = QWidget()
        footer.setStyleSheet("background: white; border-top: 1px solid #E0E4E8;")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(24, 14, 24, 14)
        self.btn_back = QPushButton("← Anterior")
        self.btn_back.setStyleSheet("background: #BDC3C7; border-radius:8px; padding:8px 20px;")
        self.btn_back.clicked.connect(self.go_back)
        self.btn_back.setVisible(False)
        self.btn_next = QPushButton("Siguiente →")
        self.btn_next.setStyleSheet("background-color: #1B263B; color: #FFFFFF; border-radius:8px; padding:8px 16px;")
        self.btn_next.clicked.connect(self.go_next)
        f_layout.addWidget(self.btn_back)
        f_layout.addStretch()
        f_layout.addWidget(self.btn_next)
        layout.addWidget(footer)


    def _importar_datos_wizard(self):
        from PyQt5.QtWidgets import QFileDialog, QMessageBox
        from services.db_services import import_app_data
        path, _ = QFileDialog.getOpenFileName(
            self, "Importar Datos", "", "ZIP Fast Sale (*.zip)")
        if not path:
            return
        ok, msg = import_app_data(path)
        if ok:
            QMessageBox.information(
                self, "Importado",
                f"{msg}\n\nEl wizard se cerrará y la app se reiniciará.")
            # Marcar setup como completado y cerrar wizard
            from services.db_services import update_config
            update_config("setup_completado", "1")
            self.closeEvent = lambda e: e.accept()  # permitir cierre
            self.accept()
        else:
            QMessageBox.critical(self, "Error al importar", msg)

    def closeEvent(self, event):
        """Impedir cerrar el wizard sin completarlo."""
        event.ignore()

    # ── PASOS ─────────────────────────────────────────────────────────
    def _step_bienvenida(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 40, 40, 40)
        l.setSpacing(16)
        # Logo
        logo_path = resource_path(os.path.join('assets', 'logo.png'))
        emoji = QLabel()
        from PyQt5.QtGui import QPixmap
        pix = QPixmap(logo_path)
        if not pix.isNull():
            emoji.setPixmap(pix.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            emoji.setText("Fast Sale")
            emoji.setStyleSheet("font-size: 28px; font-weight: bold; color: #1B263B;")
        emoji.setAlignment(Qt.AlignCenter)
        title = QLabel("¡Bienvenido a Fast Sale!")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #1B263B;")
        title.setAlignment(Qt.AlignCenter)
        desc = QLabel(
            "Este asistente te ayudará a configurar tu sistema en menos de 2 minutos.\n\n"
            "Podrás personalizar el nombre de tu negocio, definir las categorías de\n"
            "productos y adaptar el sistema para tu tipo de negocio."
        )
        desc.setStyleSheet("font-size: 14px; color: #7F8C8D; line-height: 1.6;")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        # Botón para usuarios existentes que quieren importar
        sep_import = QFrame()
        sep_import.setFrameShape(QFrame.HLine)
        sep_import.setStyleSheet("color:#E0E4E8;")
        lbl_existing = QLabel("¿Ya eres usuario de Fast Sale?")
        lbl_existing.setAlignment(Qt.AlignCenter)
        lbl_existing.setStyleSheet("color:#7F8C8D; font-size:12px; border:none;")
        btn_importar = QPushButton("📥  Importar datos desde otro dispositivo")
        btn_importar.setStyleSheet(
            "background:#F5F7FA; color:#1B263B; border-radius:10px;"
            " padding:10px 20px; border:1px solid #DCDFE6; font-size:13px; font-weight:bold;")
        btn_importar.clicked.connect(self._importar_datos_wizard)

        l.addStretch()
        l.addWidget(emoji)
        l.addWidget(title)
        l.addWidget(desc)
        l.addSpacing(16)
        l.addWidget(sep_import)
        l.addWidget(lbl_existing)
        l.addWidget(btn_importar)
        l.addStretch()
        return w

    def _step_negocio(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 32, 40, 32)
        l.setSpacing(16)
        l.addWidget(self._card_title("🏪 ¿Cómo se llama tu negocio?"))
        self.txt_nombre = QLineEdit()
        self.txt_nombre.setPlaceholderText("Ej: Mi Cafetería, Uniformes García, Papelería Central...")
        self.txt_nombre.setStyleSheet("padding: 10px; border:1px solid #DCDFE6; border-radius:8px; font-size:14px;")
        l.addWidget(self.txt_nombre)

        l.addWidget(self._card_title("📋 ¿Qué tipo de negocio es?"))
        self.cb_rubro = QComboBox()
        self.cb_rubro.addItems([
            "Tienda de ropa / Uniformes",
            "Cafetería / Restaurante",
            "Papelería / Librería",
            "Farmacia / Salud",
            "Electrónica / Tecnología",
            "Otro (configuración manual)",
        ])
        self.cb_rubro.setStyleSheet("padding:8px; border:1px solid #DCDFE6; border-radius:8px; font-size:13px;")
        self.cb_rubro.currentTextChanged.connect(self._on_rubro_changed)
        # Hint about suggestions
        self.lbl_rubro_hint = QLabel("")
        self.lbl_rubro_hint.setStyleSheet("color: #27AE60; font-size: 12px; font-style: italic;")
        self.lbl_rubro_hint.setWordWrap(True)
        l.addWidget(self.cb_rubro)
        l.addWidget(self.lbl_rubro_hint)
        l.addStretch()
        return w


    # Sugerencias por rubro
    # Sugerencias por rubro.
    # cat1_activa / cat2_activa: si se activa la categoría extra.
    # etiqueta_cat1/2: nombre del campo (lo que era "Escuela", "Nivel", etc.).
    # valores_cat1/2: lista sugerida de valores (separados por coma).
    RUBRO_SUGERENCIAS = {
        "Tienda de ropa / Uniformes": {
            "tipos":         "General,Uniforme Escolar,Deportiva,Formal",
            "etiqueta":      "Talla",
            "cat1_activa":   True,
            "etiqueta_cat1": "Escuela",
            "valores_cat1":  "BUAP,UNAM,General",
            "cat2_activa":   True,
            "etiqueta_cat2": "Nivel",
            "valores_cat2":  "Kinder,Primaria,Secundaria,Bachillerato,General",
            "hint": "✔ Tipos de ropa, tallas estándar (S, M, L…) + campos Escuela y Nivel opcionales.",
        },
        "Cafetería / Restaurante": {
            "tipos":         "Bebidas Calientes,Bebidas Frías,Alimentos,Postres,Snacks",
            "etiqueta":      "Tamaño",
            "cat1_activa":   False,
            "etiqueta_cat1": "",
            "valores_cat1":  "",
            "cat2_activa":   False,
            "etiqueta_cat2": "",
            "valores_cat2":  "",
            "hint": "✔ Categorías de menú y tamaños (Chico, Mediano, Grande).",
        },
        "Papelería / Librería": {
            "tipos":         "Papelería,Libros,Arte,Escolar,Oficina",
            "etiqueta":      "Presentación",
            "cat1_activa":   False,
            "etiqueta_cat1": "",
            "valores_cat1":  "",
            "cat2_activa":   False,
            "etiqueta_cat2": "",
            "valores_cat2":  "",
            "hint": "✔ Categorías de papelería y presentaciones (paquete, unidad…).",
        },
        "Farmacia / Salud": {
            "tipos":         "Medicamentos,Vitaminas,Cuidado Personal,Bebés,General",
            "etiqueta":      "Presentación",
            "cat1_activa":   True,
            "etiqueta_cat1": "Laboratorio",
            "valores_cat1":  "",
            "cat2_activa":   False,
            "etiqueta_cat2": "",
            "valores_cat2":  "",
            "hint": "✔ Categorías de farmacia, presentaciones y campo Laboratorio opcional.",
        },
        "Electrónica / Tecnología": {
            "tipos":         "Smartphones,Accesorios,Cómputo,Audio,General",
            "etiqueta":      "Color",
            "cat1_activa":   True,
            "etiqueta_cat1": "Marca",
            "valores_cat1":  "Apple,Samsung,Xiaomi,General",
            "cat2_activa":   False,
            "etiqueta_cat2": "",
            "valores_cat2":  "",
            "hint": "✔ Categorías de tecnología, variantes por color y campo Marca.",
        },
        "Otro (configuración manual)": {
            "tipos":         "General",
            "etiqueta":      "Talla",
            "cat1_activa":   False,
            "etiqueta_cat1": "",
            "valores_cat1":  "",
            "cat2_activa":   False,
            "etiqueta_cat2": "",
            "valores_cat2":  "",
            "hint": "Configura manualmente las categorías en el siguiente paso.",
        },
    }

    def _on_rubro_changed(self, rubro):
        sug = self.RUBRO_SUGERENCIAS.get(rubro, self.RUBRO_SUGERENCIAS["Otro (configuración manual)"])
        self.lbl_rubro_hint.setText(sug["hint"])
        # Pre-fill catalog fields when navigating there
        self._rubro_sug = sug

    def _step_catalogo(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 28, 40, 28)
        l.setSpacing(10)

        l.addWidget(self._card_title("📦 Tipos de productos"))
        hint_tipos = QLabel("Separados por coma. Se precargan según tu rubro.")
        hint_tipos.setStyleSheet("color:#7F8C8D; font-size:11px;")
        hint_tipos.setWordWrap(True)
        self.txt_tipos = QLineEdit()
        self.txt_tipos.setPlaceholderText("General, Bebidas, Ropa...")
        self.txt_tipos.setStyleSheet("padding:10px; border:1px solid #DCDFE6; border-radius:8px;")
        l.addWidget(hint_tipos)
        l.addWidget(self.txt_tipos)

        l.addWidget(self._card_title("🏷 Categorías adicionales (opcionales)"))
        hint_cats = QLabel(
            "Activa hasta 2 categorías extra para clasificar tus productos "
            "(ej: por escuela, por marca, por región, por nivel…). "
            "Los valores son opcionales; si los dejas vacíos el campo será de texto libre.")
        hint_cats.setStyleSheet("color:#7F8C8D; font-size:11px;")
        hint_cats.setWordWrap(True)
        l.addWidget(hint_cats)

        # ── Categoría 1 ──────────────────────────────────────────────
        self.chk_cat1_wiz = QCheckBox("Activar Categoría 1")
        self.chk_cat1_wiz.setStyleSheet("font-size:13px; font-weight:bold;")
        l.addWidget(self.chk_cat1_wiz)

        from PyQt5.QtWidgets import QFrame, QFormLayout as FL
        self.cat1_wiz_frame = QFrame()
        self.cat1_wiz_frame.setStyleSheet(
            "background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8; padding:4px;")
        cat1_form = FL(self.cat1_wiz_frame)
        cat1_form.setSpacing(6)
        self.txt_cat1_label = QLineEdit()
        self.txt_cat1_label.setPlaceholderText("Nombre del campo (ej: Escuela, Marca, Región…)")
        self.txt_cat1_values = QLineEdit()
        self.txt_cat1_values.setPlaceholderText("Valores opcionales: BUAP,UNAM,General…")
        cat1_form.addRow("Nombre:", self.txt_cat1_label)
        cat1_form.addRow("Valores:", self.txt_cat1_values)
        self.cat1_wiz_frame.setVisible(False)
        self.chk_cat1_wiz.toggled.connect(self.cat1_wiz_frame.setVisible)
        l.addWidget(self.cat1_wiz_frame)

        # ── Categoría 2 ──────────────────────────────────────────────
        self.chk_cat2_wiz = QCheckBox("Activar Categoría 2")
        self.chk_cat2_wiz.setStyleSheet("font-size:13px; font-weight:bold;")
        l.addWidget(self.chk_cat2_wiz)

        self.cat2_wiz_frame = QFrame()
        self.cat2_wiz_frame.setStyleSheet(
            "background:#F8F9FA; border-radius:8px; border:1px solid #E0E4E8; padding:4px;")
        cat2_form = FL(self.cat2_wiz_frame)
        cat2_form.setSpacing(6)
        self.txt_cat2_label = QLineEdit()
        self.txt_cat2_label.setPlaceholderText("Nombre del campo (ej: Nivel, Grado, Talla base…)")
        self.txt_cat2_values = QLineEdit()
        self.txt_cat2_values.setPlaceholderText("Valores opcionales: Kinder,Primaria,Secundaria…")
        cat2_form.addRow("Nombre:", self.txt_cat2_label)
        cat2_form.addRow("Valores:", self.txt_cat2_values)
        self.cat2_wiz_frame.setVisible(False)
        self.chk_cat2_wiz.toggled.connect(self.cat2_wiz_frame.setVisible)
        l.addWidget(self.cat2_wiz_frame)

        l.addStretch()
        return w

    def _step_variantes(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 28, 40, 28)
        l.setSpacing(14)
        l.addWidget(self._card_title("🎨 ¿Cómo llamas a las opciones de tus productos?"))
        desc = QLabel(
            "Cada producto puede tener variaciones. Define cómo llamarlas "
            "según tu tipo de negocio:"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #7F8C8D; font-size: 13px;")
        l.addWidget(desc)

        self.cb_etiqueta = QComboBox()
        self.cb_etiqueta.addItems(["Talla", "Tamaño", "Sabor", "Color", "Presentación", "Otro..."])
        self.cb_etiqueta.setStyleSheet("padding:8px; border:1px solid #DCDFE6; border-radius:8px; font-size:13px;")
        self.cb_etiqueta.currentTextChanged.connect(self._on_etiqueta_changed)
        l.addWidget(self.cb_etiqueta)

        self.txt_etiqueta_custom = QLineEdit()
        self.txt_etiqueta_custom.setPlaceholderText("Escribe tu etiqueta personalizada...")
        self.txt_etiqueta_custom.setStyleSheet("padding:8px; border:1px solid #DCDFE6; border-radius:8px;")
        self.txt_etiqueta_custom.setVisible(False)
        l.addWidget(self.txt_etiqueta_custom)

        ejemplo = QLabel()
        ejemplo.setStyleSheet("background: #EBF5FB; border-radius: 8px; padding: 12px; font-size: 13px; color: #1B263B;")
        ejemplo.setWordWrap(True)
        self.lbl_ejemplo = ejemplo
        self._on_etiqueta_changed("Talla")
        l.addWidget(ejemplo)
        l.addStretch()
        return w


    def _step_extras(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 32, 40, 32)
        l.setSpacing(16)
        l.addWidget(self._card_title("🎁 Módulos Opcionales"))

        hint = QLabel(
            "Activa funcionalidades adicionales según las necesidades de tu negocio. "
            "Siempre puedes cambiarlas desde Configuración.")
        hint.setStyleSheet("color:#7F8C8D; font-size:12px;")
        hint.setWordWrap(True)
        l.addWidget(hint)

        # Fidelización
        fid_frame = QFrame()
        fid_frame.setStyleSheet(
            "QFrame { background:#F8F9FA; border-radius:10px; border:1px solid #E0E4E8; }")
        fid_layout = QVBoxLayout(fid_frame)
        fid_layout.setContentsMargins(16, 14, 16, 14)
        fid_layout.setSpacing(6)

        self.chk_fidelizacion_wiz = QCheckBox("Activar Fidelización de Clientes")
        self.chk_fidelizacion_wiz.setStyleSheet("")
        fid_desc = QLabel(
            "Crea promociones basadas en visitas o montos acumulados. "
            "Los clientes ganan premios y descuentos automáticamente.")
        fid_desc.setWordWrap(True)
        fid_desc.setStyleSheet("color:#7F8C8D; font-size:12px; border:none;")
        fid_layout.addWidget(self.chk_fidelizacion_wiz)
        fid_layout.addWidget(fid_desc)
        l.addWidget(fid_frame)

        # Control de inventario: estandar | sin_stock | hibrido
        stock_frame = QFrame()
        stock_frame.setStyleSheet(
            "QFrame { background:#F8F9FA; border-radius:10px; border:1px solid #E0E4E8; }"
            "QRadioButton { border:none; font-size:13px; }"
            "QLabel { border:none; }")
        stock_layout = QVBoxLayout(stock_frame)
        stock_layout.setContentsMargins(16, 14, 16, 14)
        stock_layout.setSpacing(6)

        lbl_stock_title = QLabel("Control de Inventario")
        lbl_stock_title.setStyleSheet("font-size:14px; font-weight:bold; border:none;")
        stock_layout.addWidget(lbl_stock_title)

        from PyQt5.QtWidgets import QRadioButton, QButtonGroup
        self.rb_modo_estandar_wiz = QRadioButton(
            "Estándar — todos los productos controlan stock")
        self.rb_modo_sin_stock_wiz = QRadioButton(
            "Sin stock — producción bajo pedido (ningún producto controla stock)")
        self.rb_modo_hibrido_wiz = QRadioButton(
            "Híbrido — configurar el control de stock por producto")
        self.rb_modo_estandar_wiz.setChecked(True)

        self.grp_modo_stock_wiz = QButtonGroup(self)
        for rb in (self.rb_modo_estandar_wiz, self.rb_modo_sin_stock_wiz, self.rb_modo_hibrido_wiz):
            self.grp_modo_stock_wiz.addButton(rb)
            stock_layout.addWidget(rb)

        stock_desc = QLabel(
            "Elige \"Sin stock\" si tu negocio trabaja bajo pedido o produce sus "
            "artículos al momento (ej: uniformes a medida, comida, servicios). "
            "Elige \"Híbrido\" si algunos productos sí necesitas controlarlos y otros no.")
        stock_desc.setWordWrap(True)
        stock_desc.setStyleSheet("color:#7F8C8D; font-size:12px; border:none;")
        stock_layout.addWidget(stock_desc)
        l.addWidget(stock_frame)
        l.addStretch()
        return w

    def _step_listo(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 40, 40, 40)
        l.setSpacing(16)
        emoji = QLabel("🎉")
        emoji.setStyleSheet("font-size: 48px;")
        emoji.setAlignment(Qt.AlignCenter)
        title = QLabel("¡Todo listo!")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #1B263B;")
        title.setAlignment(Qt.AlignCenter)
        self.lbl_resumen = QLabel("Cargando resumen...")
        self.lbl_resumen.setStyleSheet("font-size: 13px; color: #7F8C8D; background: white; "
                                        "border-radius: 10px; border: 1px solid #E0E4E8; padding: 16px;")
        self.lbl_resumen.setWordWrap(True)
        self.lbl_resumen.setAlignment(Qt.AlignLeft)
        l.addStretch()
        l.addWidget(emoji)
        l.addWidget(title)
        l.addWidget(self.lbl_resumen)
        l.addStretch()
        return w

    # ── NAVEGACIÓN ────────────────────────────────────────────────────
    def go_next(self):
        if self.current_step < len(STEPS) - 1:
            if not self._validate_step():
                return
            self.current_step += 1
            self.stack.setCurrentIndex(self.current_step)
            self._update_header()
            # Al llegar al paso de catálogo, precargar sugerencias del rubro
            if self.current_step == 2:
                self._prefill_catalog_from_rubro()
            if self.current_step == len(STEPS) - 1:
                self._prepare_last_step()
                self.btn_next.setText("Comenzar →")
        else:
            self._save_and_close()

    def go_back(self):
        if self.current_step > 0:
            self.current_step -= 1
            self.stack.setCurrentIndex(self.current_step)
            self._update_header()
            self.btn_next.setText("Siguiente →")

    def _update_header(self):
        self.lbl_step_name.setText(STEPS[self.current_step])
        self.lbl_step_title.setText(f"Paso {self.current_step + 1} de {len(STEPS)}")
        self.btn_back.setVisible(self.current_step > 0)

    def _validate_step(self):
        if self.current_step == 1:
            if not self.txt_nombre.text().strip():
                QMessageBox.warning(self, "Campo requerido", "Ingresa el nombre de tu negocio.")
                return False
        return True

    def _prepare_last_step(self):
        nombre = self.txt_nombre.text().strip()
        tipos = self.txt_tipos.text().strip() or "General"
        etiqueta = (self.txt_etiqueta_custom.text().strip()
                    if self.cb_etiqueta.currentText() == "Otro..."
                    else self.cb_etiqueta.currentText())
        cat1_txt = (f"Sí — {self.txt_cat1_label.text()} "
                    f"({self.txt_cat1_values.text() or 'campo libre'})"
                    if self.chk_cat1_wiz.isChecked() else "No")
        cat2_txt = (f"Sí — {self.txt_cat2_label.text()} "
                    f"({self.txt_cat2_values.text() or 'campo libre'})"
                    if self.chk_cat2_wiz.isChecked() else "No")
        fid_txt = "Activada" if (getattr(self, 'chk_fidelizacion_wiz', None)
                                     and self.chk_fidelizacion_wiz.isChecked()) else "No activada"
        self.lbl_resumen.setText(
            f"<b>Negocio:</b> {nombre}<br>"
            f"<b>Tipos de productos:</b> {tipos}<br>"
            f"<b>Variante:</b> {etiqueta}<br>"
            f"<b>Categoría 1:</b> {cat1_txt}<br>"
            f"<b>Categoría 2:</b> {cat2_txt}<br>"
            f"<b>Fidelización:</b> {fid_txt}<br>"
            f"<b>Control de inventario:</b> {self._modo_stock_label()}"
        )


    def _prefill_catalog_from_rubro(self):
        """Pre-rellena los campos de catálogo según el rubro elegido."""
        sug = getattr(self, '_rubro_sug', None)
        if sug is None:
            rubro = self.cb_rubro.currentText()
            sug = self.RUBRO_SUGERENCIAS.get(rubro, self.RUBRO_SUGERENCIAS["Otro (configuración manual)"])
        # Tipos — solo si vacío
        if not self.txt_tipos.text().strip():
            self.txt_tipos.setText(sug.get("tipos", "General"))
        # Ajustar etiqueta de variante en step 3
        etiqueta_idx = self.cb_etiqueta.findText(sug.get("etiqueta", "Talla"))
        if etiqueta_idx >= 0:
            self.cb_etiqueta.setCurrentIndex(etiqueta_idx)
        # Categoría 1
        cat1_activa = sug.get("cat1_activa", False)
        self.chk_cat1_wiz.setChecked(cat1_activa)
        self.cat1_wiz_frame.setVisible(cat1_activa)
        if cat1_activa:
            self.txt_cat1_label.setText(sug.get("etiqueta_cat1", ""))
            self.txt_cat1_values.setText(sug.get("valores_cat1", ""))
        # Categoría 2
        cat2_activa = sug.get("cat2_activa", False)
        self.chk_cat2_wiz.setChecked(cat2_activa)
        self.cat2_wiz_frame.setVisible(cat2_activa)
        if cat2_activa:
            self.txt_cat2_label.setText(sug.get("etiqueta_cat2", ""))
            self.txt_cat2_values.setText(sug.get("valores_cat2", ""))

    def _save_and_close(self):
        nombre = self.txt_nombre.text().strip() or "Mi Negocio"
        tipos = self.txt_tipos.text().strip() or "General"
        etiqueta = (self.txt_etiqueta_custom.text().strip()
                    if self.cb_etiqueta.currentText() == "Otro..."
                    else self.cb_etiqueta.currentText()) or "Talla"

        update_config('nombre_negocio', nombre)
        update_config('tipos_productos', tipos)
        update_config('etiqueta_variante', etiqueta)

        # Guardar categorías opcionales
        usa1 = self.chk_cat1_wiz.isChecked()
        update_config('usa_cat1', '1' if usa1 else '0')
        if usa1:
            lbl1 = self.txt_cat1_label.text().strip() or 'Categoría 1'
            update_config('etiqueta_cat1', lbl1)
            update_config('valores_cat1', self.txt_cat1_values.text().strip())
        else:
            update_config('etiqueta_cat1', 'Categoría 1')
            update_config('valores_cat1', '')

        usa2 = self.chk_cat2_wiz.isChecked()
        update_config('usa_cat2', '1' if usa2 else '0')
        if usa2:
            lbl2 = self.txt_cat2_label.text().strip() or 'Categoría 2'
            update_config('etiqueta_cat2', lbl2)
            update_config('valores_cat2', self.txt_cat2_values.text().strip())
        else:
            update_config('etiqueta_cat2', 'Categoría 2')
            update_config('valores_cat2', '')

        update_config('usa_fidelizacion',
                       '1' if getattr(self, 'chk_fidelizacion_wiz', None) and self.chk_fidelizacion_wiz.isChecked() else '0')
        update_config('modo_stock', self._modo_stock_value())
        update_config('setup_completado', '1')
        self.accept()

    def _modo_stock_value(self) -> str:
        if getattr(self, 'rb_modo_sin_stock_wiz', None) and self.rb_modo_sin_stock_wiz.isChecked():
            return 'sin_stock'
        if getattr(self, 'rb_modo_hibrido_wiz', None) and self.rb_modo_hibrido_wiz.isChecked():
            return 'hibrido'
        return 'estandar'

    def _modo_stock_label(self) -> str:
        return {
            'estandar': 'Estándar (todos controlan stock)',
            'sin_stock': 'Sin stock (producción bajo pedido)',
            'hibrido': 'Híbrido (por producto)',
        }[self._modo_stock_value()]

    def _on_etiqueta_changed(self, texto):
        self.txt_etiqueta_custom.setVisible(texto == "Otro...")
        ejemplos = {
            "Talla":        "Tus productos tendrán opciones como: S, M, L, XL, 32, 34...",
            "Tamaño":       "Tus productos tendrán opciones como: Chico, Mediano, Grande...",
            "Sabor":        "Tus productos tendrán opciones como: Vainilla, Chocolate, Fresa...",
            "Color":        "Tus productos tendrán opciones como: Rojo, Azul, Negro, Blanco...",
            "Presentación": "Tus productos tendrán opciones como: 250ml, 500ml, 1L...",
            "Otro...":      "Define tu propia etiqueta para las variantes de producto.",
        }
        self.lbl_ejemplo.setText(f"💡 {ejemplos.get(texto, '')}")

    def _card_title(self, text):
        l = QLabel(text)
        l.setStyleSheet("font-size: 15px; font-weight: bold; color: #1B263B; margin-top: 8px;")
        return l


def should_show_wizard():
    """Retorna True si el wizard no ha sido completado."""
    return get_config('setup_completado') != '1'
