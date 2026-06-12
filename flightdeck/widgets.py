"""Small reusable UI building blocks."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QStackedLayout,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QAbstractItemView,
    QHeaderView,
)


def confirm_delete(parent: QWidget, what: str, detail: str = "") -> bool:
    """Confirmation dialog for all destructive actions."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Confirm delete")
    box.setText(f"Delete {what}?")
    box.setInformativeText(detail or "This action cannot be undone.")
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(QMessageBox.StandardButton.Cancel)
    return box.exec() == QMessageBox.StandardButton.Yes


def make_table(headers: list[str]) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setStretchLastSection(True)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    t.setSortingEnabled(False)
    return t


def table_item(text: str, row_id: int | None = None) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if row_id is not None:
        item.setData(Qt.ItemDataRole.UserRole, row_id)
    return item


def selected_row_id(table: QTableWidget) -> int | None:
    """ID stored on column 0 of the selected row, if any."""
    rows = table.selectionModel().selectedRows() if table.selectionModel() else []
    if not rows:
        return None
    item = table.item(rows[0].row(), 0)
    return item.data(Qt.ItemDataRole.UserRole) if item else None


class EmptyState(QWidget):
    """Centered prompt shown when a list has no records yet."""

    def __init__(self, icon: str, title: str, hint: str, action_text: str = ""):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addStretch()
        ic = QLabel(icon)
        ic.setStyleSheet("font-size: 44px;")
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(ic)
        t = QLabel(title)
        t.setObjectName("emptyTitle")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(t)
        h = QLabel(hint)
        h.setObjectName("emptyHint")
        h.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h.setWordWrap(True)
        layout.addWidget(h)
        self.action_button = None
        if action_text:
            self.action_button = QPushButton(action_text)
            self.action_button.setProperty("accent", True)
            row = QHBoxLayout()
            row.addStretch()
            row.addWidget(self.action_button)
            row.addStretch()
            layout.addSpacing(10)
            layout.addLayout(row)
        layout.addStretch()


class TableOrEmpty(QWidget):
    """Stack that shows the table when there is data, the empty state otherwise."""

    def __init__(self, table: QTableWidget, empty: EmptyState):
        super().__init__()
        self.table = table
        self.empty = empty
        self._stack = QStackedLayout(self)
        self._stack.addWidget(empty)
        self._stack.addWidget(table)

    def set_has_data(self, has_data: bool) -> None:
        self._stack.setCurrentWidget(self.table if has_data else self.empty)


class StatCard(QFrame):
    def __init__(self, label: str, value: str = "0"):
        super().__init__()
        self.setProperty("card", True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        self.value_label = QLabel(value)
        self.value_label.setProperty("statValue", True)
        name = QLabel(label)
        name.setProperty("statLabel", True)
        layout.addWidget(self.value_label)
        layout.addWidget(name)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)


def page_header(title: str, button_text: str = "") -> tuple[QHBoxLayout, QPushButton | None]:
    row = QHBoxLayout()
    label = QLabel(title)
    label.setObjectName("pageTitle")
    row.addWidget(label)
    row.addStretch()
    button = None
    if button_text:
        button = QPushButton(button_text)
        button.setProperty("accent", True)
        row.addWidget(button)
    return row, button
