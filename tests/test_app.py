import importlib

import pytest
from fastapi.testclient import TestClient

USER = "whatsapp:+971500000001"
VOLUNTEER = "whatsapp:+971500000002"


def real_jpeg(color=(30, 120, 140)) -> bytes:
    import io
    from PIL import Image
    out = io.BytesIO(); Image.new("RGB", (40, 30), color).save(out, "JPEG"); return out.getvalue()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("MEDIA_DIR", str(tmp_path / "media"))
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    for var in ("OPENAI_API_KEY", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    from app import main
    importlib.reload(main)
    return TestClient(main.app)


def send(client, **form):
    form.setdefault("From", USER)
    resp = client.post("/whatsapp", data=form)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/xml")
    return resp.text


def test_full_report_flow_with_volunteer_alert(client, monkeypatch):
    sent = []
    from app import main
    monkeypatch.setattr(main.whatsapp, "send_message",
                        lambda to, body: sent.append((to, body)) or True)

    assert "Thank you for volunteering" in send(client, From=VOLUNTEER, Body="JOIN")

    reply = send(client, Body="بقعة زيت على الشاطئ قرب الرويس")
    assert "Oil" in reply and "شارك موقعك" in reply
    assert "never shown on the map" in reply  # privacy note on first report

    assert client.get("/api/reports").json() == []  # not public until located

    reply = send(client, Latitude="24.11", Longitude="52.73")
    assert "Report #1" in reply

    reports = client.get("/api/reports").json()
    assert len(reports) == 1
    r = reports[0]
    assert r["category"] == "oil" and r["severity"] == 3 and r["status"] == "open"
    assert r["lat"] == 24.11 and r["volunteers_alerted"] == 1
    assert "reporter" not in r  # phone hash is never exposed
    assert sent and sent[0][0] == VOLUNTEER and "maps.google.com" in sent[0][1]

    stats = client.get("/api/stats").json()
    assert stats == {"reports": 1, "by_status": {"open": 1}, "reporters": 1, "volunteers": 1}


def test_second_report_has_no_privacy_note(client):
    send(client, Body="plastic bottles on the beach")
    send(client, Latitude="24.0", Longitude="52.0")
    reply = send(client, Body="more rubbish near the campsite")
    assert "Waste" in reply and "never shown" not in reply


def test_photo_report_is_saved_and_served(client, monkeypatch):
    from app import main
    monkeypatch.setattr(main.whatsapp, "fetch_media", lambda url: real_jpeg())
    send(client, Body="dead turtle", NumMedia="1", MediaUrl0="https://example/img",
         MediaContentType0="image/jpeg")
    send(client, Latitude="24.2", Longitude="53.1")
    r = client.get("/api/reports").json()[0]
    assert r["category"] == "wildlife" and r["photo"] == "1.jpg"
    assert client.get("/media/1.jpg").content[:2] == b"\xff\xd8"
    assert client.get("/media/../test.db").status_code == 404


def test_voice_note_is_transcribed(client, monkeypatch):
    from app import main
    monkeypatch.setattr(main.whatsapp, "fetch_media", lambda url: b"OggS")
    monkeypatch.setattr(main.ai, "transcribe", lambda audio, ctype: "في نفايات كثيرة")
    reply = send(client, NumMedia="1", MediaUrl0="https://example/a",
                 MediaContentType0="audio/ogg")
    assert "Waste" in reply


def test_location_without_report_asks_for_photo(client):
    assert "send a photo" in send(client, Latitude="24", Longitude="53")


def test_empty_message_returns_help(client):
    assert "JOIN" in send(client, Body="")
    assert "انضمام" in send(client, Body="مرحبا")


def test_stop_removes_volunteer(client):
    send(client, From=VOLUNTEER, Body="JOIN")
    send(client, From=VOLUNTEER, Body="STOP")
    assert client.get("/api/stats").json()["volunteers"] == 0


def test_status_update_requires_token(client):
    send(client, Body="waste")
    send(client, Latitude="24", Longitude="53")
    assert client.post("/api/reports/1/status", json={"status": "cleaned"}).status_code == 401
    ok = client.post("/api/reports/1/status", json={"status": "cleaned"},
                     headers={"X-Admin-Token": "secret"})
    assert ok.status_code == 200
    assert client.get("/api/reports").json()[0]["status"] == "cleaned"
    bad = client.post("/api/reports/1/status", json={"status": "nope"},
                      headers={"X-Admin-Token": "secret"})
    assert bad.status_code == 400


def test_dashboard_and_health(client):
    page = client.get("/map")
    assert page.status_code == 200 and "حارس ساحل الظفرة" in page.text and "leaflet" in page.text
    home = client.get("/")
    assert home.status_code == 200 and 'href="/app"' in home.text and 'href="/map"' in home.text
    assert client.get("/hero-1344.webp").headers["content-type"] == "image/webp" and client.get("/hero-999.webp").status_code == 404
    assert {k: v for k, v in client.get("/health").json().items() if k != "backup"} == {"ok": True, "ai": False}


def test_twilio_signature_is_enforced(client, monkeypatch):
    from app import whatsapp
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://coast.example.com")
    params = {"From": USER, "Body": "HELP"}
    good = whatsapp.valid_signature("https://coast.example.com/whatsapp", params, "x", "tok")
    assert good is False
    assert client.post("/whatsapp", data=params).status_code == 403
    import base64, hashlib, hmac
    data = "https://coast.example.com/whatsapp" + "".join(k + params[k] for k in sorted(params))
    sig = base64.b64encode(hmac.new(b"tok", data.encode(), hashlib.sha1).digest()).decode()
    resp = client.post("/whatsapp", data=params, headers={"X-Twilio-Signature": sig})
    assert resp.status_code == 200


def test_ai_output_is_cleaned():
    from app import ai
    out = ai._clean({"category": "bogus", "severity": 9}, "oil sheen")
    assert out["category"] == "oil" and out["severity"] == 3


def tg_update(chat_id=555, **msg):
    msg.setdefault("chat", {"id": chat_id})
    msg.setdefault("from", {"id": chat_id, "first_name": "Test"})
    return {"update_id": 1, "message": msg}


def test_telegram_requires_secret(client, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    assert client.post("/telegram", json=tg_update(text="hi")).status_code == 403


def test_telegram_full_flow(client, monkeypatch):
    from app import main, telegram
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    sent = []
    monkeypatch.setattr(main.telegram, "send_message",
                        lambda chat, text, ask_location=False: sent.append((chat, text, ask_location)) or True)
    monkeypatch.setattr(main.telegram, "download", lambda fid: real_jpeg())
    headers = {"X-Telegram-Bot-Api-Secret-Token": telegram.secret()}

    client.post("/telegram", json=tg_update(chat_id=777, text="/join"), headers=headers)
    assert "volunteering" in sent[-1][1]

    r = client.post("/telegram", headers=headers, json=tg_update(
        caption="oil on the water near Ruwais", photo=[{"file_id": "s"}, {"file_id": "big"}]))
    assert r.json() == {"ok": True}
    assert "Oil" in sent[-1][1] and sent[-1][2] is True  # asks for location with a button

    client.post("/telegram", headers=headers,
                json=tg_update(location={"latitude": 24.1, "longitude": 52.7}))
    assert "Report #1" in sent[-1][1] and sent[-1][2] is False
    report = client.get("/api/reports").json()[0]
    assert report["photo"] == "1.jpg" and report["category"] == "oil"
    # the volunteer on Telegram was alerted
    assert any(chat == "777" and "New report" in text for chat, text, _ in sent)
    assert report["volunteers_alerted"] == 1


def test_telegram_start_shows_help(client, monkeypatch):
    from app import main, telegram
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    sent = []
    monkeypatch.setattr(main.telegram, "send_message",
                        lambda chat, text, ask_location=False: sent.append(text) or True)
    client.post("/telegram", json=tg_update(text="/start"),
                headers={"X-Telegram-Bot-Api-Secret-Token": telegram.secret()})
    assert "Coast Guardian" in sent[-1]


def test_parse_voice_message():
    from app import telegram
    parsed = telegram.parse_message(tg_update(voice={"file_id": "v1", "mime_type": "audio/ogg"}))
    assert parsed[2] == "v1" and parsed[3] == "audio/ogg"
    assert telegram.parse_message({"update_id": 2}) is None


DEVICE = "device-1234567890"


def test_app_report_with_photo_and_gps(client, monkeypatch):
    from app import main
    sent = []
    monkeypatch.setattr(main.whatsapp, "send_message", lambda to, body: sent.append(to) or True)
    send(client, From=VOLUNTEER, Body="JOIN")
    r = client.post("/api/report", data={"device_id": DEVICE, "lat": "24.12", "lon": "52.73",
                                         "text": "plastic bottles and nets"},
                    files={"photo": ("p.jpg", real_jpeg(), "image/jpeg")})
    assert r.status_code == 200
    rep = r.json()
    assert rep["category"] == "waste" and rep["id"] == 1
    listed = client.get("/api/reports").json()[0]
    assert listed["status"] == "open" and listed["photo"] == "1.jpg"
    assert listed["lat"] == 24.12 and listed["volunteers_alerted"] == 1
    assert sent == [VOLUNTEER]
    assert client.get("/api/stats").json()["reporters"] == 1


def test_app_report_voice_only(client, monkeypatch):
    from app import main
    monkeypatch.setattr(main.ai, "transcribe", lambda a, c: "سلحفاة مصابة على الشاطئ")
    r = client.post("/api/report", data={"device_id": DEVICE, "lat": "24", "lon": "53"},
                    files={"audio": ("v.webm", b"webmdata", "audio/webm;codecs=opus")})
    assert r.status_code == 200 and r.json()["category"] == "wildlife"


def test_app_report_validation(client):
    base = {"device_id": DEVICE, "lat": "24", "lon": "53"}
    assert client.post("/api/report", data=base).status_code == 400  # nothing to report
    assert client.post("/api/report", data=base | {"lat": "200", "text": "x"}).status_code == 400
    assert client.post("/api/report", data=base | {"device_id": "x", "text": "x"}).status_code == 400
    bad = client.post("/api/report", data=base,
                      files={"photo": ("a.txt", b"hello", "text/plain")})
    assert bad.status_code == 400


def test_installable_app_files(client):
    page = client.get("/app")
    assert page.status_code == 200 and "manifest.webmanifest" in page.text and "/sw.js" in page.text
    m = client.get("/manifest.webmanifest").json()
    assert m["start_url"] == "/app" and m["display"] == "standalone" and len(m["icons"]) == 4 and {i["purpose"] for i in m["icons"]} == {"any", "maskable"}
    assert "serviceWorker" in client.get("/").text
    sw = client.get("/sw.js")
    assert sw.headers["content-type"].startswith("application/javascript") and "/app" in sw.text
    icon = client.get("/icon-192.png")
    assert icon.status_code == 200 and icon.content[:4] == b"\x89PNG"
    assert client.get("/icon-100.png").status_code == 404


def test_audio_extension():
    from app import ai
    assert ai.audio_ext("audio/webm;codecs=opus") == "webm"
    assert ai.audio_ext("audio/mp4") == "mp4" and ai.audio_ext("audio/mpeg") == "mp3"
    assert ai.audio_ext("") == "ogg"


# --- Leaderboard: أبطال الظفرة ---------------------------------------------

def _report(client, device, photo=False, text="plastic bottles on the beach"):
    files = {"photo": ("p.jpg", real_jpeg(), "image/jpeg")} if photo else None
    r = client.post("/api/report", data={"device_id": device, "lat": "23.1", "lon": "53.7", "text": text},
                    files=files)
    assert r.status_code == 200, r.text
    return r.json()


def test_leaderboard_points_levels_and_privacy(client):
    a, b, c = "device-aaaa-1111", "device-bbbb-2222", "device-cccc-3333"
    first = _report(client, a, photo=True)
    assert first["hero"]["points_all"] == 15 and first["hero"]["level"]["en"] == "Starter"
    _report(client, a)
    _report(client, b)
    _report(client, c)                                     # c stays anonymous
    assert client.post("/api/hero", json={"device_id": a, "name": "حارس المرفأ"}).status_code == 200
    assert client.post("/api/hero", json={"device_id": b, "name": "Liwa Hero"}).status_code == 200
    board = client.get("/api/leaderboard?period=month").json()
    assert [h["name"] for h in board["heroes"]] == ["حارس المرفأ", "Liwa Hero"]
    assert board["heroes"][0] == {"rank": 1, "name": "حارس المرفأ", "points": 25, "reports": 2,
                                  "level": board["heroes"][0]["level"]}
    assert board["anonymous"] == 1
    text = client.get("/api/leaderboard?period=all").text
    assert "device-" not in text and "reporter" not in text   # nothing that identifies a device
    me = client.post("/api/me", json={"device_id": a}).json()
    assert me["rank_month"] == 1 and me["points_all"] == 25 and me["name"] == "حارس المرفأ"
    assert client.post("/api/me", json={"device_id": c}).json()["rank_month"] is None


def test_leaderboard_cleaned_bonus_dismissed_and_daily_cap(client):
    d = "device-dddd-4444"
    ids = [_report(client, d)["id"] for _ in range(7)]       # only 5 a day count
    assert client.post("/api/me", json={"device_id": d}).json()["points_all"] == 50
    h = {"X-Admin-Token": "secret"}
    assert client.post(f"/api/reports/{ids[0]}/status", json={"status": "cleaned"}, headers=h).status_code == 200
    assert client.post(f"/api/reports/{ids[1]}/status", json={"status": "dismissed"}, headers=h).status_code == 200
    me = client.post("/api/me", json={"device_id": d}).json()
    # dismissed one drops out, so the 6th report now counts: 5 x 10 + cleaned bonus 10
    assert me["points_all"] == 60 and me["reports_all"] == 5
    assert me["level"]["en"] == "Guardian" and me["level"]["next_at"] == 150


def test_hero_names_validated_unique_and_removable(client):
    a, b = "device-eeee-5555", "device-ffff-6666"
    _report(client, a); _report(client, b)
    for bad in ["x", "a" * 25, "call 0501234567", "<script>", "http://spam.com", "a_b"]:
        assert client.post("/api/hero", json={"device_id": a, "name": bad}).status_code == 400, bad
    assert client.post("/api/hero", json={"device_id": a, "name": "  Mirfa   Guardian "}).json()["name"] == "Mirfa Guardian"
    assert client.post("/api/hero", json={"device_id": b, "name": "mirfa guardian"}).status_code == 409
    assert client.post("/api/hero", json={"device_id": a, "name": "Mirfa Guardian"}).status_code == 200
    assert client.post("/api/hero", json={"device_id": a, "name": ""}).json()["name"] is None
    assert client.get("/api/leaderboard").json()["heroes"] == []
    assert client.post("/api/hero", json={"device_id": "short", "name": "Ok Name"}).status_code == 400
    assert client.get("/api/leaderboard?period=year").status_code == 400


def test_leaderboard_page_and_links(client):
    page = client.get("/leaderboard")
    assert page.status_code == 200 and "أبطال الظفرة" in page.text and "Al Dhafra Heroes" in page.text
    assert 'href="/leaderboard"' in client.get("/").text and 'href="/leaderboard"' in client.get("/app").text



def test_security_limits_and_local_map(client, monkeypatch):
    from app import main
    r = client.get("/app")
    assert r.headers["x-frame-options"] == "DENY" and "geolocation=(self)" in r.headers["permissions-policy"]
    assert client.get("/leaflet/leaflet.js").status_code == 200 and client.get("/leaflet/../main.py").status_code == 404
    assert "unpkg.com" not in client.get("/map").text
    bad = client.post("/api/report", data={"device_id": "device-123456", "lat": 23.6, "lon": 53.4},
                      files={"photo": ("p.jpg", b"not an image", "image/jpeg")})
    assert bad.status_code == 400
    monkeypatch.setenv("RATE_LIMITS", "on")
    main.LIMIT_REPORT.hits.clear()
    codes = [client.post("/api/report", data={"device_id": "device-123456", "lat": 23.6, "lon": 53.4,
                                               "text": "plastic on the beach"}).status_code for _ in range(21)]
    assert codes[:20] == [200] * 20 and codes[20] == 429


def test_samples_only_when_empty_and_not_scored(client, monkeypatch):
    from app import samples, db
    monkeypatch.delenv("RENDER", raising=False); monkeypatch.delenv("SEED_DEMO", raising=False)
    assert samples.load() == 0                                   # off unless on Render / SEED_DEMO
    monkeypatch.setenv("SEED_DEMO", "1")
    assert samples.load() == len(samples.SAMPLES)
    assert samples.load() == 0                                   # never twice
    reps = client.get("/api/reports").json()
    assert len(reps) == len(samples.SAMPLES) and all(r["sample"] for r in reps) and all(r["lat"] for r in reps)
    assert client.get("/api/stats").json()["reporters"] == 0
    assert db.scores() == {}
    assert client.get("/api/leaderboard").json()["heroes"] == [] if "heroes" in client.get("/api/leaderboard").json() else True


def test_hero_prize_contact_is_private(client):
    dev = {"device_id": "device-prize-01"}
    assert client.post("/api/report", data={**dev, "lat": 24.1, "lon": 53.4, "text": "plastic on the beach"}).status_code == 200
    assert client.post("/api/hero", json={**dev, "name": "حارس المرفأ", "phone": "12"}).status_code == 400
    me = client.post("/api/hero", json={**dev, "name": "حارس المرفأ", "phone": "050 123 4567"}).json()
    assert me["contact_hint"] == "•••• 4567" and "contact" not in me
    board = client.get("/api/leaderboard").text
    assert "حارس المرفأ" in board and "4567" not in board and "+971" not in board
    assert "4567" not in client.get("/api/reports").text
    assert client.get("/api/admin/winners").status_code == 401
    assert client.get("/api/admin/winners", headers={"X-Admin-Token": "wrong"}).status_code == 401
    w = client.get("/api/admin/winners", headers={"X-Admin-Token": "secret"}).json()["winners"]
    assert w[0]["name"] == "حارس المرفأ" and w[0]["contact"] == "+971501234567"
    from app.main import prize_phone
    assert prize_phone("0501234567") == prize_phone("+971 50 123 4567") == prize_phone("00971501234567") == "+971501234567"
    assert prize_phone("٠٥٠١٢٣٤٥٦٧") == "+971501234567" and prize_phone("+44 7700 900123") == "+447700900123"
    assert prize_phone("hello") is None and prize_phone("123") is None
    assert client.post("/api/hero", json={**dev, "name": "حارس المرفأ", "phone": ""}).json()["contact_hint"] is None


def test_visual_pollution_is_understood():
    from app import ai
    for text in ("تشويه منضر", "تشويه منظر", "بيت مهجور", "graffiti on the wall"):
        assert ai.keyword_classify(text)["category"] == "visual", text
    assert ai.keyword_classify("plastic bottles on the beach")["category"] == "waste"


def test_testers_reports_come_back_after_a_wipe(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "w.db"))
    monkeypatch.setenv("MEDIA_DIR", str(tmp_path / "media"))
    monkeypatch.setenv("SEED_DEMO", "1")
    from app import main
    importlib.reload(main)
    with TestClient(main.app) as c:
        reports = {r["id"]: r for r in c.get("/api/reports").json()}
        assert reports[7]["category"] == "visual" and not reports[7]["sample"]
        assert reports[8]["created_at"] == "2026-12-15T17:41:43+00:00"
        assert c.get("/media/7.jpg").status_code == 200
        board = c.get("/api/leaderboard?period=all").json()
        assert {h["name"]: h["points"] for h in board["heroes"]} == {"Falah Alq": 15, "خلفان": 15}
        assert board["anonymous"] == 0
    importlib.reload(main)
    with TestClient(main.app) as c:                    # restart: nothing is added twice
        assert len(c.get("/api/reports").json()) == 8


def test_backup_survives_a_wiped_disk(tmp_path, monkeypatch):
    """Needs a Postgres URL in BACKUP_TEST_URL; skipped otherwise."""
    import os, sqlite3, pytest
    from app import backup
    url = os.getenv("BACKUP_TEST_URL")
    if not url:
        pytest.skip("no test database")
    monkeypatch.setenv("BACKUP_DATABASE_URL", url)
    db_file, media = tmp_path / "d" / "a.db", tmp_path / "d" / "m"
    media.mkdir(parents=True)
    con = sqlite3.connect(db_file); con.execute("create table t (x)"); con.execute("insert into t values ('kept')"); con.commit(); con.close()
    (media / "1.jpg").write_bytes(b"photo-bytes")
    name = "test-" + tmp_path.name
    assert backup.save(name, db_file, media, force=True)
    assert not backup.save(name, db_file, media)          # nothing changed, nothing sent
    import shutil; shutil.rmtree(tmp_path / "d")          # the free server's disk is wiped
    assert backup.restore(name, db_file, media)
    assert sqlite3.connect(db_file).execute("select x from t").fetchone()[0] == "kept"
    assert (media / "1.jpg").read_bytes() == b"photo-bytes"
    assert not backup.restore(name, db_file, media)       # never overwrites a disk that has data
