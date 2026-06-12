"""Flight log page: filterable table with add/edit/delete."""

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from ..database import Database, format_minutes
from ..dialogs import FlightDialog
from ..widgets import (
    EmptyState, TableOrEmpty, confirm_delete, make_table, page_header,
    selected_row_id, table_item,
)


class FlightsPage(QWidget):
    data_changed = Signal()

    HEADERS = ["Date", "Time", "Location", "Aircraft", "Battery", "Duration",
               "Max alt", "Weather", "Purpose", "Notes"]

    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        header, self.add_button = page_header("Flight log", "+  Add flight")
        self.add_button.clicked.connect(self.add_flight)
        outer.addLayout(header)

        # ---- filter bar
        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.filter_enabled = QCheckBox("Date range")
        self.date_from = QDateEdit(QDate.currentDate().addMonths(-1))
        self.date_to = QDateEdit(QDate.currentDate())
        for d in (self.date_from, self.date_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("yyyy-MM-dd")
            d.setEnabled(False)
        self.filter_enabled.toggled.connect(self.date_from.setEnabled)
        self.filter_enabled.toggled.connect(self.date_to.setEnabled)
        self.filter_enabled.toggled.connect(self.refresh)
        self.date_from.dateChanged.connect(self.refresh)
        self.date_to.dateChanged.connect(self.refresh)

        self.filter_aircraft = QComboBox()
        self.filter_aircraft.setMinimumWidth(160)
        self.filter_aircraft.currentIndexChanged.connect(self.refresh)

        self.filter_location = QLineEdit()
        self.filter_location.setPlaceholderText("Filter by location…")
        self.filter_location.textChanged.connect(self.refresh)

        clear = QPushButton("Clear filters")
        clear.clicked.connect(self.clear_filters)

        filters.addWidget(self.filter_enabled)
        filters.addWidget(self.date_from)
        filters.addWidget(QLabel("to"))
        filters.addWidget(self.date_to)
        filters.addWidget(self.filter_aircraft)
        filters.addWidget(self.filter_location, 1)
        filters.addWidget(clear)
        outer.addLayout(filters)

        # ---- table / empty state
        self.table = make_table(self.HEADERS)
        self.table.doubleClicked.connect(lambda _: self.edit_flight())
        empty = EmptyState("🛩️", "No flights logged yet",
                           "Your flight log is empty. Add your first flight to start "
                           "building your logbook.", "+  Log your first flight")
        empty.action_button.clicked.connect(self.add_flight)
        self.stack = TableOrEmpty(self.table, empty)
        outer.addWidget(self.stack, 1)

        # ---- action row
        actions = QHBoxLayout()
        self.count_label = QLabel("")
        self.count_label.setObjectName("dim")
        actions.addWidget(self.count_label)
        actions.addStretch()
        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.edit_flight)
        self.delete_button = QPushButton("Delete")
        self.delete_button.setProperty("danger", True)
        self.delete_button.clicked.connect(self.delete_flight)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        outer.addLayout(actions)

        self.refresh()

    # ------------------------------------------------------------------ data

    def _filters(self) -> dict:
        return {
            "date_from": (self.date_from.date().toString("yyyy-MM-dd")
                          if self.filter_enabled.isChecked() else None),
            "date_to": (self.date_to.date().toString("yyyy-MM-dd")
                        if self.filter_enabled.isChecked() else None),
            "aircraft_id": self.filter_aircraft.currentData(),
            "location": self.filter_location.text().strip() or None,
        }

    def clear_filters(self) -> None:
        self.filter_enabled.setChecked(False)
        self.filter_aircraft.setCurrentIndex(0)
        self.filter_location.clear()

    def refresh(self) -> None:
        # Keep the aircraft filter in sync without firing refresh recursively.
        current = self.filter_aircraft.currentData()
        self.filter_aircraft.blockSignals(True)
        self.filter_aircraft.clear()
        self.filter_aircraft.addItem("All aircraft", None)
        for a in self.db.list_aircraft():
            self.filter_aircraft.addItem(a["name"], a["id"])
        idx = self.filter_aircraft.findData(current)
        self.filter_aircraft.setCurrentIndex(max(idx, 0))
        self.filter_aircraft.blockSignals(False)

        flights = self.db.list_flights(**self._filters())
        self.table.setRowCount(len(flights))
        for row, f in enumerate(flights):
            self.table.setItem(row, 0, table_item(f["flight_date"], f["id"]))
            self.table.setItem(row, 1, table_item(f["flight_time"] or ""))
            self.table.setItem(row, 2, table_item(f["location"] or ""))
            self.table.setItem(row, 3, table_item(f["aircraft_name"] or "—"))
            self.table.setItem(row, 4, table_item(f["battery_name"] or "—"))
            self.table.setItem(row, 5, table_item(format_minutes(f["duration_min"])))
            self.table.setItem(row, 6, table_item(
                f"{f['max_altitude_m']:.0f} m" if f["max_altitude_m"] else "—"))
            self.table.setItem(row, 7, table_item(f["weather"] or ""))
            self.table.setItem(row, 8, table_item(f["purpose"] or ""))
            self.table.setItem(row, 9, table_item(f["notes"] or ""))
        self.table.resizeColumnsToContents()

        # Only show the empty state when there are truly no flights at all,
        # not just an empty filter result.
        has_any = bool(flights) or bool(self.db.list_flights())
        self.stack.set_has_data(has_any)
        self.count_label.setText(f"{len(flights)} flight(s) shown")

    # --------------------------------------------------------------- actions

    def add_flight(self) -> None:
        dialog = FlightDialog(self, self.db.list_aircraft(), self.db.list_batteries())
        if dialog.exec():
            self.db.add_flight(dialog.data())
            self.refresh()
            self.data_changed.emit()

    def edit_flight(self) -> None:
        flight_id = selected_row_id(self.table)
        if flight_id is None:
            return
        flight = self.db.get_flight(flight_id)
        dialog = FlightDialog(self, self.db.list_aircraft(), self.db.list_batteries(), flight)
        if dialog.exec():
            self.db.update_flight(flight_id, dialog.data())
            self.refresh()
            self.data_changed.emit()

    def delete_flight(self) -> None:
        flight_id = selected_row_id(self.table)
        if flight_id is None:
            return
        flight = self.db.get_flight(flight_id)
        if confirm_delete(self, f"the flight on {flight['flight_date']}"
                                + (f" at {flight['location']}" if flight["location"] else "")):
            self.db.delete_flight(flight_id)
            self.refresh()
            self.data_changed.emit()
