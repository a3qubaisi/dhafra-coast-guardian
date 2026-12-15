"""Example reports for the public demo, so a visitor never opens an empty map.

They load only when the reports table is empty and the app runs on Render (or SEED_DEMO=1).
Each one is marked as an example on the map, earns no points and is not counted as a reporter.
"""
import os
from datetime import datetime, timedelta, timezone

from . import db

SAMPLES = [  # real places on the Al Dhafra coast
    (24.0989, 53.4436, "waste", 2, "open", 1, "Plastic bottles and old fishing nets along Mirfa beach.",
     "علب بلاستيك وشباك صيد قديمة على شاطئ المرفأ."),
    (24.1150, 52.7320, "oil", 3, "in_progress", 2, "Dark oil patch on the shore near Ruwais.",
     "بقعة زيت داكنة على الساحل قرب الرويس."),
    (24.1890, 52.6150, "wildlife", 3, "open", 0, "Injured sea turtle on the beach at Jebel Dhanna.",
     "سلحفاة بحرية مصابة على شاطئ جبل الظنة."),
    (24.3120, 52.6050, "waste", 1, "cleaned", 4, "Picnic rubbish left on Sir Bani Yas shore — cleaned by volunteers.",
     "مخلفات رحلة على ساحل صير بني ياس، نظفها المتطوعون."),
    (24.4800, 52.3100, "wildlife", 2, "open", 1, "Many dead fish washed up on Dalma Island.",
     "أسماك نافقة كثيرة على شاطئ جزيرة دلما."),
    (24.0820, 53.5350, "waste", 2, "cleaned", 6, "Construction waste dumped near Al Mughairah beach — removed.",
     "مخلفات بناء قرب شاطئ المغيرة، تمت إزالتها."),
]


def wanted() -> bool:
    return bool(os.getenv("RENDER")) or os.getenv("SEED_DEMO") == "1"


def load() -> int:
    if not wanted():
        return 0
    with db.connect() as c:
        if c.execute("SELECT COUNT(*) FROM reports").fetchone()[0]:
            return 0
        today = datetime.now(timezone.utc)
        for lat, lon, cat, sev, status, days, en, ar in SAMPLES:
            when = (today - timedelta(days=days, hours=3)).isoformat(timespec="seconds")
            c.execute("INSERT INTO reports (created_at, reporter, text, category, severity, summary_en, summary_ar,"
                      " lat, lon, photo, status, updated_at) VALUES (?, 'sample', ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)",
                      (when, en, cat, sev, en, ar, lat, lon, status, when))
    return len(SAMPLES)
