"""Loading and saving the data file."""
from pathlib import Path
import json
import os
import sys

DATA = Path(os.environ.get("IRONLOG_DATA", Path.home() / ".ironlog.json"))

def load():
    d = {"unit": "kg", "rest": 90, "workouts": [], "routines": {}, "custom": {}, "body": [], "active": None}
    if DATA.exists():
        try:
            d.update(json.loads(DATA.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            sys.exit(f"Can't read {DATA}. Fix or move it; refusing to overwrite your history.")
    return d

def save():
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=1), encoding="utf-8")
    tmp.replace(DATA)

db = load()
