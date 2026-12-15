"""Mobile report screen (installable app): photo, voice, GPS, one tap to send."""
from .i18n import HEAD as LANG_HEAD, TOGGLE, fill, title_en
from .pwa import head_tags

APP_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>حارس ساحل الظفرة</title>
""" + title_en("Dhafra Coast Guardian") + LANG_HEAD + head_tags("Coast Guardian", "#0b5d6b") + """
<style>
  :root { --sea:#0b5d6b; --sea2:#11798a; --sand:#f4ead7; --ink:#1d2b2f; --muted:#5d6b70;
          --ok:#1f8f4e; --warn:#c0392b; }
  * { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
         background:var(--sand); color:var(--ink); padding-bottom:env(safe-area-inset-bottom); }
  header { background:transparent; color:var(--sea); padding:calc(14px + env(safe-area-inset-top)) 18px 6px;
           display:flex; align-items:center; justify-content:space-between; gap:10px; }
  header h1 { margin:0; font-size:19px; white-space:nowrap; }
  @media (max-width:420px) { header h1 { font-size:16px; } header h1 img { width:26px !important; height:26px !important; } }
  @media (max-width:380px) { header { padding-left:12px; padding-right:12px; gap:6px; } header h1 { font-size:14.5px; }
    header a, header .lang { font-size:12px; padding:5px 8px; } header > div { gap:5px !important; } }
  @media (max-width:340px) { header .mapword { display:none; } header h1 { font-size:13.5px; } } header small { display:block; opacity:.8; font-size:12px; }
  header a { color:var(--sea); font-size:13px; text-decoration:none; border:1px solid var(--sea);
             background:rgba(255,255,255,.72); padding:6px 10px; border-radius:20px; white-space:nowrap; }
  header h1 a { border:0; background:none; padding:0; font-size:inherit; }
  main { max-width:520px; margin:0 auto; padding:14px; }
  .card { background:#fff; border-radius:14px; padding:14px; margin-bottom:12px; }
  .card h2 { margin:0 0 8px; font-size:16px; }
  .hdr { display:flex; gap:8px; align-items:center; } .hdr .lang { color:var(--sea); border-color:var(--sea); background:rgba(255,255,255,.72); padding:6px 12px; font-size:13px; }
  .big { display:flex; align-items:center; justify-content:center; gap:8px; width:100%;
         border:2px dashed var(--sea2); border-radius:12px; background:#f7fbfb; color:var(--sea);
         font-size:17px; padding:16px; cursor:pointer; font-family:inherit; }
  .big.on { border-style:solid; background:#fdecea; border-color:var(--warn); color:var(--warn); }
  #preview { width:100%; max-height:240px; object-fit:cover; border-radius:10px; margin-top:10px; display:none; }
  audio { width:100%; margin-top:10px; display:none; }
  textarea { width:100%; min-height:70px; border:1px solid #d9d2c3; border-radius:10px; padding:10px;
             font-family:inherit; font-size:15px; resize:vertical; }
  .status { font-size:14px; } .status.ok { color:var(--ok); } .status.bad { color:var(--warn); }
  .send { margin-bottom:14px; width:100%; background:var(--sea); color:#fff; border:0; border-radius:14px; padding:16px;
          font-size:18px; font-family:inherit; cursor:pointer; }
  .send:disabled { background:#9bb5ba; }
  .link { background:none; border:0; color:var(--sea); text-decoration:underline; font-family:inherit;
          font-size:14px; cursor:pointer; padding:4px 0; }
  .tag { display:inline-block; color:#fff; border-radius:20px; padding:3px 10px; font-size:13px; }
  .hidden { display:none !important; }
  .mine div { border-bottom:1px solid #eee; padding:8px 0; font-size:14px; }
  .mine div:last-child { border-bottom:0; }
  .install { background:#fff8e6; border:1px solid #f0d58a; }
  .heroCard { background:linear-gradient(135deg, #0f4a52, #0b5d6b); color:#fff; }
  .heroCard h2 { color:#fff; margin:0; } .heroCard .hint, .heroCard label.f { color:#cfe8e4; }
  .heroTop { display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }
  .heroStat { margin:6px 0 10px; font-size:15px; } .heroLink { color:#5fe0c8; font-weight:700; text-decoration:none; white-space:nowrap; }
  .heroRow { display:flex; gap:8px; } .heroRow input { flex:1; min-width:0; padding:11px; border-radius:10px; border:0; font:inherit; }
  .heroRow button { border:0; border-radius:10px; background:#5fe0c8; color:#062a2e; font:inherit; font-weight:800; padding:0 18px; cursor:pointer; }
  .msg { font-size:13px; margin:8px 0 0; min-height:0; } .msg:empty { display:none; }
  .msg.ok { color:#1d7a4a; } .msg.bad { color:#b3261e; }
  .hint { font-size:12px; margin:8px 0 0; } label.f { display:block; font-size:13px; margin:4px 0 6px; }
  .gain { display:inline-block; margin-top:6px; background:#e6f7f3; color:#0b5d6b; border-radius:12px; padding:4px 10px; font-weight:700; }
  .privacy { font-size:12px; color:var(--muted); text-align:center; margin:10px 4px 20px; }
  .pc { display:none; } .intro { display:none; }
  /* computer / laptop: mouse pointer -> no camera, pick a file instead */
  @media (hover:hover) and (pointer:fine) { .phone { display:none; } .pc { display:inline; } }
  /* wide screens: two-column layout instead of a stretched phone screen */
  @media (min-width:900px) {
    header { padding:18px max(28px, calc((100vw - 1100px) / 2 + 28px)); }
    header h1 { font-size:24px; } header small { font-size:13px; }
    main { max-width:1100px; padding:24px 28px; }
    .intro { display:flex; gap:14px; margin-bottom:18px; }
    .intro div { flex:1; background:#fff; border-radius:14px; padding:14px 16px; font-size:14px; }
    .intro b { display:block; font-size:22px; color:var(--sea); }
    #form { display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }
    #form .card { margin:0; height:100%; }
    #form { align-items:stretch; }
    #form .send { grid-column:1 / -1; margin-bottom:0; }
    #preview { max-height:320px; }
    #result, #mineCard, #installCard, #hero { max-width:none; margin:16px 0 0; }
  }
</style>
</head>
<body>
<header>
  <div><h1><a href="/" style="color:inherit;text-decoration:none"><img src="/icon-64.png" alt="" width="30" height="30" style="width:30px;height:30px;border-radius:8px;vertical-align:middle;margin-inline-end:4px"> {{حارس ساحل الظفرة|Dhafra Coast Guardian}}</a></h1></div>
  <div class="hdr">""" + TOGGLE + """<a href="/map" aria-label="Map">🗺️<span class="mapword"> {{الخريطة|Map}}</span></a></div>
</header>
<main>
  <div id="installCard" class="card install hidden">
    <b>📲 {{ثبّت التطبيق|Install the app}}</b>
    <div id="installText" style="font-size:14px;margin-top:6px"></div>
    <button id="installBtn" class="big hidden" style="margin-top:8px">{{تثبيت|Install}}</button>
  </div>

  <div class="intro">
    <div><b>{{١|1}}</b>{{صوّر المشكلة أو اختر صورة|Add a photo of the problem}}</div>
    <div><b>{{٢|2}}</b>{{سجّل أو اكتب وصف قصير|Record or type a short note}}</div>
    <div><b>{{٣|3}}</b>{{أرسل — الذكاء الاصطناعي يصنفه ويحطه على الخريطة|Send — AI sorts it and puts it on the map}}</div>
  </div>

  <form id="form">
    <div class="card">
      <h2>{{١. صورة المشكلة|1. Photo of the problem}}</h2>
      <label class="big" for="photo"><span class="phone">📷 {{التقط صورة|Take a photo}}</span><span class="pc">🖼️ {{اختر صورة من جهازك|Choose a photo}}</span></label>
      <input id="photo" type="file" accept="image/*" capture="environment" hidden>
      <img id="preview" alt="">
    </div>

    <div class="card">
      <h2>{{٢. رسالة صوتية (اختياري)|2. Voice note (optional)}}</h2>
      <button type="button" id="rec" class="big">🎙️ {{سجّل|Record}}</button>
      <p class="msg bad" id="recMsg" role="status"></p>
      <audio id="playback" controls></audio>
    </div>

    <div class="card">
      <h2>{{٣. وصف قصير (اختياري)|3. Short note (optional)}}</h2>
      <textarea id="text" data-ph-ar="مثال: علب بلاستيك وشباك صيد على الشاطئ" data-ph-en="e.g. plastic and fishing nets on the beach"></textarea>
    </div>

    <div class="card">
      <h2>{{٤. الموقع|4. Location}}</h2>
      <div id="loc" class="status">⏳ {{جاري تحديد موقعك…|Finding your location…}}</div>
      <button type="button" id="relocate" class="link">{{إعادة المحاولة|Try again}}</button>
    </div>

    <button id="send" class="send" disabled>{{إرسال البلاغ|Send report}}</button>
    <p class="msg bad" id="sendMsg" role="status"></p>
  </form>

  <div id="result" class="card hidden">
    <h2>✅ {{تم إرسال البلاغ|Report sent}}</h2>
    <div id="resultBody"></div>
    <p><a id="resultMap" href="/map">{{عرض على الخريطة|See it on the map}}</a></p>
    <button id="again" class="send">{{بلاغ جديد|New report}}</button>
  </div>

  <div id="hero" class="card heroCard">
    <div class="heroTop">
      <div><h2>🏆 {{أبطال الظفرة|Al Dhafra Heroes}}</h2>
      <p class="heroStat" id="heroStat">{{أرسل بلاغ واكسب نقاط|Send a report to earn points}}</p></div>
      <a class="heroLink" href="/leaderboard">{{القائمة ‹|Leaderboard ›}}</a>
    </div>
    <label class="f" for="heroName">{{اسمك في القائمة (اختياري)|Your name on the list (optional)}}</label>
    <div class="heroRow">
      <input id="heroName" type="text" maxlength="24" autocomplete="nickname" data-ph-ar="اسم مستعار، مثال: حارس المرفأ" data-ph-en="Nickname, e.g. Mirfa Guardian">
      <button type="button" id="heroSave">{{حفظ|Save}}</button>
    </div>
    <label class="f" for="heroPhone" style="margin-top:10px">{{رقمك للتواصل إذا فزت بجائزة (اختياري)|Your number, so we can reach you if you win a prize (optional)}}</label>
    <div class="heroRow"><input id="heroPhone" type="tel" inputmode="tel" autocomplete="tel" dir="ltr" maxlength="20" placeholder="05X XXX XXXX"></div>
    <p class="msg" id="heroMsg" role="status"></p>
    <p class="hint">{{بلاغاتك تبقى مجهولة. اسمك يظهر في القائمة بس إذا كتبته. رقمك ما يظهر لأحد، بس فريق المسابقة يشوفه عشان يتواصل معك إذا فزت.|Your reports stay anonymous. Your name shows on the list only if you write one. Your number is never shown — only the competition team sees it, to contact you if you win.}}</p>
  </div>

  <div id="mineCard" class="card hidden">
    <h2>{{بلاغاتي|My reports}}</h2>
    <div id="mine" class="mine"></div>
  </div>

  <p class="privacy">{{نحفظ فقط صورة المشكلة ووصفها وموقعها. اسمك في قائمة الأبطال اختياري وتقدر تكتب اسم مستعار، ورقمك اختياري نستخدمه بس للتواصل معك إذا فزت بجائزة. يرجى عدم تصوير وجوه الناس.|We keep only the problem's photo, description and location. Your name on the heroes list is optional and can be a nickname; your number is optional and only used to contact you if you win a prize. Please don't photograph people's faces.}}</p>
</main>

<script>
const $ = id => document.getElementById(id);
function note(id, text, ok) { const m = $(id); if (!m) return; m.textContent = text || ""; m.className = "msg " + (ok ? "ok" : "bad"); }
const LABELS = {waste:["نفايات","Waste","#c47f17"], oil:["بقعة زيت","Oil","#3d3d3d"],
  wildlife:["حياة برية","Wildlife","#c0392b"], visual:["تشويه منظر","Visual pollution","#8e44ad"], other:["أخرى","Other","#2f7d32"]};
const STATUS = {open:["مفتوح","Open"], in_progress:["قيد المعالجة","In progress"],
  cleaned:["تم التنظيف","Cleaned"], dismissed:["مستبعد","Dismissed"]};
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
      $("rec").classList.remove("on"); $("rec").textContent = "🎙️ " + T("إعادة التسجيل", "Record again"); ready();
    };
    recorder.start(); $("rec").classList.add("on"); $("rec").textContent = "⏹️ " + T("إيقاف", "Stop");
  } catch (e) { note("recMsg", T("اسمح للموقع يستخدم المايك من إعدادات المتصفح، أو اكتب الوصف تحت.", "Allow the microphone in your browser settings, or type a description below."), false); }
});
$("text").addEventListener("input", ready);

// Location
function locate() {
  $("loc").className = "status"; $("loc").textContent = "⏳ " + T("جاري تحديد موقعك…", "Finding your location…");
  if (!navigator.geolocation) { $("loc").className = "status bad"; $("loc").textContent = T("الموقع غير متاح", "Location not available"); return; }
  navigator.geolocation.getCurrentPosition(p => {
    pos = p.coords; $("loc").className = "status ok";
    $("loc").textContent = "📍 " + T(`تم تحديد الموقع (±${Math.round(pos.accuracy)} م)`, `Location found (±${Math.round(pos.accuracy)} m)`); ready();
  }, () => {
    $("loc").className = "status bad";
    $("loc").textContent = T("اسمح للتطبيق باستخدام الموقع ثم أعد المحاولة", "Allow location, then try again");
  }, {enableHighAccuracy: true, timeout: 20000, maximumAge: 60000});
}
$("relocate").addEventListener("click", locate);
locate();

// Send
$("form").addEventListener("submit", async e => {
  e.preventDefault(); $("send").disabled = true; $("send").textContent = "⏳ " + T("جاري الإرسال…", "Sending…");
  const fd = new FormData();
  fd.append("device_id", device); fd.append("text", $("text").value.trim());
  fd.append("lat", pos.latitude); fd.append("lon", pos.longitude);
  if (photo) fd.append("photo", photo, "photo.jpg");
  if (audio) fd.append("audio", audio, "voice." + (audioType.includes("mp4") ? "m4a" : "webm"));
  try {
    const r = await fetch("/api/report", {method: "POST", body: fd});
    if (!r.ok) throw Object.assign(new Error(await r.text()), {code: r.status});
    note("sendMsg", "");
    const rep = await r.json();
    const [ar, en, color] = LABELS[rep.category] || LABELS.other;
    $("resultBody").innerHTML = "";
    const tag = document.createElement("span"); tag.className = "tag"; tag.style.background = color;
    tag.textContent = `${T(ar, en)} · ${rep.severity}/3`;
    const p1 = document.createElement("p"); p1.textContent = T(rep.summary_ar, rep.summary_en);
    const p3 = document.createElement("p"); p3.textContent = T(`رقم البلاغ #${rep.id}`, `Report #${rep.id}`);
    $("resultBody").append(tag, p1, p3);
    if (rep.hero) {
      const before = heroPoints, g = rep.hero.points_all - before;
      if (g > 0) $("resultBody").append(Object.assign(document.createElement("span"), {className: "gain",
        textContent: T(`⭐ +${g} نقطة`, `⭐ +${g} points`)}));
      showHero(rep.hero);
    }
    save("cg_mine", [rep.id, ...store("cg_mine", [])].slice(0, 30));
    $("form").classList.add("hidden"); $("result").classList.remove("hidden"); loadMine();
  } catch (err) {
    note("sendMsg", err.code === 429 ? T("أرسلت بلاغات كثيرة، انتظر شوي وحاول مرة ثانية.", "Too many reports — please wait a few minutes.")
      : String(err.message).includes("image") ? T("الملف مب صورة، اختر صورة ثانية.", "That file isn't a photo — please choose a photo.")
      : T("لم يتم الإرسال، تأكد من الإنترنت وحاول مرة أخرى.", "Not sent — check your internet and try again."), false);
    $("send").disabled = false;
  }
  $("send").textContent = T("إرسال البلاغ", "Send report");
});
$("again").addEventListener("click", () => location.reload());

async function loadMine() {
  const ids = store("cg_mine", []); if (!ids.length) return;
  try {
    const all = await fetch("/api/reports").then(r => r.json());
    const mine = all.filter(r => ids.includes(r.id)); if (!mine.length) return;
    $("mine").replaceChildren(...mine.map(r => {
      const d = document.createElement("div");
      const lb = LABELS[r.category] || LABELS.other, st = STATUS[r.status];
      d.textContent = `#${r.id} · ${T(lb[0], lb[1])} · ${st ? T(st[0], st[1]) : r.status}`;
      return d;
    }));
    $("mineCard").classList.remove("hidden");
  } catch (e) {}
}
loadMine();

// Heroes / leaderboard
let heroPoints = 0;
function nf(n) { return Number(n).toLocaleString("en-US"); }
function showHero(h) {
  heroPoints = h.points_all;
  const lv = h.level, parts = [`${lv.icon} ${T(lv.ar, lv.en)}`, T(`${nf(h.points_all)} نقطة`, `${nf(h.points_all)} points`)];
  if (h.rank_month) parts.push(T(`المركز ${nf(h.rank_month)} هذا الشهر`, `#${nf(h.rank_month)} this month`));
  if (lv.next_at) parts.push(T(`${nf(lv.next_at - h.points_all)} للمستوى «${lv.next_ar}»`, `${nf(lv.next_at - h.points_all)} to “${lv.next_en}”`));
  $("heroStat").textContent = h.points_all ? parts.join(" · ") : T("أرسل بلاغ واكسب نقاط", "Send a report to earn points");
  if (h.name != null && document.activeElement !== $("heroName")) $("heroName").value = h.name || "";
  $("heroPhone").placeholder = h.contact_hint ? T("محفوظ: ", "Saved: ") + h.contact_hint : "05X XXX XXXX";
  if (document.activeElement !== $("heroPhone")) $("heroPhone").value = "";
  try { if (h.name) localStorage.setItem("cg_hero_name", h.name); else localStorage.removeItem("cg_hero_name"); } catch (e) {}
}
async function loadHero() {
  try {
    const r = await fetch("/api/me", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({device_id: device})});
    if (r.ok) showHero(await r.json());
  } catch (e) {}
}
$("heroSave").addEventListener("click", async () => {
  if ($("heroPhone").value.trim() && !$("heroName").value.trim())
    return note("heroMsg", T("اكتب اسمك في القائمة أول، عشان نعرف نتواصل مع مين إذا فزت.", "Write your name for the list first, so we know who to contact if you win."), false);
  $("heroSave").disabled = true;
  try {
    const r = await fetch("/api/hero", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({device_id: device, name: $("heroName").value.trim(), phone: $("heroPhone").value.trim()})});
    if (r.status === 409) note("heroMsg", T("هذا الاسم مستخدم، اختر اسماً آخر", "That name is taken, please choose another"), false);
    else if (r.status === 429) note("heroMsg", T("محاولات كثيرة، انتظر شوي.", "Too many tries, please wait a bit."), false);
    else if (!r.ok) { const d = await r.json().catch(() => ({}));
      note("heroMsg", String(d.detail || "").includes("phone number for prizes") ? T("اكتب رقم تلفون صحيح، مثال 0501234567", "Enter a valid phone number, e.g. 0501234567")
        : T("الاسم من ٢ إلى ٢٤ حرف، بدون رقم هاتف", "Name: 2–24 letters, no phone numbers"), false); }
    else { const h = await r.json(); showHero(h);
      note("heroMsg", h.name ? T("✅ تم! اسمك الحين في قائمة الأبطال", "✅ Done! Your name is now on the heroes list") : T("✅ تم إخفاء اسمك من القائمة", "✅ Your name is removed from the list"), true); }
  } catch (e) { note("heroMsg", T("لم يتم الحفظ، حاول مرة أخرى", "Not saved, please try again"), false); }
  $("heroSave").disabled = false;
});
loadHero();
if (location.hash === "#hero") setTimeout(() => { $("hero").scrollIntoView({behavior: "smooth"}); $("heroName").focus(); }, 300);

// Install help
let deferred = null;
const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
addEventListener("beforeinstallprompt", e => {
  e.preventDefault(); deferred = e; $("installCard").classList.remove("hidden");
  $("installText").textContent = T("ثبّته على شاشتك الرئيسية مثل أي تطبيق", "Add it to your home screen like any app");
  $("installBtn").classList.remove("hidden");
});
$("installBtn").addEventListener("click", async () => { if (deferred) { deferred.prompt(); deferred = null; $("installCard").classList.add("hidden"); } });
if (!standalone && /iphone|ipad|ipod/i.test(navigator.userAgent)) {
  $("installCard").classList.remove("hidden");
  $("installText").textContent = T("في سفاري: اضغط زر المشاركة ⬆️ ثم «إضافة إلى الشاشة الرئيسية»", "In Safari: tap Share ⬆️ then “Add to Home Screen”");
}
</script>
</body>
</html>
"""

APP_HTML = fill(APP_HTML)
