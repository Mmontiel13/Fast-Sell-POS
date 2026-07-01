"""
AppTable — QTableWidget preconfigurado con el estilo global de la app.

Uso:
    from ui.components.app_table import AppTable
    self.table = AppTable(headers=["ID", "Nombre", "Total"])
    self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
"""
from PyQt5.QtWidgets import QTableWidget, QAbstractItemView, QHeaderView


class AppTable(QTableWidget):
    """
    QTableWidget con objectName='AppTable' (estilo en style.qss),
    modo de selección por fila, sin edición, cabeceras stretch por defecto.
    """
    def __init__(self, headers: list[str], parent=None,
                 selection_mode=QAbstractItemView.SingleSelection,
                 resize_mode=QHeaderView.Stretch):
        super().__init__(parent)
        self.setObjectName("AppTable")
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)

        # Comportamiento
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(selection_mode)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)

        # Redimensionado de columnas
        header = self.horizontalHeader()
        for i in range(len(headers)):
            header.setSectionResizeMode(i, resize_mode)
