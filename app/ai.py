"""AI understanding of reports: voice to text, and photo/text to a category.

Uses OpenAI when OPENAI_API_KEY is set. Without a key it falls back to simple
Arabic/English keyword rules, so the app still works offline and in tests.
"""
import base64
import io
import json
import logging
import os

log = logging.getLogger(__name__)

CATEGORIES = ("waste", "oil", "wildlife", "visual", "other")

LABELS = {
    "waste": ("Waste / litter", "نفايات / مخلفات"),
    "oil": ("Oil or chemical sheen", "بقعة زيت أو مواد كيميائية"),
    "wildlife": ("Wildlife or mangroves at risk", "حياة برية أو قرم في خطر"),
    "visual": ("Visual pollution (eyesore)", "تشويه منظر"),
    "other": ("Other environmental issue", "مشكلة بيئية أخرى"),
}

KEYWORDS = {
    "oil": ["oil", "sheen", "tar", "fuel", "diesel", "chemical",
            "زيت", "نفط", "قار", "ديزل", "مواد كيميائية", "بقعة"],
    "wildlife": ["turtle", "bird", "dolphin", "dugong", "fish", "animal", "mangrove",
                 "gazelle", "oryx", "dead", "injured", "سلحفاة", "سلاحف", "طيور", "طير",
                 "دلفين", "أطوم", "سمك", "حيوان", "قرم", "غزال", "مها", "ميت", "مصاب"],
    "waste": ["waste", "trash", "rubbish", "litter", "plastic", "bottle", "garbage", "net",
              "نفايات", "زبالة", "قمامة", "مخلفات", "بلاستيك", "علب", "قوارير", "شباك"],
    "visual": ["eyesore", "graffiti", "abandoned", "derelict", "ugly", "visual", "vandal",
               "تشويه", "تشوه", "منظر", "منضر", "بصري", "مهجور", "مهجورة", "خرابة", "خربان",
               "متهالك", "متهالكة", "كتابات", "رسومات على", "مكسور", "مكسورة"],
}

SYSTEM_PROMPT = (
    "You classify environmental reports from Al Dhafra, Abu Dhabi (beaches, islands, "
    "mangroves, desert, campsites). Reply with JSON only: "
    '{"category": one of ["waste","oil","wildlife","visual","other"] ("visual" = visual pollution: eyesores, abandoned or broken structures, graffiti, overflowing or ugly bins), '
    '"severity": 1 (minor), 2 (needs action soon) or 3 (urgent, spreading or animals at risk), '
    '"summary_en": one short English sentence, "summary_ar": the same in Arabic}. '
    "Describe only what is in the report. Never identify people."
)


def _client():
    if not os.getenv("OPENAI_API_KEY"):
        return None
    from openai import OpenAI
    return OpenAI()


def audio_ext(content_type: str) -> str:
    """File extension Whisper understands, from e.g. 'audio/webm;codecs=opus'."""
    sub = (content_type or "").split(";")[0].split("/")[-1].strip().lower()
    return {"mpeg": "mp3", "x-m4a": "m4a", "aac": "m4a", "": "ogg"}.get(sub, sub)


def transcribe(audio: bytes, content_type: str = "audio/ogg") -> str:
    """Turn a WhatsApp voice note into text. Returns '' if AI is not configured."""
    client = _client()
    if client is None or not audio:
        return ""
    ext = audio_ext(content_type)
    buf = io.BytesIO(audio)
    buf.name = f"voice.{ext}"
    try:
        result = client.audio.transcriptions.create(
            model=os.getenv("OPENAI_TRANSCRIBE_MODEL", "whisper-1"), file=buf
        )
        return (result.text or "").strip()
    except Exception as exc:  # network or API error: keep the report anyway
        log.warning("Transcription failed: %s", exc)
        return ""


def keyword_classify(text: str) -> dict:
    """Offline fallback: pick a category from Arabic/English keywords."""
    lowered = (text or "").lower()
    category = "other"
    best = 0
    for cat in ("oil", "wildlife", "waste", "visual"):
        hits = sum(1 for word in KEYWORDS[cat] if word in lowered)
        if hits > best:
            category, best = cat, hits
    severity = 3 if category in ("oil", "wildlife") else 2 if category == "waste" else 1
    en, ar = LABELS[category]
    return {"category": category, "severity": severity,
            "summary_en": f"{en} reported.", "summary_ar": f"تم الإبلاغ عن: {ar}."}


def _clean(result: dict, text: str) -> dict:
    fallback = keyword_classify(text)
    category = result.get("category")
    if category not in CATEGORIES:
        category = fallback["category"]
    try:
        severity = int(result.get("severity", fallback["severity"]))
    except (TypeError, ValueError):
        severity = fallback["severity"]
    severity = min(3, max(1, severity))
    return {
        "category": category,
        "severity": severity,
        "summary_en": str(result.get("summary_en") or fallback["summary_en"])[:300],
        "summary_ar": str(result.get("summary_ar") or fallback["summary_ar"])[:300],
    }


def classify(text: str, image: bytes | None = None, image_type: str = "image/jpeg") -> dict:
    """Classify a report from its text and optional photo."""
    client = _client()
    if client is None:
        return keyword_classify(text)
    content = [{"type": "text", "text": text or "(no text, photo only)"}]
    if image:
        data = base64.b64encode(image).decode()
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:{image_type};base64,{data}"}})
    try:
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            response_format={"type": "json_object"},
            messages=[{"role": "system", "content": SYSTEM_PROMPT},
                      {"role": "user", "content": content}],
            temperature=0,
        )
        return _clean(json.loads(resp.choices[0].message.content or "{}"), text)
    except Exception as exc:
        log.warning("AI classification failed, using keywords: %s", exc)
        return keyword_classify(text)
