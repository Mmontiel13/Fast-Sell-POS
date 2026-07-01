from PyQt5.QtCore import QObject, pyqtSignal


class AppSignals(QObject):
    data_updated = pyqtSignal()
    navigate_to = pyqtSignal(int)


app_signals = AppSignals()
