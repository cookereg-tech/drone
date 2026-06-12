"""Main window and application entry point."""

import sys

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from . import APP_NAME, __version__
from .database import Database
from .paths import app_root, database_path, settings_path
from .pages import (
    AircraftPage, BatteriesPage, DashboardPage, ExportPage, FlightsPage,
    MaintenancePage,
)
from .theme import apply_theme

NAV_ITEMS = [
    ("⌂   Dashboard", "dashboard"),
    ("🛩   Flights", "flights"),
    ("🚁   Aircraft", "aircraft"),
    ("🔋   Batteries", "batteries"),
    ("🔧   Maintenance", "maintenance"),
    ("⇪   Export", "export"),
]


class MainWindow(QMainWindow):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.settings = QSettings(str(settings_path()), QSettings.Format.IniFormat)

        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1100, 700)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        # ---- sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 12)
        side_layout.setSpacing(0)

        title = QLabel(APP_NAME)
        title.setObjectName("appTitle")
        subtitle = QLabel("Drone Flight Logbook")
        subtitle.setObjectName("appSubtitle")
        side_layout.addWidget(title)
        side_layout.addWidget(subtitle)

        self.nav_buttons: list[QPushButton] = []
        for label, _key in NAV_ITEMS:
            button = QPushButton(label)
            button.setProperty("nav", True)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            side_layout.addWidget(button)
            self.nav_buttons.append(button)
        side_layout.addStretch()
        version = QLabel(f"v{__version__}")
        version.setObjectName("appSubtitle")
        side_layout.addWidget(version)
        root.addWidget(sidebar)

        # ---- pages
        self.stack = QStackedWidget()
        self.dashboard = DashboardPage(db)
        self.flights = FlightsPage(db)
        self.aircraft = AircraftPage(db)
        self.batteries = BatteriesPage(db)
        self.maintenance = MaintenancePage(db)
        self.export = ExportPage(db)
        self.pages = [self.dashboard, self.flights, self.aircraft,
                      self.batteries, self.maintenance, self.export]
        for page in self.pages:
            self.stack.addWidget(page)
        root.addWidget(self.stack, 1)

        for index, button in enumerate(self.nav_buttons):
            button.clicked.connect(lambda _=False, i=index: self.go_to(i))

        # Any data change anywhere can affect every other page's view.
        for page in (self.flights, self.aircraft, self.batteries, self.maintenance):
            page.data_changed.connect(self.refresh_all)

        self.go_to(0)
        self._restore_geometry()

    def go_to(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        page = self.pages[index]
        if hasattr(page, "refresh"):
            page.refresh()

    def refresh_all(self) -> None:
        for page in self.pages:
            if hasattr(page, "refresh"):
                page.refresh()

    # ---- window geometry persistence

    def _restore_geometry(self) -> None:
        geometry = self.settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        else:
            self.resize(1200, 760)

    def closeEvent(self, event) -> None:
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.sync()
        self.db.close()
        super().closeEvent(event)


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    apply_theme(app)

    icon_path = app_root() / "assets" / "flightdeck.ico"
    if not icon_path.exists() and getattr(sys, "frozen", False):
        # PyInstaller onefile unpacks bundled assets into _MEIPASS.
        icon_path = type(icon_path)(sys._MEIPASS) / "assets" / "flightdeck.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow(Database(database_path()))
    window.show()
    return app.exec()
