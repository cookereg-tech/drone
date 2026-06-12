"""Export page: CSV, PDF report and database backup."""

import shutil
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit, QFileDialog, QFrame, QGroupBox, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from ..database import Database
from ..exporters import export_csv, export_pdf
from ..paths import database_path
from ..widgets import page_header


class ExportPage(QWidget):
    def __init__(self, db: Database):
        super().__init__()
        self.setObjectName("page")
        self.db = db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(16)

        header, _ = page_header("Export & backup")
        outer.addLayout(header)

        # ---- CSV
        csv_box = QGroupBox("CSV export")
        csv_layout = QVBoxLayout(csv_box)
        csv_label = QLabel("Export the complete flight log as a CSV file, "
                           "suitable for spreadsheets.")
        csv_label.setObjectName("dim")
        csv_layout.addWidget(csv_label)
        csv_row = QHBoxLayout()
        csv_button = QPushButton("Export flight log to CSV…")
        csv_button.setProperty("accent", True)
        csv_button.clicked.connect(self.export_csv)
        csv_row.addWidget(csv_button)
        csv_row.addStretch()
        csv_layout.addLayout(csv_row)
        outer.addWidget(csv_box)

        # ---- PDF
        pdf_box = QGroupBox("PDF report")
        pdf_layout = QVBoxLayout(pdf_box)
        pdf_label = QLabel("Generate a formatted flight log report for a date range, "
                           "suitable for compliance records.")
        pdf_label.setObjectName("dim")
        pdf_layout.addWidget(pdf_label)
        range_row = QHBoxLayout()
        range_row.addWidget(QLabel("From"))
        self.pdf_from = QDateEdit(QDate.currentDate().addMonths(-12))
        range_row.addWidget(self.pdf_from)
        range_row.addWidget(QLabel("to"))
        self.pdf_to = QDateEdit(QDate.currentDate())
        range_row.addWidget(self.pdf_to)
        for d in (self.pdf_from, self.pdf_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("yyyy-MM-dd")
        pdf_button = QPushButton("Generate PDF report…")
        pdf_button.setProperty("accent", True)
        pdf_button.clicked.connect(self.export_pdf)
        range_row.addSpacing(12)
        range_row.addWidget(pdf_button)
        range_row.addStretch()
        pdf_layout.addLayout(range_row)
        outer.addWidget(pdf_box)

        # ---- Backup
        backup_box = QGroupBox("Backup")
        backup_layout = QVBoxLayout(backup_box)
        backup_label = QLabel("All changes are saved automatically. Use backup to copy "
                              "the database file to a safe location (USB drive, cloud "
                              "folder, etc.) with a timestamped filename.")
        backup_label.setObjectName("dim")
        backup_label.setWordWrap(True)
        backup_layout.addWidget(backup_label)
        backup_row = QHBoxLayout()
        backup_button = QPushButton("Backup data…")
        backup_button.clicked.connect(self.backup)
        backup_row.addWidget(backup_button)
        backup_row.addStretch()
        backup_layout.addLayout(backup_row)
        outer.addWidget(backup_box)

        outer.addStretch()

    # --------------------------------------------------------------- actions

    def export_csv(self) -> None:
        flights = self.db.list_flights()
        if not flights:
            QMessageBox.information(self, "Nothing to export",
                                    "The flight log is empty — log a flight first.")
            return
        default = f"flightdeck_log_{datetime.now():%Y-%m-%d}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", default, "CSV files (*.csv)")
        if not path:
            return
        try:
            n = export_csv(flights, path)
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Export complete", f"Exported {n} flight(s) to:\n{path}")

    def export_pdf(self) -> None:
        date_from = self.pdf_from.date().toString("yyyy-MM-dd")
        date_to = self.pdf_to.date().toString("yyyy-MM-dd")
        if date_from > date_to:
            QMessageBox.warning(self, "Invalid range", "The start date is after the end date.")
            return
        flights = self.db.list_flights(date_from=date_from, date_to=date_to)
        default = f"flightdeck_report_{date_from}_to_{date_to}.pdf"
        path, _ = QFileDialog.getSaveFileName(self, "Generate PDF report", default,
                                              "PDF files (*.pdf)")
        if not path:
            return
        try:
            n = export_pdf(flights, path, date_from, date_to)
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Report generated",
                                f"Report with {n} flight(s) saved to:\n{path}")

    def backup(self) -> None:
        source = database_path()
        if not source.exists():
            QMessageBox.warning(self, "Backup failed", "No database file found yet.")
            return
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        default = f"flightdeck_backup_{stamp}.db"
        path, _ = QFileDialog.getSaveFileName(self, "Backup data", default,
                                              "SQLite database (*.db)")
        if not path:
            return
        try:
            shutil.copy2(source, path)
        except OSError as exc:
            QMessageBox.critical(self, "Backup failed", str(exc))
            return
        QMessageBox.information(self, "Backup complete", f"Database backed up to:\n{path}")
