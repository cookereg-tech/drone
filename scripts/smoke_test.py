"""Headless smoke test: launches the real UI offscreen, adds records,
runs both exports and a backup, and saves page screenshots.

Usage: QT_QPA_PLATFORM=offscreen python scripts/smoke_test.py
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication

from flightdeck.app import MainWindow
from flightdeck.database import Database
from flightdeck.exporters import export_csv, export_pdf
from flightdeck import paths


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="flightdeck_test_"))
    db_path = tmp / "flightdeck.db"
    app = QApplication(sys.argv)
    from flightdeck.theme import apply_theme
    apply_theme(app)
    db = Database(db_path)

    # --- add aircraft, battery, flights (what the dialogs would write)
    aircraft_id = db.add_aircraft({
        "name": "Mavic 3 Pro", "model": "DJI Mavic 3 Pro",
        "serial_number": "M3P-001234", "registration": "RPA-12345",
        "purchase_date": "2025-03-01",
    })
    battery_id = db.add_battery({
        "name": "Pack #1", "capacity_mah": 5000, "cell_count": 4,
        "purchase_date": "2025-03-01",
    })
    db.add_flight({
        "flight_date": "2026-06-10", "flight_time": "09:30",
        "location": "Brighton Beach oval", "aircraft_id": aircraft_id,
        "battery_id": battery_id, "duration_min": 22.5, "max_altitude_m": 90,
        "weather": "Sunny, light NW wind", "purpose": "Training",
        "notes": "Orbit and waypoint practice.",
    })
    db.add_flight({
        "flight_date": "2026-06-12", "flight_time": "14:00",
        "location": "School sports field", "aircraft_id": aircraft_id,
        "battery_id": battery_id, "duration_min": 18, "max_altitude_m": 60,
        "weather": "Overcast", "purpose": "Commercial",
        "notes": "Aerial photos for newsletter.",
    })
    db.add_maintenance({
        "aircraft_id": aircraft_id, "entry_date": "2026-06-01",
        "entry_type": "Propeller change", "description": "Replaced all props",
        "cost": 45.0, "next_due": "2026-06-20",
    })

    # --- verify aggregates
    aircraft = db.list_aircraft()
    assert aircraft[0]["total_flights"] == 2, aircraft
    assert aircraft[0]["total_minutes"] == 40.5, aircraft
    batteries = db.list_batteries()
    assert batteries[0]["cycles"] == 2, batteries
    stats = db.dashboard_stats()
    assert stats["total_flights"] == 2 and stats["aircraft_count"] == 1, stats
    assert len(db.maintenance_due()) == 1, "next-due within 14 days should alert"

    # --- filters
    assert len(db.list_flights(date_from="2026-06-11")) == 1
    assert len(db.list_flights(aircraft_id=aircraft_id)) == 2
    assert len(db.list_flights(location="beach")) == 1

    # --- edit and delete round-trip
    f = db.list_flights()[0]
    db.update_flight(f["id"], {**f, "duration_min": 20})
    assert db.get_flight(f["id"])["duration_min"] == 20
    extra = db.add_flight({"flight_date": "2026-06-12", "duration_min": 5})
    db.delete_flight(extra)
    assert db.get_flight(extra) is None

    # --- exports
    csv_path = tmp / "log.csv"
    n = export_csv(db.list_flights(), csv_path)
    assert n == 2 and csv_path.stat().st_size > 100
    pdf_path = tmp / "report.pdf"
    n = export_pdf(db.list_flights(date_from="2026-01-01", date_to="2026-12-31"),
                   pdf_path, "2026-01-01", "2026-12-31")
    assert n == 2 and pdf_path.read_bytes()[:5] == b"%PDF-"

    # --- backup (same copy the Export page performs)
    import shutil
    backup_path = tmp / "backup.db"
    shutil.copy2(db_path, backup_path)
    assert backup_path.stat().st_size == db_path.stat().st_size

    # --- battery warning thresholds
    worn = db.add_battery({"name": "Old pack", "capacity_mah": 4000, "cell_count": 4})
    for i in range(201):
        db.add_flight({"flight_date": "2020-01-01", "duration_min": 1, "battery_id": worn})
    warnings = db.battery_warnings()
    assert any(w["level"] == "amber" for w in warnings), warnings
    for i in range(100):
        db.add_flight({"flight_date": "2020-01-01", "duration_min": 1, "battery_id": worn})
    warnings = db.battery_warnings()
    assert any(w["level"] == "red" for w in warnings), warnings

    # --- bring up the real UI and screenshot every page
    window = MainWindow(db)
    window.resize(1200, 760)
    window.show()
    shots = Path(__file__).resolve().parent.parent / "test_screenshots"
    shots.mkdir(exist_ok=True)
    names = ["dashboard", "flights", "aircraft", "batteries", "maintenance", "export"]
    for i, name in enumerate(names):
        window.go_to(i)
        app.processEvents()
        window.grab().save(str(shots / f"{name}.png"))
    window.close()

    print("SMOKE TEST PASSED")
    print(f"CSV: {csv_path} ({csv_path.stat().st_size} bytes)")
    print(f"PDF: {pdf_path} ({pdf_path.stat().st_size} bytes)")
    print(f"Screenshots: {shots}")


if __name__ == "__main__":
    main()
