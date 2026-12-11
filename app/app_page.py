"""Mobile report screen (installable app): photo, voice, GPS, one tap to send."""
from .pwa import head_tags

APP_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>حارس ساحل الظفرة · Coast Guardian</title>
""" + head_tags("Coast Guardian", "#0b5d6b") + """
<style>
  :root { --sea:#0b5d6b; --sea2:#11798a; --sand:#f4ead7; --ink:#1d2b2f; --muted:#5d6b70;
          --ok:#1f8f4e; --warn:#c0392b; }
  * { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
         background:var(--sand); color:var(--ink); padding-bottom:env(safe-area-inset-bottom); }
  header { background:var(--sea); color:#fff; padding:calc(14px + env(safe-area-inset-top)) 18px 14px;
           display:flex; align-items:center; justify-content:space-between; gap:10px; }
  header h1 { margin:0; font-size:19px; } header small { display:block; opacity:.8; font-size:12px; }
  header a { color:#fff; font-size:13px; text-decoration:none; border:1px solid #ffffff66;
             padding:6px 10px; border-radius:20px; white-space:nowrap; }
  main { max-width:520px; margin:0 auto; padding:14px; }
  .card { background:#fff; border-radius:14px; padding:14px; margin-bottom:12px; }
  .card h2 { margin:0 0 8px; font-size:16px; } .en { color:var(--muted); font-size:12px; direction:ltr; unicode-bidi:isolate; }
  .big { display:flex; align-items:center; justify-content:center; gap:8px; width:100%;
         border:2px dashed var(--sea2); border-radius:12px; background:#f7fbfb; color:var(--sea);
         font-size:17px; padding:16px; cursor:pointer; font-family:inherit; }
  .big.on { border-style:solid; background:#fdecea; border-color:var(--warn); color:var(--warn); }
  #preview { width:100%; max-height:240px; object-fit:cover; border-radius:10px; margin-top:10px; display:none; }
  audio { width:100%; margin-top:10px; display:none; }
  textarea { width:100%; min-height:70px; border:1px solid #d9d2c3; border-radius:10px; padding:10px;
             font-family:inherit; font-size:15px; resize:vertical; }
  .status { font-size:14px; } .status.ok { color:var(--ok); } .status.bad { color:var(--warn); }
  .send { width:100%; background:var(--sea); color:#fff; border:0; border-radius:14px; padding:16px;
          font-size:18px; font-family:inherit; cursor:pointer; }
  .send:disabled { background:#9bb5ba; }
  .link { background:none; border:0; color:var(--sea); text-decoration:underline; font-family:inherit;
          font-size:14px; cursor:pointer; padding:4px 0; }
  .tag { display:inline-block; color:#fff; border-radius:20px; padding:3px 10px; font-size:13px; }
  .hidden { display:none !important; }
  .mine div { border-bottom:1px solid #eee; padding:8px 0; font-size:14px; }
  .mine div:last-child { border-bottom:0; }
  .install { background:#fff8e6; border:1px solid #f0d58a; }
  .privacy { font-size:12px; color:var(--muted); text-align:center; margin:10px 4px 20px; }
  .pc { display:none; } .intro { display:none; }
  /* computer / laptop: mouse pointer -> no camera, pick a file instead */
  @media (hover:hover) and (pointer:fine) { .phone { display:none; } .pc { display:inline; } }
  /* wide screens: two-column layout instead of a stretched phone screen */
  @media (min-width:900px) {
    header { padding:18px max(28px, calc((100vw - 1100px) / 2)); }
    header h1 { font-size:24px; } header small { font-size:13px; }
    main { max-width:1100px; padding:24px 28px; }
    .intro { display:flex; gap:14px; margin-bottom:18px; }
    .intro div { flex:1; background:#fff; border-radius:14px; padding:14px 16px; font-size:14px; }
    .intro b { display:block; font-size:22px; color:var(--sea); }
    #form { display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }
    #form .card { margin:0; min-height:150px; }
    #form .send { grid-column:1 / -1; }
    #preview { max-height:320px; }
    #result, #mineCard, #installCard { max-width:720px; margin:0 auto 14px; }
  }
</style>
</head>
<body>
<header>
  <div><h1>🌊 حارس ساحل الظفرة</h1><small>Dhafra Coast Guardian</small></div>
  <a href="/">🗺️ الخريطة · Map</a>
</header>
<main>
  <div id="installCard" class="card install hidden">
    <b>📲 ثبّت التطبيق</b> <span class="en">Install the app</span>
    <div id="installText" style="font-size:14px;margin-top:6px"></div>
    <button id="installBtn" class="big hidden" style="margin-top:8px">تثبيت · Install</button>
  </div>

  <div class="intro">
    <div><b>١</b>صوّر المشكلة أو اختر صورة<br><span class="en">Add a photo of the problem</span></div>
    <div><b>٢</b>سجّل أو اكتب وصف قصير<br><span class="en">Record or type a short note</span></div>
    <div><b>٣</b>أرسل — الذكاء الاصطناعي يصنفه ويحطه على الخريطة<br><span class="en">Send — AI sorts it and puts it on the map</span></div>
  </div>

  <form id="form">
    <div class="card">
      <h2>١. صورة المشكلة <span class="en">Photo</span></h2>
      <label class="big" for="photo"><span class="phone">📷 التقط صورة · Take a photo</span><span class="pc">🖼️ اختر صورة من جهازك · Choose a photo</span></label>
      <input id="photo" type="file" accept="image/*" capture="environment" hidden>
      <img id="preview" alt="">
    </div>

    <div class="card">
      <h2>٢. رسالة صوتية (اختياري) <span class="en">Voice note (optional)</span></h2>
      <button type="button" id="rec" class="big">🎙️ سجّل · Record</button>
      <audio id="playback" controls></audio>
    </div>

    <div class="card">
      <h2>٣. وصف قصير (اختياري) <span class="en">Short note (optional)</span></h2>
      <textarea id="text" placeholder="مثال: علب بلاستيك وشباك صيد على الشاطئ · e.g. plastic and fishing nets on the beach"></textarea>
    </div>

    <div class="card">
      <h2>٤. الموقع <span class="en">Location</span></h2>
      <div id="loc" class="status">⏳ جاري تحديد موقعك… · Finding your location…</div>
      <button type="button" id="relocate" class="link">إعادة المحاولة · Try again</button>
    </div>

    <button id="send" class="send" disabled>إرسال البلاغ · Send report</button>
  </form>

  <div id="result" class="card hidden">
    <h2>✅ تم إرسال البلاغ · Report sent</h2>
    <div id="resultBody"></div>
    <p><a id="resultMap" href="/">عرض على الخريطة · See it on the map</a></p>
    <button id="again" class="send">بلاغ جديد · New report</button>
  </div>

  <div id="mineCard" class="card hidden">
    <h2>بلاغاتي <span class="en">My reports</span></h2>
    <div id="mine" class="mine"></div>
  </div>

  <p class="privacy">نحفظ فقط صورة المشكلة ووصفها وموقعها، ولا نطلب اسمك أو رقمك. يرجى عدم تصوير وجوه الناس.<br>
  <span class="en" style="display:block">We keep only the problem's photo, description and location — no name or number. Please don't photograph faces.</span></p>
</main>

<script>
const $ = id => document.getElementById(id);
const LABELS = {waste:["نفايات","Waste","#c47f17"], oil:["بقعة زيت","Oil","#3d3d3d"],
  wildlife:["حياة برية","Wildlife","#c0392b"], other:["أخرى","Other","#2f7d32"]};
const STATUS = {open:"مفتوح · Open", in_progress:"قيد المعالجة · In progress",
  cleaned:"تم التنظيف · Cleaned", dismissed:"مستبعد · Dismissed"};
let photo = null, audio = null, audioType = "", pos = null, recorder = null, chunks = [];

function store(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch (e) { return fallback; } }
function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }
let device = store("cg_device", null);
if (!device) { device = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now()); save("cg_device", device); }

function ready() { $("send").disabled = !(pos && (photo || audio || $("text").value.trim())); }

// Photo: shrink large camera photos before upload so it's fast on mobile data.
$("photo").addEventListener("change", async e => {
  const file = e.target.files[0]; if (!file) return;
  photo = await shrink(file);
  $("preview").src = URL.createObjectURL(photo); $("preview").style.display = "block"; ready();
});
function shrink(file) {
  return new Promise(resolve => {
    const img = new Image();
    img.onload = () => {
      const max = 1600, k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement("canvas"); c.width = img.width * k; c.height = img.height * k;
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(b => resolve(b || file), "image/jpeg", 0.82);
    };
    img.onerror = () => resolve(file);
    img.src = URL.createObjectURL(file);
  });
}

// Voice note
$("rec").addEventListener("click", async () => {
  if (recorder && recorder.state === "recording") { recorder.stop(); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio: true});
    recorder = new MediaRecorder(stream); chunks = [];
    recorder.ondataavailable = e => e.data.size && chunks.push(e.data);
    recorder.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      audioType = recorder.mimeType || "audio/webm";
      audio = new Blob(chunks, {type: audioType});
      $("playback").src = URL.createObjectURL(audio); $("playback").style.display = "block";
      $("rec").classList.remove("on"); $("rec").textContent = "🎙️ إعادة التسجيل · Record again"; ready();
    };
    recorder.start(); $("rec").classList.add("on"); $("rec").textContent = "⏹️ إيقاف · Stop";
  } catch (e) { alert("لم نتمكن من استخدام الميكروفون · Microphone not available"); }
});
$("text").addEventListener("input", ready);

// Location
function locate() {
  $("loc").className = "status"; $("loc").textContent = "⏳ جاري تحديد موقعك… · Finding your location…";
  if (!navigator.geolocation) { $("loc").className = "status bad"; $("loc").textContent = "الموقع غير متاح · Location not available"; return; }
  navigator.geolocation.getCurrentPosition(p => {
    pos = p.coords; $("loc").className = "status ok";
    $("loc").textContent = `📍 تم تحديد الموقع (±${Math.round(pos.accuracy)} م) · Location found`; ready();
  }, () => {
    $("loc").className = "status bad";
    $("loc").textContent = "اسمح للتطبيق باستخدام الموقع ثم أعد المحاولة · Allow location, then try again";
  }, {enableHighAccuracy: true, timeout: 20000, maximumAge: 60000});
}
$("relocate").addEventListener("click", locate);
locate();

// Send
$("form").addEventListener("submit", async e => {
  e.preventDefault(); $("send").disabled = true; $("send").textContent = "⏳ جاري الإرسال… · Sending…";
  const fd = new FormData();
  fd.append("device_id", device); fd.append("text", $("text").value.trim());
  fd.append("lat", pos.latitude); fd.append("lon", pos.longitude);
  if (photo) fd.append("photo", photo, "photo.jpg");
  if (audio) fd.append("audio", audio, "voice." + (audioType.includes("mp4") ? "m4a" : "webm"));
  try {
    const r = await fetch("/api/report", {method: "POST", body: fd});
    if (!r.ok) throw new Error(await r.text());
    const rep = await r.json();
    const [ar, en, color] = LABELS[rep.category] || LABELS.other;
    $("resultBody").innerHTML = "";
    const tag = document.createElement("span"); tag.className = "tag"; tag.style.background = color;
    tag.textContent = `${ar} · ${en} · ${rep.severity}/3`;
    const p1 = document.createElement("p"); p1.textContent = rep.summary_ar;
    const p2 = document.createElement("p"); p2.className = "en"; p2.textContent = rep.summary_en;
    const p3 = document.createElement("p"); p3.textContent = `رقم البلاغ #${rep.id} · Report #${rep.id}`;
    $("resultBody").append(tag, p1, p2, p3);
    save("cg_mine", [rep.id, ...store("cg_mine", [])].slice(0, 30));
    $("form").classList.add("hidden"); $("result").classList.remove("hidden"); loadMine();
  } catch (err) {
    alert("لم يتم الإرسال، حاول مرة أخرى · Not sent, please try again");
    $("send").disabled = false;
  }
  $("send").textContent = "إرسال البلاغ · Send report";
});
$("again").addEventListener("click", () => location.reload());

async function loadMine() {
  const ids = store("cg_mine", []); if (!ids.length) return;
  try {
    const all = await fetch("/api/reports").then(r => r.json());
    const mine = all.filter(r => ids.includes(r.id)); if (!mine.length) return;
    $("mine").replaceChildren(...mine.map(r => {
      const d = document.createElement("div");
      d.textContent = `#${r.id} · ${(LABELS[r.category] || LABELS.other)[0]} · ${STATUS[r.status] || r.status}`;
      return d;
    }));
    $("mineCard").classList.remove("hidden");
  } catch (e) {}
}
loadMine();

// Install help
let deferred = null;
const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
addEventListener("beforeinstallprompt", e => {
  e.preventDefault(); deferred = e; $("installCard").classList.remove("hidden");
  $("installText").textContent = "ثبّته على شاشتك الرئيسية مثل أي تطبيق · Add it to your home screen like any app";
  $("installBtn").classList.remove("hidden");
});
$("installBtn").addEventListener("click", async () => { if (deferred) { deferred.prompt(); deferred = null; $("installCard").classList.add("hidden"); } });
if (!standalone && /iphone|ipad|ipod/i.test(navigator.userAgent)) {
  $("installCard").classList.remove("hidden");
  $("installText").textContent = "في سفاري: اضغط زر المشاركة ⬆️ ثم «إضافة إلى الشاشة الرئيسية» · In Safari: tap Share ⬆️ then “Add to Home Screen”";
}
</script>
</body>
</html>
"""
