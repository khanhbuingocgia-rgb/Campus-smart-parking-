"""SQLite storage. Parking updates and their event records commit together."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path

from parking_logic import Lot, ParkingError, next_occupancy

DB_PATH = Path(__file__).resolve().parent / "data" / "parking.db"

# Fictional parking areas, positions and counts for the class demonstration.
SAMPLE_LOTS = [
    (1, "Parking Area A", "North Campus", 25.0194, 121.5363, 40, 26),
    (2, "Parking Area B", "Central Campus", 25.0177, 121.5382, 30, 30),
    (3, "Parking Area C", "South Campus", 25.0159, 121.5374, 50, 11),
]


def now() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def connect(path=DB_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=DB_PATH) -> None:
    with closing(connect(path)) as conn, conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS lots (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            zone TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            capacity INTEGER NOT NULL CHECK(capacity > 0),
            occupied INTEGER NOT NULL CHECK(occupied BETWEEN 0 AND capacity),
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER NOT NULL REFERENCES lots(id),
            kind TEXT NOT NULL CHECK(kind IN ('ENTRY', 'EXIT', 'ADJUST')),
            ts TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            before_count INTEGER NOT NULL,
            after_count INTEGER NOT NULL
        );
        """)
        conn.executemany("""
            INSERT OR IGNORE INTO lots
            (id, name, zone, lat, lon, capacity, occupied, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [(*lot, now()) for lot in SAMPLE_LOTS])


def get_lots(path=DB_PATH) -> list[Lot]:
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT * FROM lots ORDER BY id").fetchall()
        return [Lot(**dict(row)) for row in rows]


def apply_event(lot_id: int, kind: str, adjustment: int | None = None,
                note: str = "", path=DB_PATH) -> Lot:
    with closing(connect(path)) as conn, conn:
        # Reserve a write transaction before reading the current occupancy.
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM lots WHERE id = ?", (lot_id,)).fetchone()
        if row is None:
            raise ParkingError("Parking area was not found.")
        before = row["occupied"]
        after = next_occupancy(row["capacity"], before, kind, adjustment)
        ts = now()
        conn.execute("UPDATE lots SET occupied = ?, updated_at = ? WHERE id = ?",
                     (after, ts, lot_id))
        conn.execute("""
            INSERT INTO events
            (lot_id, kind, ts, note, before_count, after_count)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (lot_id, kind, ts, note.strip(), before, after))
        updated = conn.execute("SELECT * FROM lots WHERE id = ?", (lot_id,)).fetchone()
        return Lot(**dict(updated))


def get_events(path=DB_PATH) -> list[dict]:
    with closing(connect(path)) as conn:
        return [dict(row) for row in conn.execute("""
            SELECT e.id, l.name AS parking_area, e.kind AS action,
                   e.before_count, e.after_count, e.ts AS timestamp, e.note
            FROM events e JOIN lots l ON l.id = e.lot_id
            ORDER BY e.id DESC
        """).fetchall()]
