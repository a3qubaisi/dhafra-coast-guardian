"""Testers' reports from 15 Dec 2026, kept here so a deploy on Render's free plan
(which wipes the disk) does not lose them. Loaded once, only into an empty database,
right after the sample reports, with the same numbers, places, times and photos."""
import shutil
from pathlib import Path

from . import ai, db, samples

HERE = Path(__file__).parent / "restore"

# (id, created_at, reporter, text, lat, lon, photo)
REPORTS = [
    (7, "2026-12-15T17:16:05+00:00", "restored-tester-7", "تشويه منضر", 23.658234472408573, 53.726499890958635, "7.jpg"),
    (8, "2026-12-15T17:41:43+00:00", "restored-tester-8", "تشويه منضر", 24.429066273533152, 54.395816321274864, "8.jpg"),
]
# public nicknames the testers chose (reporter → name)
HEROES = {"restored-tester-7": "Falah Alq", "restored-tester-8": "خلفان"}


def load(media_dir: Path) -> int:
    if not samples.wanted():
        return 0
    with db.connect() as c:
        if c.execute("SELECT COUNT(*) FROM reports WHERE reporter != 'sample'").fetchone()[0]:
            return 0
        if c.execute("SELECT COUNT(*) FROM reports WHERE id IN (%s)" % ",".join("?" * len(REPORTS)),
                     [r[0] for r in REPORTS]).fetchone()[0]:
            return 0
        media_dir.mkdir(parents=True, exist_ok=True)
        added = 0
        for rid, when, reporter, text, lat, lon, photo in REPORTS:
            src = HERE / photo
            if photo and src.exists():
                shutil.copyfile(src, media_dir / photo)
            else:
                photo = None
            r = ai.keyword_classify(text)
            c.execute("INSERT INTO reports (id, created_at, reporter, text, category, severity, summary_en, summary_ar,"
                      " lat, lon, photo, status, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?, 'open', ?)",
                      (rid, when, reporter, text, r["category"], r["severity"], r["summary_en"], r["summary_ar"],
                       lat, lon, photo, when))
            added += 1
    for reporter, name in HEROES.items():
        db.set_hero_name(reporter, name)
    return added
