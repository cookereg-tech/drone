"""FlightDeck - Drone Flight Logbook.

Entry point. Run with `python main.py` or package with PyInstaller (see build.bat).
"""

from flightdeck.app import run


if __name__ == "__main__":
    raise SystemExit(run())
