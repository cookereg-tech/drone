"""Filesystem locations for application data.

The database (and window-state settings) live in a "data" folder next to
the executable when frozen with PyInstaller, or next to the project root
when running from source.
"""

import sys
from pathlib import Path


def app_root() -> Path:
    """Directory the application runs from (exe dir when frozen)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # main.py sits at the project root, one level above this package.
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    d = app_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def database_path() -> Path:
    return data_dir() / "flightdeck.db"


def settings_path() -> Path:
    return data_dir() / "settings.ini"
