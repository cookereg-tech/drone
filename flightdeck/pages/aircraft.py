"""Aircraft manager page."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from ..database import Database, format_minutes
from ..dialogs import AircraftDialog
from ..widgets import (
    EmptyState, TableOrEmpty, confirm_delete, make_table, page_header,
    selected_row_id, table_item,
)


class AircraftPage(QWidget):
    data_changed = Signal()

    HEADERS = ["Name", "Model", "Serial number", "Registration",
               "Purchased", "Total flights", "Total flight time"]

    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        header, self.add_button = page_header("Aircraft", "+  Add aircraft")
        self.add_button.clicked.connect(self.add_aircraft)
        outer.addLayout(header)

        self.table = make_table(self.HEADERS)
        self.table.doubleClicked.connect(lambda _: self.edit_aircraft())
        empty = EmptyState("🚁", "No aircraft yet",
                           "Add your drones here so you can link flights and "
                           "maintenance records to them.", "+  Add your first aircraft")
        empty.action_button.clicked.connect(self.add_aircraft)
        self.stack = TableOrEmpty(self.table, empty)
        outer.addWidget(self.stack, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        edit = QPushButton("Edit")
        edit.clicked.connect(self.edit_aircraft)
        delete = QPushButton("Delete")
        delete.setProperty("danger", True)
        delete.clicked.connect(self.delete_aircraft)
        actions.addWidget(edit)
        actions.addWidget(delete)
        outer.addLayout(actions)

        self.refresh()

    def refresh(self) -> None:
        aircraft = self.db.list_aircraft()
        self.table.setRowCount(len(aircraft))
        for row, a in enumerate(aircraft):
            self.table.setItem(row, 0, table_item(a["name"], a["id"]))
            self.table.setItem(row, 1, table_item(a["model"] or ""))
            self.table.setItem(row, 2, table_item(a["serial_number"] or ""))
            self.table.setItem(row, 3, table_item(a["registration"] or ""))
            self.table.setItem(row, 4, table_item(a["purchase_date"] or "—"))
            self.table.setItem(row, 5, table_item(str(a["total_flights"])))
            self.table.setItem(row, 6, table_item(format_minutes(a["total_minutes"])))
        self.table.resizeColumnsToContents()
        self.stack.set_has_data(bool(aircraft))

    def add_aircraft(self) -> None:
        dialog = AircraftDialog(self)
        if dialog.exec():
            self.db.add_aircraft(dialog.data())
            self.refresh()
            self.data_changed.emit()

    def edit_aircraft(self) -> None:
        aircraft_id = selected_row_id(self.table)
        if aircraft_id is None:
            return
        current = next((a for a in self.db.list_aircraft() if a["id"] == aircraft_id), None)
        dialog = AircraftDialog(self, current)
        if dialog.exec():
            self.db.update_aircraft(aircraft_id, dialog.data())
            self.refresh()
            self.data_changed.emit()

    def delete_aircraft(self) -> None:
        aircraft_id = selected_row_id(self.table)
        if aircraft_id is None:
            return
        current = next((a for a in self.db.list_aircraft() if a["id"] == aircraft_id), None)
        if confirm_delete(
                self, f"aircraft \"{current['name']}\"",
                "Its maintenance log will be deleted too. Logged flights are kept "
                "but will no longer reference this aircraft. This cannot be undone."):
            self.db.delete_aircraft(aircraft_id)
            self.refresh()
            self.data_changed.emit()
