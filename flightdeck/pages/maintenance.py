"""Maintenance log page."""

from datetime import date, timedelta

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from ..database import MAINTENANCE_DUE_SOON_DAYS, Database
from ..dialogs import MaintenanceDialog
from ..theme import AMBER, RED
from ..widgets import (
    EmptyState, TableOrEmpty, confirm_delete, make_table, page_header,
    selected_row_id, table_item,
)


class MaintenancePage(QWidget):
    data_changed = Signal()

    HEADERS = ["Date", "Aircraft", "Type", "Description", "Cost", "Next due"]

    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        header, self.add_button = page_header("Maintenance log", "+  Add entry")
        self.add_button.clicked.connect(self.add_entry)
        outer.addLayout(header)

        self.table = make_table(self.HEADERS)
        self.table.doubleClicked.connect(lambda _: self.edit_entry())
        empty = EmptyState("🔧", "No maintenance recorded",
                           "Keep your aircraft airworthy. Record inspections, repairs "
                           "and firmware updates here, with optional reminders.",
                           "+  Add your first entry")
        empty.action_button.clicked.connect(self.add_entry)
        self.stack = TableOrEmpty(self.table, empty)
        outer.addWidget(self.stack, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        edit = QPushButton("Edit")
        edit.clicked.connect(self.edit_entry)
        delete = QPushButton("Delete")
        delete.setProperty("danger", True)
        delete.clicked.connect(self.delete_entry)
        actions.addWidget(edit)
        actions.addWidget(delete)
        outer.addLayout(actions)

        self.refresh()

    def refresh(self) -> None:
        entries = self.db.list_maintenance()
        today = date.today()
        soon = today + timedelta(days=MAINTENANCE_DUE_SOON_DAYS)
        self.table.setRowCount(len(entries))
        for row, m in enumerate(entries):
            next_due = m["next_due"] or ""
            due_item = table_item(next_due or "—")
            if next_due:
                due = date.fromisoformat(next_due)
                if due < today:
                    due_item.setForeground(QColor(RED))
                    due_item.setText(f"{next_due}  (overdue)")
                elif due <= soon:
                    due_item.setForeground(QColor(AMBER))
                    due_item.setText(f"{next_due}  (due soon)")
            self.table.setItem(row, 0, table_item(m["entry_date"], m["id"]))
            self.table.setItem(row, 1, table_item(m["aircraft_name"]))
            self.table.setItem(row, 2, table_item(m["entry_type"] or ""))
            self.table.setItem(row, 3, table_item(m["description"] or ""))
            self.table.setItem(row, 4, table_item(f"${m['cost']:.2f}" if m["cost"] else "—"))
            self.table.setItem(row, 5, due_item)
        self.table.resizeColumnsToContents()
        self.stack.set_has_data(bool(entries))

    def add_entry(self) -> None:
        aircraft = self.db.list_aircraft()
        if not aircraft:
            QMessageBox.information(
                self, "No aircraft",
                "Add an aircraft first — maintenance entries belong to an aircraft.")
            return
        dialog = MaintenanceDialog(self, aircraft)
        if dialog.exec():
            self.db.add_maintenance(dialog.data())
            self.refresh()
            self.data_changed.emit()

    def edit_entry(self) -> None:
        entry_id = selected_row_id(self.table)
        if entry_id is None:
            return
        current = next((m for m in self.db.list_maintenance() if m["id"] == entry_id), None)
        dialog = MaintenanceDialog(self, self.db.list_aircraft(), current)
        if dialog.exec():
            self.db.update_maintenance(entry_id, dialog.data())
            self.refresh()
            self.data_changed.emit()

    def delete_entry(self) -> None:
        entry_id = selected_row_id(self.table)
        if entry_id is None:
            return
        current = next((m for m in self.db.list_maintenance() if m["id"] == entry_id), None)
        if confirm_delete(self, f"the maintenance entry from {current['entry_date']} "
                                f"for {current['aircraft_name']}"):
            self.db.delete_maintenance(entry_id)
            self.refresh()
            self.data_changed.emit()
