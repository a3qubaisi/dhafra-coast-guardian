"""Dhafra Coast Guardian: WhatsApp/Telegram reports of pollution and wildlife harm in Al Dhafra.

Flow: a resident sends a photo, voice note or text on WhatsApp -> AI classifies it ->
the bot asks for the location -> the report goes on the live map and nearby
volunteers who opted in (JOIN) get an alert -> responders mark it cleaned.
"""
import hmac
import io
import logging
import os
import re
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response

from fastapi.concurrency import run_in_threadpool

from . import ai, db, pwa, telegram, whatsapp
from .app_page import APP_HTML
from .leaderboard_page import LEADERBOARD_HTML
from .dashboard import DASHBOARD_HTML
from .home_page import HOME_HTML

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Dhafra Coast Guardian")
pwa.register(app, name="Dhafra Coast Guardian · حارس ساحل الظفرة", short="Coast Guardian",
             description="Report waste, oil and harmed wildlife in Al Dhafra in seconds.",
             color="#0b5d6b", background="#f4ead7", start_url="/app", shell=["/app", "/", "/map"], version="v3")

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    # the app needs the camera, the microphone (voice notes) and GPS (where the problem is)
    response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(self), geolocation=(self)")
    return response


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    return (forwarded.split(",")[0].strip() if forwarded else "") or (request.client.host if request.client else "?")


class Limiter:
    """Small in-memory rate limit per visitor: at most `count` actions every `seconds`."""

    def __init__(self, count: int, seconds: int):
        self.count, self.seconds, self.hits, self.lock = count, seconds, defaultdict(deque), threading.Lock()

    def check(self, key: str) -> None:
        if os.getenv("RATE_LIMITS", "on") == "off":
            return
        now = time.monotonic()
        with self.lock:
            hits = self.hits[key]
            while hits and now - hits[0] > self.seconds:
                hits.popleft()
            if len(hits) >= self.count:
                raise HTTPException(status_code=429, detail="Too many requests, please wait a few minutes")
            hits.append(now)


LIMIT_REPORT = Limiter(20, 600)     # reports from the app per visitor
LIMIT_HERO = Limiter(30, 600)       # leaderboard name changes
LIMIT_ADMIN = Limiter(10, 600)      # wrong responder tokens


def clean_image(data: bytes) -> tuple[bytes, str] | None:
    """Only real photos get stored. Re-saving drops hidden data (phone model, time, the photo's own GPS)."""
    try:
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((1600, 1600))
            out = io.BytesIO()
            im.convert("RGB").save(out, "JPEG", quality=86)
            return out.getvalue(), "image/jpeg"
    except Exception:
        return None


LEAFLET = Path(__file__).parent / "static" / "leaflet"
LEAFLET_FILES = {"leaflet.js": "application/javascript", "leaflet.css": "text/css",
                 "images/marker-icon.png": "image/png", "images/marker-icon-2x.png": "image/png",
                 "images/marker-shadow.png": "image/png", "images/layers.png": "image/png",
                 "images/layers-2x.png": "image/png"}


@app.get("/leaflet/{name:path}", include_in_schema=False)
def leaflet_file(name: str):
    """The map library, served by the app itself so the map works on a weak connection."""
    if name not in LEAFLET_FILES:
        raise HTTPException(status_code=404)
    return FileResponse(LEAFLET / name, media_type=LEAFLET_FILES[name],
                        headers={"Cache-Control": "public, max-age=2592000"})


MAX_PHOTO = 10 * 1024 * 1024
MAX_AUDIO = 10 * 1024 * 1024

PRIVACY_NOTE = (
    "We keep only the photo, description and location of the problem. Your number is "
    "never shown on the map. Please don't photograph people's faces.\n"
    "نحفظ فقط صورة المشكلة ووصفها وموقعها، ولا يظهر رقمك على الخريطة. "
    "يرجى عدم تصوير وجوه الناس."
)

HELP_TEXT = (
    "Dhafra Coast Guardian 🌊\n"
    "Send a photo, voice note or message about waste, oil or harmed wildlife, then share "
    "your location.\nSend JOIN to volunteer for clean-ups, STOP to leave.\n\n"
    "حارس ساحل الظفرة 🌊\n"
    "أرسل صورة أو رسالة صوتية أو نص عن نفايات أو بقعة زيت أو حيوان مصاب، ثم شارك موقعك.\n"
    "أرسل انضمام للتطوع في حملات التنظيف، أو إيقاف للخروج."
)


def media_dir() -> Path:
    path = Path(os.getenv("MEDIA_DIR", "data/media"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def base_url() -> str:
    return os.getenv("PUBLIC_BASE_URL", "").rstrip("/")


def xml(message: str) -> Response:
    return Response(content=whatsapp.twiml(message), media_type="application/xml")


def send_to(recipient: str, body: str) -> bool:
    """Send a message on the channel the recipient used (WhatsApp or Telegram)."""
    if recipient.startswith("telegram:"):
        return telegram.send_message(recipient.split(":", 1)[1], body)
    return whatsapp.send_message(recipient, body)


def alert_volunteers(report: dict) -> int:
    """Message every opted-in volunteer about a new open report."""
    en, ar = ai.LABELS[report["category"]]
    link = f"https://maps.google.com/?q={report['lat']},{report['lon']}"
    body = (f"🚨 New report #{report['id']}: {en}\n{report['summary_en']}\n"
            f"بلاغ جديد: {ar}\n{report['summary_ar']}\n📍 {link}")
    sent = 0
    for phone in db.volunteer_phones():
        if send_to(phone, body):
            sent += 1
    return sent


async def check_signature(request: Request) -> None:
    token = os.getenv("TWILIO_AUTH_TOKEN")
    if not token or os.getenv("VALIDATE_TWILIO_SIGNATURE", "1") == "0" or not base_url():
        return
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not whatsapp.valid_signature(base_url() + "/whatsapp", params,
                                    request.headers.get("X-Twilio-Signature", ""), token):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")


def process(sender: str, text: str = "", media: bytes = b"", ctype: str = "",
            lat: float | None = None, lon: float | None = None) -> str:
    """Handle one incoming message from any channel and return the reply text."""
    reporter = db.hash_phone(sender)
    text = (text or "").strip()
    command = text.upper().lstrip("/")

    if command in ("JOIN", "انضمام"):
        db.add_volunteer(sender)
        return ("Thank you for volunteering! You'll get alerts about new reports. "
                "Send STOP to leave.\nشكراً لتطوعك! ستصلك تنبيهات البلاغات الجديدة. "
                "أرسل إيقاف للخروج.")
    if command in ("STOP", "إيقاف"):
        db.remove_volunteer(sender)
        return "You've left the volunteer list.\nتم إخراجك من قائمة المتطوعين."
    if command in ("HELP", "HI", "HELLO", "START", "مساعدة", "مرحبا", "السلام عليكم"):
        return HELP_TEXT

    # A shared location completes the reporter's latest report.
    if lat is not None and lon is not None:
        pending = db.awaiting_report(reporter)
        if pending is None:
            return ("Please send a photo or description of the problem first, then "
                    "your location.\nأرسل صورة أو وصف المشكلة أولاً، ثم موقعك.")
        db.add_location(pending["id"], lat, lon)
        report = dict(pending) | {"lat": lat, "lon": lon}
        db.set_alerted(pending["id"], alert_volunteers(report))
        map_link = f"\n{base_url()}/" if base_url() else ""
        return (f"✅ Report #{pending['id']} is on the map. Thank you for protecting "
                f"Al Dhafra!\n✅ تم تسجيل البلاغ رقم {pending['id']} على الخريطة. "
                f"شكراً لحمايتك الظفرة!{map_link}")

    image, image_type = None, None
    if media:
        if ctype.startswith("audio"):
            text = f"{text} {ai.transcribe(media, ctype)}".strip()
        elif ctype.startswith("image"):
            cleaned = clean_image(media)
            if cleaned is not None:
                image, image_type = cleaned

    if not text and image is None:
        return HELP_TEXT

    first_time = not db.has_reported_before(reporter)
    result = ai.classify(text, image, image_type or "image/jpeg")
    report_id = db.create_report(reporter, text, result, None)
    if image is not None:
        ext = "png" if "png" in (image_type or "") else "jpg"
        name = f"{report_id}.{ext}"
        (media_dir() / name).write_bytes(image)
        db.set_photo(report_id, name)

    en, ar = ai.LABELS[result["category"]]
    reply = (f"Got it: {en}.\n{result['summary_en']}\n📍 Now share your location "
             f"(📎 > Location).\n\nوصلنا: {ar}.\n{result['summary_ar']}\n"
             f"📍 شارك موقعك الآن (📎 > الموقع).")
    if first_time:
        reply += "\n\n" + PRIVACY_NOTE
    return reply


@app.post("/whatsapp")
async def incoming(
    request: Request,
    From: str = Form(...),
    Body: str = Form(""),
    NumMedia: int = Form(0),
    MediaUrl0: str = Form(None),
    MediaContentType0: str = Form(None),
    Latitude: float = Form(None),
    Longitude: float = Form(None),
):
    await check_signature(request)
    media = b""
    if NumMedia and MediaUrl0:
        try:
            media = await run_in_threadpool(whatsapp.fetch_media, MediaUrl0)
        except Exception as exc:
            logging.warning("Could not download media: %s", exc)
    reply = await run_in_threadpool(process, From, Body, media, MediaContentType0 or "",
                                    Latitude, Longitude)
    return xml(reply)


@app.post("/telegram")
async def telegram_update(request: Request):
    if not telegram.valid_secret(request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")):
        raise HTTPException(status_code=403, detail="Invalid Telegram secret")
    parsed = telegram.parse_message(await request.json())
    if parsed is None:
        return {"ok": True}
    chat_id, text, file_id, ctype, lat, lon, _user = parsed
    media = b""
    if file_id:
        try:
            media = await run_in_threadpool(telegram.download, file_id)
        except Exception as exc:
            logging.warning("Could not download Telegram file: %s", exc)
    reply = await run_in_threadpool(process, f"telegram:{chat_id}", text, media, ctype, lat, lon)
    await run_in_threadpool(telegram.send_message, chat_id, reply, "share your location" in reply)
    return {"ok": True}


@app.on_event("startup")
def restore_saved_copy() -> None:
    """Runs first: on a fresh disk, bring back the database and photos from the saved copy."""
    from . import backup
    backup.restore("coast", Path(db.db_path()), media_dir())


@app.on_event("startup")
def load_samples() -> None:
    from . import restore, samples
    samples.load()
    restore.load(media_dir())


@app.on_event("startup")
def connect_telegram() -> None:
    if base_url():
        telegram.set_webhook(base_url() + "/telegram")


def create_located_report(reporter: str, text: str, image: bytes | None, image_type: str,
                          lat: float, lon: float) -> dict:
    """Create a complete report in one step (used by the app, which sends GPS directly)."""
    result = ai.classify(text, image, image_type)
    report_id = db.create_report(reporter, text, result, None)
    if image:
        name = f"{report_id}.{'png' if 'png' in image_type else 'jpg'}"
        (media_dir() / name).write_bytes(image)
        db.set_photo(report_id, name)
    db.add_location(report_id, lat, lon)
    report = {"id": report_id, "lat": lat, "lon": lon, **result}
    db.set_alerted(report_id, alert_volunteers(report))
    return report


@app.get("/app", response_class=HTMLResponse)
def mobile_app():
    return APP_HTML


@app.post("/api/report")
async def api_report(
    request: Request,
    device_id: str = Form(...),
    lat: float = Form(...),
    lon: float = Form(...),
    text: str = Form(""),
    photo: UploadFile | None = File(None),
    audio: UploadFile | None = File(None),
):
    LIMIT_REPORT.check(client_ip(request))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=400, detail="Invalid location")
    if not 8 <= len(device_id) <= 64:
        raise HTTPException(status_code=400, detail="Invalid device")
    image, image_type = None, "image/jpeg"
    if photo is not None:
        image = await photo.read(MAX_PHOTO + 1)
        if len(image) > MAX_PHOTO:
            raise HTTPException(status_code=413, detail="Photo too large")
        image_type = photo.content_type or "image/jpeg"
        if not image_type.startswith("image"):
            raise HTTPException(status_code=400, detail="Photo must be an image")
        if image:
            cleaned = await run_in_threadpool(clean_image, image)
            if cleaned is None:
                raise HTTPException(status_code=400, detail="Photo must be an image")
            image, image_type = cleaned
        image = image or None
    text = (text or "").strip()[:1000]
    if audio is not None:
        sound = await audio.read(MAX_AUDIO + 1)
        if len(sound) > MAX_AUDIO:
            raise HTTPException(status_code=413, detail="Voice note too long")
        if sound:
            spoken = await run_in_threadpool(ai.transcribe, sound, audio.content_type or "audio/webm")
            text = f"{text} {spoken}".strip()
    if not text and not image:
        raise HTTPException(status_code=400, detail="Send a photo, voice note or description")
    reporter = db.hash_phone(f"app:{device_id}")
    report = await run_in_threadpool(create_located_report, reporter, text, image, image_type,
                                     lat, lon)
    return {**report, "hero": await run_in_threadpool(db.my_score, reporter)}


# ---------------------------------------------------------------------------
# Leaderboard: أبطال الظفرة

_NAME_OK = re.compile(r"^[\w\u0600-\u06FF .'-]+$")


def clean_hero_name(raw: str) -> str:
    name = " ".join(str(raw or "").split())
    if not name:
        return ""
    if not 2 <= len(name) <= 24 or not _NAME_OK.match(name) or "_" in name:
        raise HTTPException(status_code=400, detail="Name: 2-24 letters, numbers or spaces")
    if sum(ch.isdigit() for ch in name) >= 5:   # no phone numbers on a public board
        raise HTTPException(status_code=400, detail="Please don't use a phone number as your name")
    return name


def app_reporter(device_id) -> str:
    device_id = str(device_id or "")
    if not 8 <= len(device_id) <= 64:
        raise HTTPException(status_code=400, detail="Invalid device")
    return db.hash_phone(f"app:{device_id}")


@app.get("/leaderboard", response_class=HTMLResponse)
def leaderboard_page():
    return LEADERBOARD_HTML


@app.get("/api/leaderboard")
def api_leaderboard(period: str = "month"):
    if period not in ("month", "all"):
        raise HTTPException(status_code=400, detail="period must be month or all")
    return db.leaderboard(period)


@app.post("/api/me")
async def api_me(request: Request):
    body = await request.json()
    return db.my_score(app_reporter(body.get("device_id")))


@app.post("/api/hero")
async def api_hero(request: Request):
    LIMIT_HERO.check(client_ip(request))
    body = await request.json()
    reporter = app_reporter(body.get("device_id"))
    name = clean_hero_name(body.get("name", ""))
    if not db.set_hero_name(reporter, name or None):
        raise HTTPException(status_code=409, detail="This name is taken")
    if "phone" in body and name:
        raw = str(body.get("phone") or "").strip()
        phone = prize_phone(raw) if raw else None
        if raw and phone is None:
            raise HTTPException(status_code=400, detail="Enter a valid phone number for prizes")
        db.set_hero_contact(reporter, phone)
    return db.my_score(reporter)


def prize_phone(raw: str) -> str | None:
    """UAE mobile in any common form (05x…, 5x…, 9715x…, +9715x…) → +9715x…; other countries with +."""
    digits = re.sub(r"[^\d+]", "", raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
    plus, digits = digits.startswith("+"), digits.lstrip("+")
    if digits.startswith("00"):
        plus, digits = True, digits[2:]
    if re.fullmatch(r"05\d{8}", digits):
        return "+971" + digits[1:]
    if re.fullmatch(r"5\d{8}", digits):
        return "+971" + digits
    if re.fullmatch(r"9715\d{8}", digits):
        return "+" + digits
    if plus and re.fullmatch(r"[1-9]\d{7,14}", digits):
        return "+" + digits
    return None


@app.get("/api/admin/winners")
def api_winners(request: Request, period: str = "month", x_admin_token: str = Header(None)):
    """Prize winners with their contact numbers: responder token only."""
    expected = os.getenv("ADMIN_TOKEN")
    if not expected or not hmac.compare_digest(str(x_admin_token or ""), expected):
        LIMIT_ADMIN.check(client_ip(request))
        raise HTTPException(status_code=401, detail="Admin token required")
    if period not in ("month", "all"):
        raise HTTPException(status_code=400, detail="period must be month or all")
    return {"period": period, "winners": db.winners(period)}


@app.get("/", response_class=HTMLResponse)
def home():
    return HOME_HTML


@app.get("/map", response_class=HTMLResponse)
def dashboard():
    return DASHBOARD_HTML


@app.get("/hero-{width}.webp", include_in_schema=False)
def hero_image(width: int):
    path = Path(__file__).parent / "static" / f"hero-{width}.webp"
    if width not in (756, 1344) or not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type="image/webp", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/api/reports")
def api_reports():
    return db.list_reports()


@app.get("/api/stats")
def api_stats():
    return db.stats()


@app.post("/api/reports/{report_id}/status")
async def update_status(report_id: int, request: Request,
                        x_admin_token: str = Header(None)):
    expected = os.getenv("ADMIN_TOKEN")
    if not expected or not hmac.compare_digest(str(x_admin_token or ""), expected):
        LIMIT_ADMIN.check(client_ip(request))
        raise HTTPException(status_code=401, detail="Admin token required")
    payload = await request.json()
    if not db.set_status(report_id, str(payload.get("status", ""))):
        raise HTTPException(status_code=400, detail="Unknown report or status")
    return {"ok": True}


@app.get("/media/{name}")
def media(name: str):
    path = (media_dir() / name).resolve()
    if path.parent != media_dir().resolve() or not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path)


@app.get("/health")
def health():
    from . import backup
    return {"ok": True, "ai": bool(os.getenv("OPENAI_API_KEY")), "backup": backup.status()}


@app.on_event("startup")
def keep_saved_copy() -> None:
    from . import backup
    backup.start("coast", Path(db.db_path()), media_dir())


@app.on_event("shutdown")
def save_before_stop() -> None:
    from . import backup
    backup.save("coast", Path(db.db_path()), media_dir())


@app.on_event("startup")
def keep_awake() -> None:
    """Render's free plan stops the server after 15 quiet minutes and its disk is wiped, so the
    sellers' products and reports would be lost. A light request to our own address every
    10 minutes keeps it running. Turn it off with KEEP_AWAKE=off."""
    url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not url or os.getenv("KEEP_AWAKE", "on") == "off":
        return

    def loop() -> None:
        import httpx
        while True:
            time.sleep(600)
            try:
                httpx.get(url + "/health", timeout=20)
            except Exception:
                pass

    threading.Thread(target=loop, name="keep-awake", daemon=True).start()
