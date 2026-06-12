"""Battery manager page with cycle-count warnings."""

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..database import (
    BATTERY_ALERT_CYCLES, BATTERY_WARN_CYCLES, Database,
)
from ..dialogs import BatteryDialog
from ..theme import AMBER, RED
from ..widgets import (
    EmptyState, TableOrEmpty, confirm_delete, make_table, page_header,
    selected_row_id, table_item,
)


class BatteriesPage(QWidget):
    data_changed = Signal()

    HEADERS = ["Name", "Capacity", "Cells", "Purchased", "Charge cycles", "Condition"]

    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        header, self.add_button = page_header("Batteries", "+  Add battery")
        self.add_button.clicked.connect(self.add_battery)
        outer.addLayout(header)

        hint = QLabel(f"One charge cycle is counted per logged flight. Batteries over "
                      f"{BATTERY_WARN_CYCLES} cycles are flagged amber, over "
                      f"{BATTERY_ALERT_CYCLES} red.")
        hint.setObjectName("dim")
        outer.addWidget(hint)

        self.table = make_table(self.HEADERS)
        self.table.doubleClicked.connect(lambda _: self.edit_battery())
        empty = EmptyState("🔋", "No batteries yet",
                           "Track your battery packs here. FlightDeck counts charge "
                           "cycles automatically from your flight log.",
                           "+  Add your first battery")
        empty.action_button.clicked.connect(self.add_battery)
        self.stack = TableOrEmpty(self.table, empty)
        outer.addWidget(self.stack, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        edit = QPushButton("Edit")
        edit.clicked.connect(self.edit_battery)
        delete = QPushButton("Delete")
        delete.setProperty("danger", True)
        delete.clicked.connect(self.delete_battery)
        actions.addWidget(edit)
        actions.addWidget(delete)
        outer.addLayout(actions)

        self.refresh()

    def refresh(self) -> None:
        batteries = self.db.list_batteries()
        self.table.setRowCount(len(batteries))
        for row, b in enumerate(batteries):
            cycles = b["cycles"]
            if cycles > BATTERY_ALERT_CYCLES:
                condition, color = "Replace recommended", QColor(RED)
            elif cycles > BATTERY_WARN_CYCLES:
                condition, color = "Monitor", QColor(AMBER)
            else:
                condition, color = "Good", None
            items = [
                table_item(b["name"], b["id"]),
                table_item(f"{b['capacity_mah']} mAh" if b["capacity_mah"] else "—"),
                table_item(f"{b['cell_count']}S" if b["cell_count"] else "—"),
                table_item(b["purchase_date"] or "—"),
                table_item(str(cycles)),
                table_item(condition),
            ]
            if color:
                items[4].setForeground(color)
                items[5].setForeground(color)
            for col, item in enumerate(items):
                self.table.setItem(row, col, item)
        self.table.resizeColumnsToContents()
        self.stack.set_has_data(bool(batteries))

    def add_battery(self) -> None:
        dialog = BatteryDialog(self)
        if dialog.exec():
            self.db.add_battery(dialog.data())
            self.refresh()
            self.data_changed.emit()

    def edit_battery(self) -> None:
        battery_id = selected_row_id(self.table)
        if battery_id is None:
            return
        current = next((b for b in self.db.list_batteries() if b["id"] == battery_id), None)
        dialog = BatteryDialog(self, current)
        if dialog.exec():
            self.db.update_battery(battery_id, dialog.data())
            self.refresh()
            self.data_changed.emit()

    def delete_battery(self) -> None:
        battery_id = selected_row_id(self.table)
        if battery_id is None:
            return
        current = next((b for b in self.db.list_batteries() if b["id"] == battery_id), None)
        if confirm_delete(
                self, f"battery \"{current['name']}\"",
                "Logged flights are kept but will no longer reference this battery. "
                "This cannot be undone."):
            self.db.delete_battery(battery_id)
            self.refresh()
            self.data_changed.emit()
