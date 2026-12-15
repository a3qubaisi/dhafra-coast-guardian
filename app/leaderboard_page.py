"""أبطال الظفرة — public leaderboard of reporters who chose a nickname (Arabic / English)."""
from .i18n import HEAD as LANG_HEAD, TOGGLE, fill, title_en
from .pwa import head_tags

LEADERBOARD_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>أبطال الظفرة</title>
""" + title_en("Al Dhafra Heroes") + LANG_HEAD + head_tags("Coast Guardian", "#0b3b42") + """
<style>
  :root { --bg:#071a1d; --teal:#0f4a52; --teal2:#0b5d6b; --mint:#5fe0c8; --card:#13262a; --line:#21393e;
          --text:#eef7f5; --muted:#9bb5b1; --gold:#f5c542; --silver:#cfd8dc; --bronze:#d9925b; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif; background:var(--bg);
         color:var(--text); }
  header { display:flex; align-items:center; justify-content:space-between; gap:10px;
           padding:16px max(18px, calc((100vw - 980px) / 2)); }
  header a.back { color:var(--text); text-decoration:none; font-size:15px; opacity:.85; }
  header h1 { margin:0; font-size:18px; display:flex; gap:8px; align-items:center; }
  .lang { color:var(--mint); border-color:rgba(95,224,200,.5); padding:6px 12px; font-size:13px; }
  main { max-width:980px; margin:0 auto; padding:0 18px 40px; }
  .stage { border-radius:28px; padding:22px 16px 20px; margin-top:4px;
           background:radial-gradient(120% 90% at 50% 0%, #17646c 0%, var(--teal) 45%, #0a2d33 100%); }
  .tabs { display:flex; gap:6px; justify-content:center; margin-bottom:18px; }
  .tabs button { font:inherit; font-size:14px; border:1px solid rgba(255,255,255,.25); background:transparent;
                 color:var(--text); padding:7px 16px; border-radius:20px; cursor:pointer; }
  .tabs button.on { background:var(--mint); color:#062a2e; border-color:var(--mint); font-weight:700; }
  .podium { display:grid; grid-template-columns:1fr 1.15fr 1fr; align-items:end; gap:8px; min-height:190px; }
  .spot { text-align:center; }
  .spot.first { transform:translateY(-10px); }
  .avatar { position:relative; width:74px; height:74px; margin:0 auto 10px; border-radius:50%;
            display:flex; align-items:center; justify-content:center; font-size:26px; font-weight:800;
            color:#062a2e; border:3px solid rgba(255,255,255,.9); }
  .first .avatar { width:96px; height:96px; font-size:34px; }
  .medal { position:absolute; bottom:-10px; left:50%; transform:translateX(-50%); width:28px; height:28px;
           border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:14px;
           font-weight:800; color:#2b2100; border:2px solid #fff; }
  .m1 { background:var(--gold); } .m2 { background:var(--silver); } .m3 { background:var(--bronze); }
  .spot .name { font-weight:700; font-size:14px; line-height:1.25; min-height:36px; word-break:break-word; }
  .pill { display:inline-flex; gap:4px; align-items:center; margin-top:6px; padding:3px 10px; border-radius:14px;
          border:1px solid rgba(255,255,255,.3); font-size:13px; }
  .empty-spot .avatar { background:rgba(255,255,255,.08); color:rgba(255,255,255,.5); border-style:dashed; }
  .list { margin-top:14px; }
  .row { display:flex; align-items:center; gap:12px; padding:10px 12px; border-radius:16px; background:rgba(0,0,0,.18);
         margin-top:8px; }
  .row .rk { width:26px; text-align:center; font-weight:800; color:var(--muted); }
  .row .av { width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center;
             font-weight:800; color:#062a2e; flex:0 0 auto; }
  .row .who { flex:1; min-width:0; } .row .who b { display:block; }
  .row .who small { color:var(--muted); }
  .row .pts { font-weight:700; color:var(--mint); white-space:nowrap; }
  .row.me { outline:2px solid var(--mint); }
  .anon { text-align:center; color:var(--muted); font-size:13px; margin:12px 0 0; }
  .hero-title { text-align:center; margin:30px 0 6px; font-size:28px; }
  .lead { text-align:center; color:var(--muted); max-width:560px; margin:0 auto 22px; line-height:1.7; }
  .cards { display:grid; gap:14px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:22px; padding:18px 18px;
          display:flex; gap:16px; align-items:flex-start; }
  .card .ic { width:52px; height:52px; border-radius:50%; border:2px solid var(--mint); color:var(--mint);
              display:flex; align-items:center; justify-content:center; font-size:22px; flex:0 0 auto; }
  .card h3 { margin:2px 0 6px; font-size:19px; } .card p { margin:0; color:var(--muted); line-height:1.7; }
  .levels { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }
  .levels span { background:rgba(95,224,200,.1); border:1px solid rgba(95,224,200,.35); border-radius:14px;
                 padding:4px 10px; font-size:13px; color:var(--text); }
  .cta { display:block; text-align:center; text-decoration:none; background:var(--mint); color:#062a2e;
         font-weight:800; padding:15px; border-radius:16px; margin-top:18px; font-size:17px; }
  .note { text-align:center; color:var(--muted); font-size:12px; margin-top:14px; }
  @media (min-width:900px) {
    .stage { padding:30px 40px; } .podium { min-height:230px; }
    .cards { grid-template-columns:1fr 1fr 1fr; }
    .avatar { width:90px; height:90px; font-size:30px; } .first .avatar { width:118px; height:118px; font-size:40px; }
  }
</style>
</head>
<body>
<header>
  <a class="back" href="/app">‹ {{البلاغ|Report}}</a>
  <h1>🏆 {{أبطال الظفرة|Al Dhafra Heroes}}</h1>
  """ + TOGGLE + """
</header>
<main>
  <section class="stage">
    <div class="tabs">
      <button type="button" data-period="month" class="on">{{هذا الشهر|This month}}</button>
      <button type="button" data-period="all">{{كل الوقت|All time}}</button>
    </div>
    <div class="podium" id="podium"></div>
    <div class="list" id="list"></div>
    <p class="anon" id="anon"></p>
  </section>

  <h2 class="hero-title">{{ملتقى أبطال الظفرة|Al Dhafra community heroes}}</h2>
  <p class="lead">{{صوّر المشاكل البيئية في سواحل وصحراء الظفرة وأبلغ عنها. كل بلاغ يساعد فرق التنظيف ويرفعك في قائمة الأبطال.|Photograph environmental problems on Al Dhafra's coast and desert and report them. Every report helps the clean-up teams and moves you up the heroes list.}}</p>

  <div class="cards">
    <div class="card"><div class="ic">🎖️</div><div>
      <h3>{{ارتقِ في القائمة|Climb the list}}</h3>
      <p>{{كل بلاغ = 10 نقاط، مع صورة +5، ولين يتنظف المكان +10. تُحسب أول 5 بلاغات في اليوم.|Each report = 10 points, +5 with a photo, +10 when the place gets cleaned. The first 5 reports a day count.}}</p>
    </div></div>
    <div class="card"><div class="ic">⭐</div><div>
      <h3>{{المستويات|Levels}}</h3>
      <p>{{اجمع النقاط وارفع مستواك:|Collect points to level up:}}</p>
      <div class="levels">
        <span>🌱 {{مبتدئ|Starter}}</span><span>🛡️ {{حارس · 50|Guardian · 50}}</span>
        <span>🏅 {{بطل · 150|Hero · 150}}</span><span>👑 {{أسطورة الظفرة · 400|Al Dhafra Legend · 400}}</span>
      </div>
    </div></div>
    <div class="card"><div class="ic">🔒</div><div>
      <h3>{{اسمك باختيارك|Your name, your choice}}</h3>
      <p>{{بلاغاتك مجهولة دائماً. تظهر في القائمة فقط إذا اخترت اسماً مستعاراً.|Your reports are always anonymous. You only appear on the list if you choose a nickname.}}</p>
    </div></div>
  </div>
  <a class="cta" href="/app#hero">{{انضم إلى قائمة الأبطال|Join the heroes list}}</a>
  <p class="note">{{البلاغات المستبعدة لا تُحسب.|Dismissed reports don't count.}}</p>
</main>

<script>
const COLORS = ["#5fe0c8", "#f5c542", "#9ad0ff", "#ffb4a2", "#c3f584", "#e0b3ff", "#ffd59a"];
function color(name) { let h = 0; for (const ch of name) h = (h * 31 + ch.codePointAt(0)) >>> 0; return COLORS[h % COLORS.length]; }
function initials(name) {
  const parts = name.trim().split(/\\s+/), first = [...parts[0]][0] || "?";
  if (/[\\u0600-\\u06FF]/.test(first)) return first;          // Arabic: one clear letter
  return (parts.length > 1 ? first + ([...parts[1]][0] || "") : [...parts[0]].slice(0, 2).join("")).toUpperCase();
}
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function nf(n) { return Number(n).toLocaleString("en-US"); }
let MY = null;
try { MY = localStorage.getItem("cg_hero_name"); } catch (e) {}

function spot(h, place) {
  const d = el("div", "spot" + (place === 1 ? " first" : "") + (h ? "" : " empty-spot"));
  const av = el("div", "avatar", h ? initials(h.name) : "?");
  if (h) av.style.background = color(h.name);
  const m = el("span", "medal m" + place, nf(place)); av.append(m);
  d.append(av, el("div", "name", h ? h.name : T("مكانك هنا", "Your spot")));
  if (h) { const p = el("span", "pill", "⭐ " + nf(h.points)); d.append(p); }
  return d;
}

async function load(period) {
  document.querySelectorAll(".tabs button").forEach(b => b.classList.toggle("on", b.dataset.period === period));
  let data;
  try { data = await (await fetch("/api/leaderboard?period=" + period)).json(); }
  catch (e) { document.getElementById("anon").textContent = T("تعذر التحميل، حاول مرة أخرى", "Couldn't load, please try again"); return; }
  const H = data.heroes, pod = document.getElementById("podium"), list = document.getElementById("list");
  pod.innerHTML = ""; list.innerHTML = "";
  pod.append(spot(H[1], 2), spot(H[0], 1), spot(H[2], 3));
  H.slice(3).forEach(h => {
    const r = el("div", "row" + (MY && h.name === MY ? " me" : ""));
    const av = el("div", "av", initials(h.name)); av.style.background = color(h.name);
    const who = el("div", "who"); who.append(el("b", null, h.name),
      el("small", null, `${h.level.icon} ${T(h.level.ar, h.level.en)} · ${nf(h.reports)} ${T(h.reports >= 3 && h.reports <= 10 ? "بلاغات" : "بلاغ", h.reports === 1 ? "report" : "reports")}`));
    r.append(el("div", "rk", nf(h.rank)), av, who, el("div", "pts", "⭐ " + nf(h.points)));
    list.append(r);
  });
  if (!H.length) list.append(el("p", "anon", T("كن أول بطل هذا الشهر! أرسل بلاغاً واختر اسمك.", "Be this month's first hero! Send a report and choose your name.")));
  document.getElementById("anon").textContent = data.anonymous
    ? T(`+ ${nf(data.anonymous)} مبلّغ آخر بدون اسم`, `+ ${nf(data.anonymous)} more reporters without a name`) : "";
}
document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => load(b.dataset.period));
load("month");
</script>
</body>
</html>
"""

LEADERBOARD_HTML = fill(LEADERBOARD_HTML)
