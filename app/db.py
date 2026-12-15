"""SQLite storage. Reporters are stored only as salted hashes; a hero may add a private prize-contact number (never shown publicly)."""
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
    return [{**{k: r[k] for k in r.keys() if k != "reporter"}, "sample": r["reporter"] == "sample"} for r in rows]


def stats() -> dict:
    with connect() as c:
        rows = c.execute(
            "SELECT status, COUNT(*) n FROM reports WHERE status != 'awaiting_location'"
            " GROUP BY status").fetchall()
        reporters = c.execute(
            "SELECT COUNT(DISTINCT reporter) FROM reports WHERE reporter != 'sample'").fetchone()[0]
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


# ---------------------------------------------------------------------------
# Leaderboard ("أبطال الظفرة"): opt-in nicknames, points for useful reports.

HEROES_SCHEMA = """
CREATE TABLE IF NOT EXISTS heroes (
    reporter TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    name_key TEXT NOT NULL UNIQUE,
    joined_at TEXT NOT NULL
);
"""

POINTS_REPORT = 10      # every accepted report
POINTS_PHOTO = 5        # report came with a photo
POINTS_CLEANED = 10     # report led to a clean-up
DAILY_CAP = 5           # only the first 5 reports a day count (stops spamming)
LEVELS = [              # (minimum all-time points, Arabic, English, icon)
    (0, "مبتدئ", "Starter", "🌱"),
    (50, "حارس", "Guardian", "🛡️"),
    (150, "بطل", "Hero", "🏅"),
    (400, "أسطورة الظفرة", "Al Dhafra Legend", "👑"),
]


def _heroes(c):
    c.executescript(HEROES_SCHEMA)
    try:   # phone number so the organisers can reach prize winners; never shown publicly
        c.execute("ALTER TABLE heroes ADD COLUMN contact TEXT")
    except sqlite3.OperationalError:
        pass


def name_key(name: str) -> str:
    return " ".join(name.casefold().split())


def set_hero_name(reporter: str, name: str | None) -> bool:
    """Set or remove (name=None) a public nickname. False if another reporter has that name."""
    with connect() as c:
        _heroes(c)
        if not name:
            c.execute("DELETE FROM heroes WHERE reporter=?", (reporter,))
            return True
        taken = c.execute("SELECT reporter FROM heroes WHERE name_key=?", (name_key(name),)).fetchone()
        if taken and taken["reporter"] != reporter:
            return False
        c.execute("INSERT INTO heroes (reporter, name, name_key, joined_at) VALUES (?,?,?,?) "
                  "ON CONFLICT(reporter) DO UPDATE SET name=excluded.name, name_key=excluded.name_key",
                  (reporter, name, name_key(name), now()))
        return True


def set_hero_contact(reporter: str, contact: str | None) -> bool:
    """Private prize contact for someone on the heroes list. False if they have no name on the list."""
    with connect() as c:
        _heroes(c)
        return c.execute("UPDATE heroes SET contact=? WHERE reporter=?", (contact, reporter)).rowcount == 1


def hero_contact(reporter: str) -> str | None:
    with connect() as c:
        _heroes(c)
        row = c.execute("SELECT contact FROM heroes WHERE reporter=?", (reporter,)).fetchone()
        return row["contact"] if row else None


def winners(period: str = "month", limit: int = 10) -> list[dict]:
    """Top heroes with their private contact numbers, for the organisers only."""
    board = leaderboard(period, limit)["heroes"]
    with connect() as c:
        _heroes(c)
        contacts = {r["name"]: r["contact"] for r in c.execute("SELECT name, contact FROM heroes")}
    return [{**h, "contact": contacts.get(h["name"])} for h in board]


def hero_name(reporter: str) -> str | None:
    with connect() as c:
        _heroes(c)
        row = c.execute("SELECT name FROM heroes WHERE reporter=?", (reporter,)).fetchone()
        return row["name"] if row else None


def month_start() -> str:
    t = datetime.now(timezone.utc)
    return t.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")


def scores(since: str | None = None) -> dict[str, dict]:
    """reporter -> {points, reports}. Dismissed and unfinished reports earn nothing."""
    query = ("SELECT reporter, created_at, photo, status FROM reports "
             "WHERE status NOT IN ('awaiting_location','dismissed') AND reporter != 'sample'")
    args = ()
    if since:
        query += " AND created_at >= ?"
        args = (since,)
    with connect() as c:
        rows = c.execute(query + " ORDER BY id", args).fetchall()
    out: dict[str, dict] = {}
    per_day: dict[tuple, int] = {}
    for r in rows:
        day = (r["reporter"], r["created_at"][:10])
        per_day[day] = per_day.get(day, 0) + 1
        if per_day[day] > DAILY_CAP:
            continue
        s = out.setdefault(r["reporter"], {"points": 0, "reports": 0})
        s["reports"] += 1
        s["points"] += POINTS_REPORT + (POINTS_PHOTO if r["photo"] else 0) + \
            (POINTS_CLEANED if r["status"] == "cleaned" else 0)
    return out


def level(points: int) -> dict:
    current, nxt = LEVELS[0], None
    for i, lv in enumerate(LEVELS):
        if points >= lv[0]:
            current = lv
            nxt = LEVELS[i + 1] if i + 1 < len(LEVELS) else None
    return {"icon": current[3], "ar": current[1], "en": current[2],
            "next_at": nxt[0] if nxt else None, "next_ar": nxt[1] if nxt else None,
            "next_en": nxt[2] if nxt else None}


def _ranked(table: dict[str, dict]) -> list[tuple[str, dict]]:
    return sorted(table.items(), key=lambda kv: (-kv[1]["points"], -kv[1]["reports"], kv[0]))


def leaderboard(period: str = "month", limit: int = 50) -> dict:
    table = scores(month_start() if period == "month" else None)
    with connect() as c:
        _heroes(c)
        names = {r["reporter"]: r["name"] for r in c.execute("SELECT reporter, name FROM heroes")}
    alltime = scores() if period == "month" else table
    heroes, anonymous = [], 0
    for reporter, s in _ranked(table):
        if reporter not in names:
            anonymous += 1
            continue
        if len(heroes) < limit:
            heroes.append({"rank": len(heroes) + 1, "name": names[reporter], "points": s["points"],
                           "reports": s["reports"],
                           "level": level(alltime.get(reporter, s)["points"])})
    return {"period": period, "heroes": heroes, "anonymous": anonymous}


def my_score(reporter: str) -> dict:
    month, alltime = scores(month_start()), scores()
    named = set()
    with connect() as c:
        _heroes(c)
        named = {r["reporter"] for r in c.execute("SELECT reporter FROM heroes")}
    m = month.get(reporter, {"points": 0, "reports": 0})
    a = alltime.get(reporter, {"points": 0, "reports": 0})
    rank = None
    if reporter in named and m["points"] > 0:
        ranked = [r for r, _ in _ranked(month) if r in named]
        rank = ranked.index(reporter) + 1
    contact = hero_contact(reporter)
    return {"name": hero_name(reporter), "contact_hint": ("•••• " + contact[-4:]) if contact else None,
            "points_month": m["points"], "reports_month": m["reports"],
            "points_all": a["points"], "reports_all": a["reports"], "rank_month": rank,
            "level": level(a["points"])}
