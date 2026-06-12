"""SQLite data layer.

Every write commits immediately (auto-save). All methods return plain
dicts / lists of dicts so the UI layer never touches sqlite3 rows.
"""

import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

PURPOSES = ["Recreational", "Commercial", "Training"]

BATTERY_WARN_CYCLES = 200
BATTERY_ALERT_CYCLES = 300
MAINTENANCE_DUE_SOON_DAYS = 14

_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS aircraft (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    model           TEXT NOT NULL DEFAULT '',
    serial_number   TEXT NOT NULL DEFAULT '',
    registration    TEXT NOT NULL DEFAULT '',
    purchase_date   TEXT
);

CREATE TABLE IF NOT EXISTS batteries (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    capacity_mah    INTEGER NOT NULL DEFAULT 0,
    cell_count      INTEGER NOT NULL DEFAULT 0,
    purchase_date   TEXT
);

CREATE TABLE IF NOT EXISTS flights (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_date     TEXT NOT NULL,
    flight_time     TEXT NOT NULL DEFAULT '',
    location        TEXT NOT NULL DEFAULT '',
    aircraft_id     INTEGER REFERENCES aircraft(id) ON DELETE SET NULL,
    battery_id      INTEGER REFERENCES batteries(id) ON DELETE SET NULL,
    duration_min    REAL NOT NULL DEFAULT 0,
    max_altitude_m  REAL NOT NULL DEFAULT 0,
    weather         TEXT NOT NULL DEFAULT '',
    purpose         TEXT NOT NULL DEFAULT 'Recreational',
    notes           TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS maintenance (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    aircraft_id     INTEGER NOT NULL REFERENCES aircraft(id) ON DELETE CASCADE,
    entry_date      TEXT NOT NULL,
    entry_type      TEXT NOT NULL DEFAULT '',
    description     TEXT NOT NULL DEFAULT '',
    cost            REAL NOT NULL DEFAULT 0,
    next_due        TEXT
);

CREATE INDEX IF NOT EXISTS idx_flights_date ON flights(flight_date);
CREATE INDEX IF NOT EXISTS idx_flights_aircraft ON flights(aircraft_id);
CREATE INDEX IF NOT EXISTS idx_flights_battery ON flights(battery_id);
CREATE INDEX IF NOT EXISTS idx_maintenance_aircraft ON maintenance(aircraft_id);
"""


class Database:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def _rows(self, sql: str, params: tuple = ()) -> list[dict]:
        return [dict(r) for r in self._conn.execute(sql, params).fetchall()]

    def _row(self, sql: str, params: tuple = ()) -> dict | None:
        r = self._conn.execute(sql, params).fetchone()
        return dict(r) if r else None

    def _write(self, sql: str, params: tuple = ()) -> int:
        cur = self._conn.execute(sql, params)
        self._conn.commit()
        return cur.lastrowid

    # ---------------------------------------------------------------- flights

    def add_flight(self, f: dict) -> int:
        return self._write(
            """INSERT INTO flights (flight_date, flight_time, location, aircraft_id,
                   battery_id, duration_min, max_altitude_m, weather, purpose, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (f["flight_date"], f.get("flight_time", ""), f.get("location", ""),
             f.get("aircraft_id"), f.get("battery_id"), f.get("duration_min", 0),
             f.get("max_altitude_m", 0), f.get("weather", ""),
             f.get("purpose", "Recreational"), f.get("notes", "")),
        )

    def update_flight(self, flight_id: int, f: dict) -> None:
        self._write(
            """UPDATE flights SET flight_date=?, flight_time=?, location=?,
                   aircraft_id=?, battery_id=?, duration_min=?, max_altitude_m=?,
                   weather=?, purpose=?, notes=? WHERE id=?""",
            (f["flight_date"], f.get("flight_time", ""), f.get("location", ""),
             f.get("aircraft_id"), f.get("battery_id"), f.get("duration_min", 0),
             f.get("max_altitude_m", 0), f.get("weather", ""),
             f.get("purpose", "Recreational"), f.get("notes", ""), flight_id),
        )

    def delete_flight(self, flight_id: int) -> None:
        self._write("DELETE FROM flights WHERE id=?", (flight_id,))

    def get_flight(self, flight_id: int) -> dict | None:
        return self._row("SELECT * FROM flights WHERE id=?", (flight_id,))

    def list_flights(self, date_from: str | None = None, date_to: str | None = None,
                     aircraft_id: int | None = None, location: str | None = None) -> list[dict]:
        """Flights with aircraft/battery names joined in, newest first."""
        sql = """SELECT f.*, a.name AS aircraft_name, b.name AS battery_name
                 FROM flights f
                 LEFT JOIN aircraft a ON a.id = f.aircraft_id
                 LEFT JOIN batteries b ON b.id = f.battery_id
                 WHERE 1=1"""
        params: list = []
        if date_from:
            sql += " AND f.flight_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND f.flight_date <= ?"
            params.append(date_to)
        if aircraft_id:
            sql += " AND f.aircraft_id = ?"
            params.append(aircraft_id)
        if location:
            sql += " AND f.location LIKE ?"
            params.append(f"%{location}%")
        sql += " ORDER BY f.flight_date DESC, f.flight_time DESC, f.id DESC"
        return self._rows(sql, tuple(params))

    # --------------------------------------------------------------- aircraft

    def add_aircraft(self, a: dict) -> int:
        return self._write(
            """INSERT INTO aircraft (name, model, serial_number, registration, purchase_date)
               VALUES (?,?,?,?,?)""",
            (a["name"], a.get("model", ""), a.get("serial_number", ""),
             a.get("registration", ""), a.get("purchase_date")),
        )

    def update_aircraft(self, aircraft_id: int, a: dict) -> None:
        self._write(
            """UPDATE aircraft SET name=?, model=?, serial_number=?, registration=?,
                   purchase_date=? WHERE id=?""",
            (a["name"], a.get("model", ""), a.get("serial_number", ""),
             a.get("registration", ""), a.get("purchase_date"), aircraft_id),
        )

    def delete_aircraft(self, aircraft_id: int) -> None:
        # CASCADE removes maintenance; flights keep their data with aircraft unset.
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._write("DELETE FROM aircraft WHERE id=?", (aircraft_id,))

    def list_aircraft(self) -> list[dict]:
        """Aircraft with total flights and total flight minutes."""
        return self._rows(
            """SELECT a.*,
                      COUNT(f.id) AS total_flights,
                      COALESCE(SUM(f.duration_min), 0) AS total_minutes
               FROM aircraft a
               LEFT JOIN flights f ON f.aircraft_id = a.id
               GROUP BY a.id ORDER BY a.name COLLATE NOCASE"""
        )

    # -------------------------------------------------------------- batteries

    def add_battery(self, b: dict) -> int:
        return self._write(
            """INSERT INTO batteries (name, capacity_mah, cell_count, purchase_date)
               VALUES (?,?,?,?)""",
            (b["name"], b.get("capacity_mah", 0), b.get("cell_count", 0),
             b.get("purchase_date")),
        )

    def update_battery(self, battery_id: int, b: dict) -> None:
        self._write(
            """UPDATE batteries SET name=?, capacity_mah=?, cell_count=?, purchase_date=?
               WHERE id=?""",
            (b["name"], b.get("capacity_mah", 0), b.get("cell_count", 0),
             b.get("purchase_date"), battery_id),
        )

    def delete_battery(self, battery_id: int) -> None:
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._write("DELETE FROM batteries WHERE id=?", (battery_id,))

    def list_batteries(self) -> list[dict]:
        """Batteries with charge cycle count (one cycle per logged flight)."""
        return self._rows(
            """SELECT b.*, COUNT(f.id) AS cycles
               FROM batteries b
               LEFT JOIN flights f ON f.battery_id = b.id
               GROUP BY b.id ORDER BY b.name COLLATE NOCASE"""
        )

    # ------------------------------------------------------------ maintenance

    def add_maintenance(self, m: dict) -> int:
        return self._write(
            """INSERT INTO maintenance (aircraft_id, entry_date, entry_type, description,
                   cost, next_due) VALUES (?,?,?,?,?,?)""",
            (m["aircraft_id"], m["entry_date"], m.get("entry_type", ""),
             m.get("description", ""), m.get("cost", 0), m.get("next_due")),
        )

    def update_maintenance(self, entry_id: int, m: dict) -> None:
        self._write(
            """UPDATE maintenance SET aircraft_id=?, entry_date=?, entry_type=?,
                   description=?, cost=?, next_due=? WHERE id=?""",
            (m["aircraft_id"], m["entry_date"], m.get("entry_type", ""),
             m.get("description", ""), m.get("cost", 0), m.get("next_due"), entry_id),
        )

    def delete_maintenance(self, entry_id: int) -> None:
        self._write("DELETE FROM maintenance WHERE id=?", (entry_id,))

    def list_maintenance(self, aircraft_id: int | None = None) -> list[dict]:
        sql = """SELECT m.*, a.name AS aircraft_name
                 FROM maintenance m JOIN aircraft a ON a.id = m.aircraft_id"""
        params: tuple = ()
        if aircraft_id:
            sql += " WHERE m.aircraft_id = ?"
            params = (aircraft_id,)
        sql += " ORDER BY m.entry_date DESC, m.id DESC"
        return self._rows(sql, params)

    # ---------------------------------------------------------- dashboard etc

    def dashboard_stats(self) -> dict:
        today = date.today()
        month_start = today.replace(day=1).isoformat()
        totals = self._row(
            "SELECT COUNT(*) AS flights, COALESCE(SUM(duration_min),0) AS minutes FROM flights"
        )
        month = self._row(
            "SELECT COUNT(*) AS flights FROM flights WHERE flight_date >= ?", (month_start,)
        )
        aircraft = self._row("SELECT COUNT(*) AS n FROM aircraft")
        return {
            "total_flights": totals["flights"],
            "total_minutes": totals["minutes"],
            "flights_this_month": month["flights"],
            "aircraft_count": aircraft["n"],
        }

    def battery_warnings(self) -> list[dict]:
        """Batteries at or over the warning thresholds, with a level field."""
        out = []
        for b in self.list_batteries():
            if b["cycles"] > BATTERY_ALERT_CYCLES:
                out.append({**b, "level": "red"})
            elif b["cycles"] > BATTERY_WARN_CYCLES:
                out.append({**b, "level": "amber"})
        return out

    def maintenance_due(self) -> list[dict]:
        """Maintenance entries whose next-due date is within 14 days (or overdue)."""
        cutoff = (date.today() + timedelta(days=MAINTENANCE_DUE_SOON_DAYS)).isoformat()
        return self._rows(
            """SELECT m.*, a.name AS aircraft_name
               FROM maintenance m JOIN aircraft a ON a.id = m.aircraft_id
               WHERE m.next_due IS NOT NULL AND m.next_due != '' AND m.next_due <= ?
               ORDER BY m.next_due""",
            (cutoff,),
        )


def format_minutes(minutes: float) -> str:
    """73.5 -> '1h 14m'."""
    total = int(round(minutes))
    h, m = divmod(total, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"
