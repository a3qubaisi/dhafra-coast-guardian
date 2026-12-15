"""Home page: the fort, the dunes and the sea behind the name, two clear actions, live numbers,
how it works, the latest reports and the heroes. Same look and feel as Dhafra Souq's home."""
from .i18n import HEAD as LANG_HEAD, TOGGLE, fill, title_en
from .pwa import head_tags

HOME_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>حارس ساحل الظفرة</title>
""" + title_en("Dhafra Coast Guardian") + LANG_HEAD + head_tags("Coast Guardian", "#0b5d6b") + """
<meta name="description" content="Report waste, oil and harmed wildlife on Al Dhafra's coast in seconds.">
<style>
  :root { --sea:#0b5d6b; --sea2:#11798a; --sand:#f4ead7; --ink:#1d2b2f; --muted:#5d6b70; --gold:#c9963d; }
  * { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
  html { scroll-behavior:smooth; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif; background:var(--sand); color:var(--ink); }
  a { color:inherit; }

  /* top bar: transparent over the picture, frosted once you scroll */
  .top { position:fixed; inset:0 0 auto 0; z-index:20; display:flex; align-items:center; justify-content:space-between;
         gap:10px; padding:calc(12px + env(safe-area-inset-top)) clamp(14px, 2.5vw, 40px) 12px; transition:background .25s, box-shadow .25s; }
  .top.solid { background:rgba(244,234,215,.86); backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px);
               box-shadow:0 1px 0 rgba(11,93,107,.14); }
  .name { display:inline-flex; align-items:center; height:36px; line-height:2; padding:0 16px; border-radius:22px;
          background:rgba(255,255,255,.72); border:1px solid var(--sea); color:var(--sea); font-weight:800; font-size:16px;
          text-decoration:none; white-space:nowrap; }
  .top.solid .name { background:transparent; border-color:transparent; padding:0 4px; }
  .right { display:flex; align-items:center; gap:8px; }
  .top .lang { color:var(--sea); background:rgba(255,255,255,.72); border-color:var(--sea); }
  .ghost { text-decoration:none; color:var(--sea); background:rgba(255,255,255,.72); border:1px solid var(--sea);
           border-radius:22px; padding:8px 14px; font-size:14px; font-weight:600; white-space:nowrap; }
  .pill { text-decoration:none; background:var(--sea); color:#fff; border-radius:22px; padding:9px 16px;
          font-size:14px; font-weight:700; white-space:nowrap; }
  @media (max-width:520px) { .ghost .w { display:none; } .name { font-size:15px; padding:0 12px; } .top .pill { display:none; } }
  @media (max-width:360px) { .right { gap:5px; } .name { font-size:13.5px; padding:0 10px; } .top .lang, .ghost, .pill { font-size:12.5px; padding:7px 9px; } }

  /* hero */
  .hero { position:relative; isolation:isolate; overflow:hidden; min-height:100vh; display:flex; flex-direction:column;
          align-items:center; text-align:center; padding:96px 22px 64px; }
  .hero::before { content:""; position:absolute; inset:0; z-index:-1;
    background:radial-gradient(ellipse 46% 20% at 50% 17%, rgba(244,234,215,.82) 0%, rgba(244,234,215,.45) 55%, transparent 100%),
               linear-gradient(180deg, rgba(244,234,215,.28) 0%, rgba(244,234,215,.06) 32%, rgba(244,234,215,.18) 62%,
                               rgba(244,234,215,.82) 88%, var(--sand) 100%),
               url("/hero-1344.webp") center 55% / cover no-repeat; }
  @media (max-width:699px) { .hero::before {
    background:radial-gradient(ellipse 85% 16% at 50% 17%, rgba(244,234,215,.85) 0%, rgba(244,234,215,.45) 60%, transparent 100%),
               linear-gradient(180deg, rgba(244,234,215,.2) 0%, rgba(244,234,215,.04) 30%, rgba(244,234,215,.15) 60%,
                               rgba(244,234,215,.85) 88%, var(--sand) 100%),
               url("/hero-756.webp") center 40% / cover no-repeat; } }
  .eyebrow { margin:0 0 8px; color:var(--sea); font-weight:700; font-size:15px; }
  .lead { margin:0 auto; max-width:620px; font-size:clamp(16px, 2.2vw, 20px); line-height:1.7; color:#33302b; }
  .actions { display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin-top:20px; }
  .btn { display:inline-flex; align-items:center; gap:8px; text-decoration:none; border-radius:30px; padding:14px 24px;
         font-size:16px; font-weight:700; box-shadow:0 8px 22px rgba(11,93,107,.22); }
  .btn.main { background:var(--sea); color:#fff; }
  .btn.alt { background:rgba(255,255,255,.85); color:var(--sea); border:1px solid var(--sea); box-shadow:none; }
  .stats { margin-top:auto; display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:10px; width:min(860px, 100%); }
  .stat { background:rgba(255,255,255,.78); backdrop-filter:blur(6px); -webkit-backdrop-filter:blur(6px); border-radius:16px; padding:12px 8px; }
  .stat b { display:block; font-size:clamp(22px, 4vw, 30px); color:var(--sea); }
  .stat span { font-size:13px; color:var(--muted); }
  @media (max-width:520px) { .stats { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
  .cue { position:absolute; bottom:18px; left:50%; transform:translateX(-50%); color:var(--sea); font-size:26px;
         text-decoration:none; animation:bob 2s ease-in-out infinite; }
  @keyframes bob { 50% { transform:translate(-50%, 6px); } }

  /* sections */
  section.block { max-width:1100px; margin:0 auto; padding:34px 18px; scroll-margin-top:70px; }
  h2 { font-size:clamp(22px, 3vw, 28px); color:var(--sea); margin:0 0 16px; text-align:center; }
  .steps { display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:14px; }
  .step { background:#fff; border-radius:18px; padding:18px; box-shadow:0 2px 10px rgba(0,0,0,.04); }
  .step i { font-style:normal; font-size:28px; } .step b { display:block; margin:8px 0 4px; font-size:17px; }
  .step p { margin:0; color:var(--muted); font-size:14px; line-height:1.6; }
  @media (max-width:760px) { .steps { grid-template-columns:1fr; } }
  .latest { display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; }
  @media (max-width:900px) { .latest { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
  @media (max-width:560px) { .latest { grid-template-columns:1fr; } }
  .rep { background:#fff; border-radius:16px; padding:14px; display:flex; flex-direction:column; gap:6px; }
  .rep .tags { display:flex; gap:6px; flex-wrap:wrap; }
  .tag { color:#fff; font-size:12px; border-radius:10px; padding:2px 9px; }
  .rep p { margin:0; font-size:14.5px; line-height:1.55; }
  .rep small { color:var(--muted); font-size:12.5px; }
  .more { text-align:center; margin-top:16px; }
  .more a { color:var(--sea); font-weight:700; text-decoration:none; }
  .heroes { background:linear-gradient(135deg, #0b5d6b, #0f3e48); color:#fff; border-radius:22px; padding:22px;
            display:flex; gap:18px; align-items:center; justify-content:space-between; flex-wrap:wrap; }
  .heroes h2 { color:#fff; text-align:start; margin:0 0 6px; }
  .heroes p { margin:0; opacity:.85; font-size:14.5px; }
  .podium { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; }
  .podium span { background:rgba(255,255,255,.12); border-radius:14px; padding:6px 12px; font-size:14px; }
  .heroes .btn.main { background:#5fe0c4; color:#0b3a42; }
  footer { text-align:center; color:var(--muted); font-size:12.5px; padding:18px 18px 40px; line-height:1.7; }
  @media (prefers-reduced-motion:reduce) { .cue { animation:none; } html { scroll-behavior:auto; } }
</style>
</head>
<body>
<nav class="top" id="top">
  <a class="name" href="/">{{حارس ساحل الظفرة|Dhafra Coast Guardian}}</a>
  <div class="right">""" + TOGGLE + """
    <a class="ghost" href="/map" aria-label="Map">🗺️<span class="w"> {{الخريطة|Map}}</span></a>
    <a class="pill" href="/app">📷 {{أبلغ|Report}}</a>
  </div>
</nav>

<section class="hero">
  <h1 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">{{حارس ساحل الظفرة|Dhafra Coast Guardian}}</h1>
  <p class="eyebrow">{{ساحل وصحراء الظفرة|Al Dhafra's coast and desert}}</p>
  <p class="lead">{{صوّر النفايات أو بقعة الزيت أو الحيوان المصاب وأرسلها، والذكاء الاصطناعي يصنفها ويحطها على الخريطة لفرق التنظيف|Snap waste, an oil patch or a hurt animal and send it — AI sorts it and puts it on the map for the clean-up teams}}</p>
  <div class="actions">
    <a class="btn main" href="/app">📷 {{أبلغ عن مشكلة|Report a problem}}</a>
    <a class="btn alt" href="/map">🗺️ {{شوف الخريطة|See the map}}</a>
  </div>
  <div class="stats" aria-live="polite">
    <div class="stat"><b id="sReports">–</b><span>{{بلاغات|Reports}}</span></div>
    <div class="stat"><b id="sCleaned">–</b><span>{{تم تنظيفها|Cleaned}}</span></div>
    <div class="stat"><b id="sOpen">–</b><span>{{مفتوحة|Still open}}</span></div>
    <div class="stat"><b id="sUrgent">–</b><span>{{عاجلة|Urgent}}</span></div>
  </div>
  <a class="cue" href="#how" aria-label="Scroll down">⌄</a>
</section>

<section class="block" id="how">
  <h2>{{كيف يشتغل؟|How it works}}</h2>
  <div class="steps">
    <div class="step"><i>📷</i><b>{{١. صوّر|1. Snap}}</b><p>{{صوّر المشكلة أو اختر صورة، وتقدر تسجل رسالة صوتية أو تكتب وصف قصير.|Take or choose a photo, and add a voice note or a short note if you like.}}</p></div>
    <div class="step"><i>🤖</i><b>{{٢. الذكاء الاصطناعي يصنفها|2. AI sorts it}}</b><p>{{نفايات، زيت، أو حياة برية في خطر، ومدى خطورتها، مع موقعك بالضبط.|Waste, oil or wildlife at risk, how urgent it is, and the exact location.}}</p></div>
    <div class="step"><i>🧹</i><b>{{٣. فرق التنظيف تتحرك|3. Teams act}}</b><p>{{البلاغ يطلع على الخريطة ويوصل للمتطوعين القريبين، وتكسب نقاط في قائمة الأبطال.|It goes on the map and alerts nearby volunteers, and you earn points on the heroes list.}}</p></div>
  </div>
</section>

<section class="block" id="latest">
  <h2>{{آخر البلاغات|Latest reports}}</h2>
  <div class="latest" id="latestList"></div>
  <p class="more"><a href="/map">{{كل البلاغات على الخريطة ‹|All reports on the map ›}}</a></p>
</section>

<section class="block">
  <div class="heroes">
    <div>
      <h2>🏆 {{أبطال الظفرة|Al Dhafra Heroes}}</h2>
      <p>{{كل بلاغ = ١٠ نقاط، مع صورة +٥، ولين ينظف المكان +١٠.|Every report = 10 points, +5 with a photo, +10 when the place gets cleaned.}}</p>
      <div class="podium" id="podium"></div>
    </div>
    <a class="btn main" href="/leaderboard">{{شوف القائمة|See the list}}</a>
  </div>
</section>

<footer>
  {{نحفظ فقط صورة المشكلة ووصفها وموقعها. اسمك في قائمة الأبطال اختياري وتقدر تكتب اسم مستعار، ورقمك اختياري نستخدمه بس للتواصل معك إذا فزت بجائزة. يرجى عدم تصوير وجوه الناس.|We keep only the problem's photo, description and location. Your name on the heroes list is optional and can be a nickname; your number is optional and only used to contact you if you win a prize. Please don't photograph people's faces.}}
</footer>

<script>
(function () {
  var top = document.getElementById('top');
  function onScroll() { top.classList.toggle('solid', scrollY > 40); }
  addEventListener('scroll', onScroll, {passive: true}); onScroll();
  var LABELS = {waste: ["نفايات", "Waste", "#c47f17"], oil: ["بقعة زيت", "Oil", "#3d3d3d"],
                wildlife: ["حياة برية", "Wildlife", "#c0392b"], other: ["أخرى", "Other", "#2f7d32"]};
  var STATUS = {open: ["مفتوح", "Open"], in_progress: ["قيد المعالجة", "In progress"], cleaned: ["تم التنظيف", "Cleaned"],
                dismissed: ["مستبعد", "Dismissed"]};
  function nf(n) { return Number(n || 0).toLocaleString('en-US'); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function when(iso) { try { return new Date(iso + (/Z|\\+/.test(iso) ? '' : 'Z')).toLocaleDateString(T('ar-AE', 'en-GB'), {day: 'numeric', month: 'short'}); } catch (e) { return ''; } }
  fetch('/api/stats').then(function (r) { return r.json(); }).then(function (s) {
    var by = s.by_status || {};
    document.getElementById('sReports').textContent = nf(s.reports);
    document.getElementById('sCleaned').textContent = nf(by.cleaned);
    document.getElementById('sOpen').textContent = nf((by.open || 0) + (by.in_progress || 0));
  }).catch(function () {});
  fetch('/api/reports').then(function (r) { return r.json(); }).then(function (list) {
    document.getElementById('sUrgent').textContent = nf(list.filter(function (r) {
      return r.severity >= 3 && (r.status === 'open' || r.status === 'in_progress'); }).length);
    var box = document.getElementById('latestList');
    list = list.filter(function (r) { return r.lat != null; }).slice(0, 6);
    if (!list.length) { box.append(el('p', null, T('لا توجد بلاغات بعد — كن أول من يبلّغ!', 'No reports yet — be the first!'))); return; }
    list.forEach(function (r) {
      var lb = LABELS[r.category] || LABELS.other, st = STATUS[r.status] || [r.status, r.status];
      var card = el('a', 'rep'); card.href = '/map'; card.style.textDecoration = 'none';
      var tags = el('div', 'tags'), t = el('span', 'tag', T(lb[0], lb[1])); t.style.background = lb[2]; tags.append(t);
      if (r.sample) { var s = el('span', 'tag', T('مثال', 'Sample')); s.style.background = '#8a7f72'; tags.append(s); }
      card.append(tags, el('p', null, T(r.summary_ar || r.summary_en || '', r.summary_en || r.summary_ar || '')),
                  el('small', null, T(st[0], st[1]) + ' · ' + T('الخطورة', 'severity') + ' ' + r.severity + '/3 · ' + when(r.created_at)));
      box.append(card);
    });
  }).catch(function () {});
  fetch('/api/leaderboard?period=month').then(function (r) { return r.json(); }).then(function (d) {
    var box = document.getElementById('podium'), medals = ['🥇', '🥈', '🥉'];
    (d.heroes || []).slice(0, 3).forEach(function (h, i) { box.append(el('span', null, medals[i] + ' ' + h.name + ' · ' + nf(h.points) + ' ⭐')); });
  }).catch(function () {});
})();
</script>
</body>
</html>
"""

HOME_HTML = fill(HOME_HTML)
