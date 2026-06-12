"""Dashboard: headline stats plus battery / maintenance warnings."""

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget,
)

from ..database import Database, format_minutes
from ..widgets import StatCard


class DashboardPage(QWidget):
    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(18)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        outer.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.card_hours = StatCard("Total flight hours")
        self.card_flights = StatCard("Total flights")
        self.card_month = StatCard("Flights this month")
        self.card_aircraft = StatCard("Aircraft in fleet")
        for col, card in enumerate(
                [self.card_hours, self.card_flights, self.card_month, self.card_aircraft]):
            grid.addWidget(card, 0, col)
        outer.addLayout(grid)

        self.warnings_card = QFrame()
        self.warnings_card.setProperty("card", True)
        wlayout = QVBoxLayout(self.warnings_card)
        wlayout.setContentsMargins(18, 14, 18, 14)
        wtitle = QLabel("Warnings")
        wtitle.setStyleSheet("font-size: 15px; font-weight: 600;")
        wlayout.addWidget(wtitle)
        self.warnings_box = QVBoxLayout()
        self.warnings_box.setSpacing(6)
        wlayout.addLayout(self.warnings_box)
        wlayout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.warnings_card)
        outer.addWidget(scroll, 1)

        self.refresh()

    def refresh(self) -> None:
        stats = self.db.dashboard_stats()
        self.card_hours.set_value(f"{stats['total_minutes'] / 60:.1f}")
        self.card_flights.set_value(str(stats["total_flights"]))
        self.card_month.set_value(str(stats["flights_this_month"]))
        self.card_aircraft.set_value(str(stats["aircraft_count"]))

        while self.warnings_box.count():
            item = self.warnings_box.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        rows: list[tuple[str, str]] = []  # (level, text)
        for b in self.db.battery_warnings():
            level = "warnRed" if b["level"] == "red" else "warnAmber"
            rows.append((level,
                         f"🔋  Battery \"{b['name']}\" has {b['cycles']} charge cycles — "
                         + ("replace recommended" if b["level"] == "red" else "monitor condition")))
        today = date.today().isoformat()
        for m in self.db.maintenance_due():
            overdue = m["next_due"] < today
            level = "warnRed" if overdue else "warnAmber"
            verb = "was due" if overdue else "due"
            rows.append((level,
                         f"🔧  {m['aircraft_name']}: {m['entry_type'] or 'maintenance'} "
                         f"{verb} {m['next_due']}"))

        if not rows:
            ok = QLabel("✓  All clear — no battery or maintenance warnings.")
            ok.setProperty("ok", True)
            self.warnings_box.addWidget(ok)
        else:
            for level, text in rows:
                label = QLabel(text)
                label.setProperty(level, True)
                label.setWordWrap(True)
                self.warnings_box.addWidget(label)
