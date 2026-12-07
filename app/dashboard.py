"""Public live map of reports, plus status controls for responders (admin token)."""
from .pwa import head_tags

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dhafra Coast Guardian | حارس ساحل الظفرة</title>
""" + head_tags("Coast Guardian", "#0b5d6b") + """
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  :root { --sea:#0b5d6b; --sand:#f4ead7; --ink:#1d2b2f; --muted:#5d6b70; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
         color:var(--ink); background:var(--sand); }
  header { background:var(--sea); color:#fff; padding:16px 20px; display:flex;
           justify-content:space-between; flex-wrap:wrap; gap:8px; align-items:center; }
  header h1 { margin:0; font-size:20px; }
  header p { margin:2px 0 0; opacity:.85; font-size:14px; }
  .ar { direction:rtl; text-align:right; }
  .tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr));
           gap:12px; padding:16px 20px 0; }
  .tile { background:#fff; border-radius:10px; padding:12px 14px; }
  .tile b { display:block; font-size:26px; color:var(--sea); }
  .tile span { font-size:13px; color:var(--muted); }
  main { display:grid; grid-template-columns:2fr 1fr; gap:16px; padding:16px 20px 24px; }
  #map { height:70vh; min-height:380px; border-radius:10px; }
  #list { background:#fff; border-radius:10px; padding:8px 12px; max-height:70vh; overflow:auto; }
  .item { border-bottom:1px solid #eee; padding:10px 0; font-size:14px; }
  .item:last-child { border-bottom:0; }
  .tag { display:inline-block; padding:2px 8px; border-radius:20px; font-size:12px; color:#fff; }
  .status { font-size:12px; color:var(--muted); }
  .item img { width:100%; max-height:160px; object-fit:cover; border-radius:6px; margin-top:6px; }
  .admin { margin-top:6px; display:none; gap:4px; flex-wrap:wrap; }
  .admin button { font-size:12px; padding:4px 8px; border:1px solid var(--sea);
                  background:#fff; color:var(--sea); border-radius:6px; cursor:pointer; }
  .tokenbox { font-size:12px; color:#fff; }
  .tokenbox input { font-size:12px; padding:3px 6px; border-radius:4px; border:0; width:120px; }
  @media (max-width:800px) { main { grid-template-columns:1fr; } #map { height:50vh; } }
</style>
</head>
<body>
<header>
  <div>
    <h1>Dhafra Coast Guardian · حارس ساحل الظفرة</h1>
    <p>Live reports of waste, oil and wildlife at risk across Al Dhafra · بلاغات مباشرة من الظفرة</p>
  </div>
  <a href="/app" style="background:#fff;color:#0b5d6b;padding:8px 14px;border-radius:20px;text-decoration:none;font-weight:600">📷 أبلغ عن مشكلة · Report a problem</a>
  <label class="tokenbox">Responder token
    <input id="token" type="password" placeholder="optional"></label>
</header>
<section class="tiles" id="tiles"></section>
<main>
  <div id="map"></div>
  <div id="list"></div>
</main>
<script>
const COLORS = {waste:"#c47f17", oil:"#3d3d3d", wildlife:"#c0392b", other:"#2f7d32"};
const LABELS = {waste:"Waste · نفايات", oil:"Oil · زيت", wildlife:"Wildlife · حياة برية",
                other:"Other · أخرى"};
const STATUS = {open:"Open · مفتوح", in_progress:"In progress · قيد المعالجة",
                cleaned:"Cleaned · تم التنظيف", dismissed:"Dismissed · مستبعد"};
const map = L.map("map").setView([23.6, 53.4], 8);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
  {maxZoom:18, attribution:"&copy; OpenStreetMap"}).addTo(map);
const layer = L.layerGroup().addTo(map);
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
  if (!r.ok) { alert("Not saved: check the responder token."); return; }
  load();
}

function render(reports) {
  layer.clearLayers();
  const list = document.getElementById("list");
  list.replaceChildren();
  if (!reports.length) list.append(el("p", "No reports yet · لا توجد بلاغات بعد"));
  reports.forEach(r => {
    const color = COLORS[r.category] || "#555";
    const done = r.status === "cleaned" || r.status === "dismissed";
    if (r.lat != null && r.lon != null) {
      const m = L.circleMarker([r.lat, r.lon], {radius: 6 + r.severity * 3, color,
        fillColor: color, fillOpacity: done ? 0.2 : 0.7}).addTo(layer);
      const pop = el("div");
      pop.append(el("b", `#${r.id} ${LABELS[r.category] || r.category}`), el("br"),
                 el("span", r.summary_en || ""), el("br"),
                 el("span", r.summary_ar || "", "ar"));
      m.bindPopup(pop);
    }
    const item = el("div", undefined, "item");
    const tag = el("span", LABELS[r.category] || r.category, "tag");
    tag.style.background = color;
    item.append(tag, el("span", `  #${r.id} · severity ${r.severity}/3`, "status"),
                el("div", r.summary_en || ""), el("div", r.summary_ar || "", "ar"),
                el("div", `${STATUS[r.status] || r.status} · ${r.created_at.replace("T"," ").slice(0,16)} UTC`, "status"));
    if (r.photo) { const img = el("img"); img.src = `/media/${r.photo}`; img.alt = "Report photo";
                   img.loading = "lazy"; item.append(img); }
    const admin = el("div", undefined, "admin");
    admin.style.display = tokenInput.value ? "flex" : "none";
    ["in_progress", "cleaned", "dismissed"].forEach(s => {
      const b = el("button", STATUS[s]); b.onclick = () => setStatus(r.id, s); admin.append(b);
    });
    item.append(admin);
    item.onclick = (e) => { if (e.target.tagName !== "BUTTON" && r.lat != null) map.setView([r.lat, r.lon], 13); };
    list.append(item);
  });
}

function renderStats(s) {
  const tiles = document.getElementById("tiles");
  tiles.replaceChildren();
  [[s.reports, "Reports · بلاغات"], [s.by_status.cleaned || 0, "Cleaned · تم تنظيفها"],
   [(s.by_status.open || 0) + (s.by_status.in_progress || 0), "Still open · مفتوحة"],
   [s.reporters, "Reporters · مبلّغون"], [s.volunteers, "Volunteers · متطوعون"]]
  .forEach(([n, label]) => { const t = el("div", undefined, "tile");
    t.append(el("b", String(n)), el("span", label)); tiles.append(t); });
}

async function load() {
  const [reports, stats] = await Promise.all([
    fetch("/api/reports").then(r => r.json()), fetch("/api/stats").then(r => r.json())]);
  window._reports = reports;
  render(reports); renderStats(stats);
}
load();
setInterval(load, 30000);
</script>
</body>
</html>
"""
