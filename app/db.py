"""SQLite storage. Phone numbers of reporters are stored only as salted hashes."""
import hashlib
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    reporter TEXT NOT NULL,
    text TEXT,
    category TEXT NOT NULL,
    severity INTEGER NOT NULL,
    summary_en TEXT,
    summary_ar TEXT,
    lat REAL,
    lon REAL,
    photo TEXT,
    status TEXT NOT NULL,
    volunteers_alerted INTEGER DEFAULT 0,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS volunteers (
    phone TEXT PRIMARY KEY,
    joined_at TEXT NOT NULL
);
"""

STATUSES = ("awaiting_location", "open", "in_progress", "cleaned", "dismissed")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db_path() -> str:
    return os.getenv("DATABASE_PATH", "data/coast.db")


def hash_phone(phone: str) -> str:
    salt = os.getenv("PHONE_SALT", "change-me")
    return hashlib.sha256((salt + phone).encode()).hexdigest()[:16]


@contextmanager
def connect():
    path = db_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_report(reporter: str, text: str, result: dict, photo: str | None) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO reports (created_at, reporter, text, category, severity, summary_en,"
            " summary_ar, photo, status) VALUES (?,?,?,?,?,?,?,?, 'awaiting_location')",
            (now(), reporter, text, result["category"], result["severity"],
             result["summary_en"], result["summary_ar"], photo),
        )
        return cur.lastrowid


def set_photo(report_id: int, photo: str) -> None:
    with connect() as c:
        c.execute("UPDATE reports SET photo=? WHERE id=?", (photo, report_id))


def awaiting_report(reporter: str):
    with connect() as c:
        return c.execute(
            "SELECT * FROM reports WHERE reporter=? AND status='awaiting_location'"
            " ORDER BY id DESC LIMIT 1", (reporter,)).fetchone()


def add_location(report_id: int, lat: float, lon: float) -> None:
    with connect() as c:
        c.execute("UPDATE reports SET lat=?, lon=?, status='open', updated_at=? WHERE id=?",
                  (lat, lon, now(), report_id))


def set_alerted(report_id: int, count: int) -> None:
    with connect() as c:
        c.execute("UPDATE reports SET volunteers_alerted=? WHERE id=?", (count, report_id))


def set_status(report_id: int, status: str) -> bool:
    if status not in STATUSES:
        return False
    with connect() as c:
        cur = c.execute("UPDATE reports SET status=?, updated_at=? WHERE id=?",
                        (status, now(), report_id))
        return cur.rowcount == 1


def has_reported_before(reporter: str) -> bool:
    with connect() as c:
        return c.execute("SELECT 1 FROM reports WHERE reporter=? LIMIT 1",
                         (reporter,)).fetchone() is not None


def list_reports(include_awaiting: bool = False) -> list[dict]:
    query = "SELECT * FROM reports"
    if not include_awaiting:
        query += " WHERE status != 'awaiting_location'"
    with connect() as c:
        rows = c.execute(query + " ORDER BY id DESC").fetchall()
    return [{k: r[k] for k in r.keys() if k != "reporter"} for r in rows]


def stats() -> dict:
    with connect() as c:
        rows = c.execute(
            "SELECT status, COUNT(*) n FROM reports WHERE status != 'awaiting_location'"
            " GROUP BY status").fetchall()
        reporters = c.execute(
            "SELECT COUNT(DISTINCT reporter) FROM reports").fetchone()[0]
        vols = c.execute("SELECT COUNT(*) FROM volunteers").fetchone()[0]
    by_status = {r["status"]: r["n"] for r in rows}
    return {"reports": sum(by_status.values()), "by_status": by_status,
            "reporters": reporters, "volunteers": vols}


def add_volunteer(phone: str) -> bool:
    with connect() as c:
        cur = c.execute("INSERT OR IGNORE INTO volunteers (phone, joined_at) VALUES (?,?)",
                        (phone, now()))
        return cur.rowcount == 1


def remove_volunteer(phone: str) -> None:
    with connect() as c:
        c.execute("DELETE FROM volunteers WHERE phone=?", (phone,))


def volunteer_phones() -> list[str]:
    with connect() as c:
        return [r["phone"] for r in c.execute("SELECT phone FROM volunteers").fetchall()]
