"""Add/edit dialogs for flights, aircraft, batteries and maintenance entries."""

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QLineEdit, QMessageBox, QSpinBox, QTextEdit, QTimeEdit,
    QVBoxLayout, QWidget,
)

from .database import PURPOSES


def _date_edit(iso: str | None = None) -> QDateEdit:
    d = QDateEdit()
    d.setCalendarPopup(True)
    d.setDisplayFormat("yyyy-MM-dd")
    d.setDate(QDate.fromString(iso, "yyyy-MM-dd") if iso else QDate.currentDate())
    return d


class _OptionalDate(QWidget):
    """A checkbox-gated date editor for nullable dates (purchase / next due)."""

    def __init__(self, label: str, iso: str | None = None):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.check = QCheckBox(label)
        self.edit = _date_edit(iso)
        self.check.setChecked(bool(iso))
        self.edit.setEnabled(bool(iso))
        self.check.toggled.connect(self.edit.setEnabled)
        layout.addWidget(self.check)
        layout.addWidget(self.edit)

    def value(self) -> str | None:
        return self.edit.date().toString("yyyy-MM-dd") if self.check.isChecked() else None


class _BaseDialog(QDialog):
    def __init__(self, parent, title: str):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(420)
        self._layout = QVBoxLayout(self)
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self._layout.addLayout(self.form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        self._layout.addWidget(buttons)

    def _on_save(self) -> None:
        problem = self.validate()
        if problem:
            QMessageBox.warning(self, "Missing information", problem)
            return
        self.accept()

    def validate(self) -> str | None:  # pragma: no cover - overridden
        return None


class FlightDialog(_BaseDialog):
    def __init__(self, parent, aircraft: list[dict], batteries: list[dict],
                 flight: dict | None = None):
        super().__init__(parent, "Edit flight" if flight else "Add flight")
        f = flight or {}

        self.date = _date_edit(f.get("flight_date"))
        self.time = QTimeEdit()
        self.time.setDisplayFormat("HH:mm")
        self.time.setTime(QTime.fromString(f.get("flight_time", ""), "HH:mm")
                          if f.get("flight_time") else QTime.currentTime())
        self.location = QLineEdit(f.get("location", ""))
        self.location.setPlaceholderText("e.g. Brighton Beach oval")

        self.aircraft = QComboBox()
        self.aircraft.addItem("— none —", None)
        for a in aircraft:
            self.aircraft.addItem(a["name"], a["id"])
        if f.get("aircraft_id"):
            idx = self.aircraft.findData(f["aircraft_id"])
            self.aircraft.setCurrentIndex(max(idx, 0))

        self.battery = QComboBox()
        self.battery.addItem("— none —", None)
        for b in batteries:
            self.battery.addItem(b["name"], b["id"])
        if f.get("battery_id"):
            idx = self.battery.findData(f["battery_id"])
            self.battery.setCurrentIndex(max(idx, 0))

        self.duration = QDoubleSpinBox()
        self.duration.setRange(0, 100000)
        self.duration.setDecimals(1)
        self.duration.setSuffix(" min")
        self.duration.setValue(float(f.get("duration_min", 10)))

        self.altitude = QDoubleSpinBox()
        self.altitude.setRange(0, 100000)
        self.altitude.setDecimals(0)
        self.altitude.setSuffix(" m")
        self.altitude.setValue(float(f.get("max_altitude_m", 0)))

        self.weather = QLineEdit(f.get("weather", ""))
        self.weather.setPlaceholderText("e.g. Sunny, light NW wind 8 kt")

        self.purpose = QComboBox()
        self.purpose.addItems(PURPOSES)
        if f.get("purpose") in PURPOSES:
            self.purpose.setCurrentText(f["purpose"])

        self.notes = QTextEdit(f.get("notes", ""))
        self.notes.setFixedHeight(80)

        self.form.addRow("Date *", self.date)
        self.form.addRow("Time", self.time)
        self.form.addRow("Location", self.location)
        self.form.addRow("Aircraft", self.aircraft)
        self.form.addRow("Battery", self.battery)
        self.form.addRow("Duration", self.duration)
        self.form.addRow("Max altitude", self.altitude)
        self.form.addRow("Weather", self.weather)
        self.form.addRow("Purpose", self.purpose)
        self.form.addRow("Notes", self.notes)

    def validate(self) -> str | None:
        if self.duration.value() <= 0:
            return "Flight duration must be greater than zero."
        return None

    def data(self) -> dict:
        return {
            "flight_date": self.date.date().toString("yyyy-MM-dd"),
            "flight_time": self.time.time().toString("HH:mm"),
            "location": self.location.text().strip(),
            "aircraft_id": self.aircraft.currentData(),
            "battery_id": self.battery.currentData(),
            "duration_min": self.duration.value(),
            "max_altitude_m": self.altitude.value(),
            "weather": self.weather.text().strip(),
            "purpose": self.purpose.currentText(),
            "notes": self.notes.toPlainText().strip(),
        }


class AircraftDialog(_BaseDialog):
    def __init__(self, parent, aircraft: dict | None = None):
        super().__init__(parent, "Edit aircraft" if aircraft else "Add aircraft")
        a = aircraft or {}
        self.name = QLineEdit(a.get("name", ""))
        self.name.setPlaceholderText("e.g. Mavic 3")
        self.model = QLineEdit(a.get("model", ""))
        self.serial = QLineEdit(a.get("serial_number", ""))
        self.registration = QLineEdit(a.get("registration", ""))
        self.purchase = _OptionalDate("Purchase date known", a.get("purchase_date"))
        self.form.addRow("Name *", self.name)
        self.form.addRow("Model", self.model)
        self.form.addRow("Serial number", self.serial)
        self.form.addRow("Registration", self.registration)
        self.form.addRow("", self.purchase)

    def validate(self) -> str | None:
        if not self.name.text().strip():
            return "Aircraft name is required."
        return None

    def data(self) -> dict:
        return {
            "name": self.name.text().strip(),
            "model": self.model.text().strip(),
            "serial_number": self.serial.text().strip(),
            "registration": self.registration.text().strip(),
            "purchase_date": self.purchase.value(),
        }


class BatteryDialog(_BaseDialog):
    def __init__(self, parent, battery: dict | None = None):
        super().__init__(parent, "Edit battery" if battery else "Add battery")
        b = battery or {}
        self.name = QLineEdit(b.get("name", ""))
        self.name.setPlaceholderText("e.g. Pack #1")
        self.capacity = QSpinBox()
        self.capacity.setRange(0, 1000000)
        self.capacity.setSuffix(" mAh")
        self.capacity.setValue(int(b.get("capacity_mah", 0)))
        self.cells = QSpinBox()
        self.cells.setRange(0, 24)
        self.cells.setSuffix("S")
        self.cells.setValue(int(b.get("cell_count", 4)))
        self.purchase = _OptionalDate("Purchase date known", b.get("purchase_date"))
        self.form.addRow("Name *", self.name)
        self.form.addRow("Capacity", self.capacity)
        self.form.addRow("Cell count", self.cells)
        self.form.addRow("", self.purchase)

    def validate(self) -> str | None:
        if not self.name.text().strip():
            return "Battery name is required."
        return None

    def data(self) -> dict:
        return {
            "name": self.name.text().strip(),
            "capacity_mah": self.capacity.value(),
            "cell_count": self.cells.value(),
            "purchase_date": self.purchase.value(),
        }


class MaintenanceDialog(_BaseDialog):
    TYPES = ["Inspection", "Repair", "Firmware update", "Propeller change",
             "Motor service", "Calibration", "Other"]

    def __init__(self, parent, aircraft: list[dict], entry: dict | None = None):
        super().__init__(parent, "Edit maintenance" if entry else "Add maintenance")
        m = entry or {}
        self.aircraft = QComboBox()
        for a in aircraft:
            self.aircraft.addItem(a["name"], a["id"])
        if m.get("aircraft_id"):
            idx = self.aircraft.findData(m["aircraft_id"])
            self.aircraft.setCurrentIndex(max(idx, 0))
        self.date = _date_edit(m.get("entry_date"))
        self.type = QComboBox()
        self.type.setEditable(True)
        self.type.addItems(self.TYPES)
        if m.get("entry_type"):
            self.type.setCurrentText(m["entry_type"])
        self.description = QTextEdit(m.get("description", ""))
        self.description.setFixedHeight(70)
        self.cost = QDoubleSpinBox()
        self.cost.setRange(0, 1000000)
        self.cost.setDecimals(2)
        self.cost.setPrefix("$ ")
        self.cost.setValue(float(m.get("cost", 0)))
        self.next_due = _OptionalDate("Set next-due date", m.get("next_due"))
        self.form.addRow("Aircraft *", self.aircraft)
        self.form.addRow("Date *", self.date)
        self.form.addRow("Type", self.type)
        self.form.addRow("Description", self.description)
        self.form.addRow("Cost", self.cost)
        self.form.addRow("", self.next_due)

    def validate(self) -> str | None:
        if self.aircraft.currentData() is None:
            return "Add an aircraft first - maintenance entries belong to an aircraft."
        return None

    def data(self) -> dict:
        return {
            "aircraft_id": self.aircraft.currentData(),
            "entry_date": self.date.date().toString("yyyy-MM-dd"),
            "entry_type": self.type.currentText().strip(),
            "description": self.description.toPlainText().strip(),
            "cost": self.cost.value(),
            "next_due": self.next_due.value(),
        }
