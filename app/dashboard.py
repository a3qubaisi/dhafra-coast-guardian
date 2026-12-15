"""Public live map of reports, plus status controls for responders (admin token)."""
from .i18n import HEAD as LANG_HEAD, TOGGLE, fill, title_en
from .pwa import head_tags

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>حارس ساحل الظفرة</title>
""" + title_en("Dhafra Coast Guardian") + LANG_HEAD + head_tags("Coast Guardian", "#0b5d6b") + """
<link rel="stylesheet" href="/leaflet/leaflet.css">
<script src="/leaflet/leaflet.js"></script>
<style>
  :root { --sea:#0b5d6b; --sand:#f4ead7; --ink:#1d2b2f; --muted:#5d6b70; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
         color:var(--ink); background:var(--sand); }
  /* transparent top bar on the sand, like the home page */
  header { background:transparent; color:var(--sea); padding:16px 20px 4px; display:flex;
           justify-content:space-between; flex-wrap:wrap; gap:10px; align-items:center; }
  header h1 { margin:0; font-size:20px; }
  header p { margin:2px 0 0; color:var(--muted); font-size:14px; }
  .hdr { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .hdr .lang { color:var(--sea); border-color:var(--sea); background:rgba(255,255,255,.72); }
  .hdr .go { background:var(--sea); color:#fff; padding:8px 14px; border-radius:20px; text-decoration:none; font-weight:700; white-space:nowrap; }
  .hdr .ln { color:var(--sea); border:1px solid var(--sea); background:rgba(255,255,255,.72); padding:7px 12px;
             border-radius:20px; text-decoration:none; font-weight:600; white-space:nowrap; }
  .tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr));
           gap:12px; padding:12px 20px 0; }
  .tile { background:#fff; border-radius:10px; padding:12px 14px; }
  .tile b { display:block; font-size:26px; color:var(--sea); }
  .tile span { font-size:13px; color:var(--muted); }
  main { display:grid; grid-template-columns:2fr 1fr; gap:16px; padding:16px 20px 24px; }
  #map { height:70vh; min-height:380px; border-radius:10px; direction:ltr; }
  #list { background:#fff; border-radius:10px; padding:8px 12px; max-height:70vh; overflow:auto; }
  .item { border-bottom:1px solid #eee; padding:10px 0; font-size:14px; }
  .item:last-child { border-bottom:0; }
  .tag { display:inline-block; padding:2px 8px; border-radius:20px; font-size:12px; color:#fff; }
  .status { font-size:12px; color:var(--muted); }
  .item img { width:100%; max-height:160px; object-fit:cover; border-radius:6px; margin-top:6px; }
  .admin { margin-top:6px; display:none; gap:4px; flex-wrap:wrap; }
  .admin button { font-size:12px; padding:4px 8px; border:1px solid var(--sea);
                  background:#fff; color:var(--sea); border-radius:6px; cursor:pointer; }
  .tokenbox { font-size:12px; color:var(--muted); display:flex; align-items:center; gap:6px; }
  .tokenbox input { font-size:12px; padding:6px 8px; border-radius:14px; border:1px solid #cfd8d6; width:120px; background:#fff; }
  @media (max-width:800px) { main { grid-template-columns:1fr; } #map { height:50vh; } }
</style>
</head>
<body>
<header>
  <div>
    <h1><a href="/" style="color:inherit;text-decoration:none"><img src="/icon-64.png" alt="" width="30" height="30" style="width:30px;height:30px;border-radius:8px;vertical-align:middle;margin-inline-end:4px"> {{حارس ساحل الظفرة|Dhafra Coast Guardian}}</a></h1>
    <p>{{بلاغات مباشرة عن النفايات وبقع الزيت والحياة البرية في خطر في منطقة الظفرة|Live reports of waste, oil and wildlife at risk across Al Dhafra}}</p>
  </div>
  <div class="hdr">""" + TOGGLE + """
  <a class="go" href="/app">📷 {{أبلغ عن مشكلة|Report a problem}}</a>
  <a class="ln" href="/leaderboard">🏆 {{الأبطال|Heroes}}</a>
  <label class="tokenbox">{{رمز فريق الاستجابة|Responder token}}
    <input id="token" type="password" data-ph-ar="اختياري" data-ph-en="optional"></label>
  <span id="tokenMsg" role="status" style="color:#b3261e;font-size:13px"></span>
  <button type="button" id="winBtn" class="ln" style="display:none;cursor:pointer;font:inherit;font-weight:600">🏆 {{الفائزون|Winners}}</button></div>
</header>
<section class="tiles" id="tiles"></section>
<section id="winners" style="display:none;margin:12px 20px 0;background:#fff;border-radius:10px;padding:12px 14px">
  <b>🏆 {{الفائزون هذا الشهر — للتواصل وتسليم الجوائز|This month's winners — for contacting and giving prizes}}</b>
  <div id="winList" style="margin-top:8px;font-size:14px"></div>
</section>
<main>
  <div id="map"></div>
  <div id="list"></div>
</main>
<script>
const COLORS = {waste:"#c47f17", oil:"#3d3d3d", wildlife:"#c0392b", visual:"#8e44ad", other:"#2f7d32"};
const LABELS = {waste:T("نفايات","Waste"), oil:T("بقعة زيت","Oil"), wildlife:T("حياة برية","Wildlife"),
                visual:T("تشويه بصري","Visual pollution"), other:T("أخرى","Other")};
const STATUS = {open:T("مفتوح","Open"), in_progress:T("قيد المعالجة","In progress"),
                cleaned:T("تم التنظيف","Cleaned"), dismissed:T("مستبعد","Dismissed")};
// If the map library can't load (no internet to the map server), the list and numbers still work.
const HAS_MAP = typeof window.L !== "undefined";
const map = HAS_MAP ? L.map("map").setView([23.6, 53.4], 8) : null;
if (HAS_MAP) {
  // Esri's street map: no key and no site restriction, so it loads on the live site and from a saved file
  const base = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    {maxZoom:19, attribution:"Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors"}).addTo(map);
  // backup map if that one can't load
  let tileErrors = 0;
  base.on("tileerror", () => {
    if (++tileErrors !== 6) return;
    map.removeLayer(base);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom:19, attribution:"&copy; OpenStreetMap"}).addTo(map);
  });
} else {
  document.getElementById("map").style.display = "none";
  document.querySelector("main").style.gridTemplateColumns = "1fr";
}
const layer = HAS_MAP ? L.layerGroup().addTo(map) : {clearLayers() {}};
const tokenInput = document.getElementById("token");
try { tokenInput.value = localStorage.getItem("cg_token") || ""; } catch (e) {}
tokenInput.addEventListener("input", () => {
  try { localStorage.setItem("cg_token", tokenInput.value); } catch (e) {}
  render(window._reports || []);
});

function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}

async function setStatus(id, status) {
  const r = await fetch(`/api/reports/${id}/status`, {method:"POST",
    headers:{"Content-Type":"application/json","X-Admin-Token":tokenInput.value},
    body:JSON.stringify({status})});
  const msg = document.getElementById("tokenMsg");
  if (!r.ok) { msg.textContent = r.status === 429 ? T("محاولات كثيرة، انتظر ١٠ دقائق.", "Too many tries, wait 10 minutes.")
                                                  : T("لم يتم الحفظ: تأكد من رمز فريق الاستجابة.", "Not saved: check the responder token."); return; }
  msg.textContent = "";
  load();
}

function when(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString(T("ar-AE", "en-GB"), {dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Dubai"});
}

function render(reports) {
  layer.clearLayers();
  const list = document.getElementById("list");
  list.replaceChildren();
  if (!reports.length) list.append(el("p", T("لا توجد بلاغات بعد", "No reports yet")));
  reports.forEach(r => {
    const color = COLORS[r.category] || "#555";
    const done = r.status === "cleaned" || r.status === "dismissed";
    if (HAS_MAP && r.lat != null && r.lon != null) {
      const m = L.circleMarker([r.lat, r.lon], {radius: 6 + r.severity * 3, color,
        fillColor: color, fillOpacity: done ? 0.2 : 0.7}).addTo(layer);
      const pop = el("div");
      pop.append(el("b", `#${r.id} ${LABELS[r.category] || r.category}${r.sample ? " · " + T("مثال", "Sample") : ""}`), el("br"),
                 el("span", T(r.summary_ar || r.summary_en || "", r.summary_en || r.summary_ar || "")));
      m.bindPopup(pop);
    }
    const item = el("div", undefined, "item");
    const tag = el("span", LABELS[r.category] || r.category, "tag");
    tag.style.background = color;
    item.append(tag);
    if (r.sample) { const s = el("span", T("مثال", "Sample"), "tag"); s.style.background = "#8a7f72"; s.style.marginInlineStart = "6px";
                    s.title = T("بلاغ تجريبي للعرض", "Example report for the demo"); item.append(s); }
    item.append(el("span", `  #${r.id} · ${T("الخطورة", "severity")} ${r.severity}/3`, "status"),
                el("div", T(r.summary_ar || r.summary_en || "", r.summary_en || r.summary_ar || "")),
                el("div", `${STATUS[r.status] || r.status} · ${when(r.created_at)}`, "status"));
    if (r.photo) { const img = el("img"); img.src = `/media/${r.photo}`; img.alt = T("صورة البلاغ", "Report photo");
                   img.loading = "lazy"; item.append(img); }
    const admin = el("div", undefined, "admin");
    admin.style.display = tokenInput.value ? "flex" : "none";
    ["in_progress", "cleaned", "dismissed"].forEach(s => {
      const b = el("button", STATUS[s]); b.onclick = () => setStatus(r.id, s); admin.append(b);
    });
    item.append(admin);
    item.onclick = (e) => { if (HAS_MAP && e.target.tagName !== "BUTTON" && r.lat != null) map.setView([r.lat, r.lon], 13); };
    list.append(item);
  });
}

function renderStats(s) {
  const tiles = document.getElementById("tiles");
  tiles.replaceChildren();
  [[s.reports, T("بلاغات", "Reports")], [s.by_status.cleaned || 0, T("تم تنظيفها", "Cleaned")],
   [(s.by_status.open || 0) + (s.by_status.in_progress || 0), T("مفتوحة", "Still open")],
   [(window._reports || []).filter(r => r.severity >= 3 && (r.status === "open" || r.status === "in_progress")).length,
    T("عاجلة", "Urgent")]]
  .forEach(([n, label]) => { const t = el("div", undefined, "tile");
    t.append(el("b", String(n)), el("span", label)); tiles.append(t); });
}

const winBtn = document.getElementById("winBtn");
function showWinBtn() { winBtn.style.display = tokenInput.value ? "inline-block" : "none"; }
tokenInput.addEventListener("input", showWinBtn); showWinBtn();
winBtn.addEventListener("click", async () => {
  const box = document.getElementById("winners"), list = document.getElementById("winList"), msg = document.getElementById("tokenMsg");
  const r = await fetch("/api/admin/winners?period=month", {headers: {"X-Admin-Token": tokenInput.value}});
  if (!r.ok) { msg.textContent = r.status === 429 ? T("محاولات كثيرة، انتظر ١٠ دقائق.", "Too many tries, wait 10 minutes.")
                                                   : T("رمز فريق الاستجابة غلط.", "Wrong responder token."); return; }
  msg.textContent = "";
  const d = await r.json(); list.replaceChildren();
  if (!d.winners.length) list.append(el("div", T("ما في أبطال هذا الشهر بعد.", "No heroes this month yet.")));
  d.winners.forEach(w => {
    const row = el("div"); row.style.padding = "4px 0";
    row.append(el("span", `${w.rank}. ${w.name} · ${w.points} ⭐ · `));
    if (w.contact) { const a = el("a", w.contact); a.href = "tel:" + w.contact; a.dir = "ltr"; row.append(a); }
    else row.append(el("span", T("بدون رقم", "no number"), "status"));
    list.append(row);
  });
  box.style.display = "block";
});

async function load() {
  const [reports, stats] = await Promise.all([
    fetch("/api/reports").then(r => r.json()), fetch("/api/stats").then(r => r.json())]);
  window._reports = reports;
  render(reports); renderStats(stats);
  if (HAS_MAP && !window._fitted) {
    const pts = reports.filter(r => r.lat != null && r.lon != null).map(r => [r.lat, r.lon]);
    if (pts.length) { map.fitBounds(pts, {padding:[40, 40], maxZoom:11}); window._fitted = true; }
  }
}
load();
setInterval(load, 30000);
</script>
</body>
</html>
"""

DASHBOARD_HTML = fill(DASHBOARD_HTML)
