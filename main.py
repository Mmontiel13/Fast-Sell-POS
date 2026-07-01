import os
import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QStackedWidget, QMessageBox
from PyQt5.QtGui import QIcon
from ui.views.login_view import LoginView
from ui.main_layout import MainLayout
from ui.views.setup_wizard import SetupWizard, should_show_wizard
from database.db_setup import initialize_database, create_admin
from version import __version__


def resource_path(relative_path: str) -> str:
    """
    Resuelve una ruta de recurso bundleado (assets/...) tanto al correr
    desde código fuente como empaquetado con PyInstaller (onefile/onedir).
    """
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS  # PyInstaller --onefile: carpeta temporal de extracción
    elif getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)  # PyInstaller --onedir
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


class MainApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Fast Sale POS  v{__version__}")
        self.resize(1200, 800)
        self.container = QStackedWidget()
        self.setCentralWidget(self.container)
        self.show_login()

    def show_login(self):
        self.login_page = LoginView(self.login_successful)
        self.container.addWidget(self.login_page)
        self.container.setCurrentWidget(self.login_page)

    def login_successful(self, user_id, rol):
        # Mostrar wizard la primera vez (solo para Admin)
        if rol == 'Admin' and should_show_wizard():
            wizard = SetupWizard(self)
            wizard.exec_()

        self.main_view = MainLayout(logout_callback=self.logout, user_rol=rol)
        self.container.addWidget(self.main_view)
        self.container.setCurrentWidget(self.main_view)
        self.showMaximized()


    def logout(self):
        self.showNormal()
        if hasattr(self, 'main_view') and self.main_view:
            self.container.removeWidget(self.main_view)
            self.main_view.deleteLater()
            self.main_view = None
        self.show_login()
        self.show()


if __name__ == "__main__":
    initialize_database()
    create_admin()

    app = QApplication(sys.argv)
    try:
        with open(resource_path("assets/style.qss"), "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Aviso: No se encontró el archivo style.qss")

    icon_path = resource_path(os.path.join("assets", "app_icon.png"))
    app_icon = QIcon(icon_path)
    app.setWindowIcon(app_icon)
    window = MainApp()
    window.setWindowIcon(app_icon)
    window.show()
    sys.exit(app.exec_())
