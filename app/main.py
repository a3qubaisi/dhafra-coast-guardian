"""Dhafra Coast Guardian: WhatsApp reports of pollution and wildlife harm in Al Dhafra.

Flow: a resident sends a photo, voice note or text on WhatsApp -> AI classifies it ->
the bot asks for the location -> the report goes on the live map and nearby
volunteers who opted in (JOIN) get an alert -> responders mark it cleaned.
"""
import logging
import os
from pathlib import Path

from fastapi import FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from . import ai, db, whatsapp
from .dashboard import DASHBOARD_HTML

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Dhafra Coast Guardian")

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


def alert_volunteers(report: dict) -> int:
    """Message every opted-in volunteer about a new open report."""
    en, ar = ai.LABELS[report["category"]]
    link = f"https://maps.google.com/?q={report['lat']},{report['lon']}"
    body = (f"🚨 New report #{report['id']}: {en}\n{report['summary_en']}\n"
            f"بلاغ جديد: {ar}\n{report['summary_ar']}\n📍 {link}")
    sent = 0
    for phone in db.volunteer_phones():
        if whatsapp.send_message(phone, body):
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
    reporter = db.hash_phone(From)
    text = (Body or "").strip()
    command = text.upper()

    if command in ("JOIN", "انضمام"):
        db.add_volunteer(From)
        return xml("Thank you for volunteering! You'll get alerts about new reports. "
                   "Send STOP to leave.\nشكراً لتطوعك! ستصلك تنبيهات البلاغات الجديدة. "
                   "أرسل إيقاف للخروج.")
    if command in ("STOP", "إيقاف"):
        db.remove_volunteer(From)
        return xml("You've left the volunteer list.\nتم إخراجك من قائمة المتطوعين.")
    if command in ("HELP", "HI", "HELLO", "مساعدة", "مرحبا", "السلام عليكم"):
        return xml(HELP_TEXT)

    # A shared location completes the reporter's latest report.
    if Latitude is not None and Longitude is not None:
        pending = db.awaiting_report(reporter)
        if pending is None:
            return xml("Please send a photo or description of the problem first, then "
                       "your location.\nأرسل صورة أو وصف المشكلة أولاً، ثم موقعك.")
        db.add_location(pending["id"], Latitude, Longitude)
        report = dict(pending) | {"lat": Latitude, "lon": Longitude}
        db.set_alerted(pending["id"], alert_volunteers(report))
        map_link = f"\n{base_url()}/" if base_url() else ""
        return xml(f"✅ Report #{pending['id']} is on the map. Thank you for protecting "
                   f"Al Dhafra!\n✅ تم تسجيل البلاغ رقم {pending['id']} على الخريطة. "
                   f"شكراً لحمايتك الظفرة!{map_link}")

    image, image_type = None, None
    if NumMedia and MediaUrl0:
        try:
            media = whatsapp.fetch_media(MediaUrl0)
        except Exception as exc:
            logging.warning("Could not download media: %s", exc)
            media = b""
        ctype = MediaContentType0 or ""
        if ctype.startswith("audio"):
            spoken = ai.transcribe(media, ctype)
            text = f"{text} {spoken}".strip()
        elif ctype.startswith("image") and media:
            image, image_type = media, ctype

    if not text and image is None:
        return xml(HELP_TEXT)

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
    return xml(reply)


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return DASHBOARD_HTML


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
    if not expected or x_admin_token != expected:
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
    return {"ok": True, "ai": bool(os.getenv("OPENAI_API_KEY"))}
