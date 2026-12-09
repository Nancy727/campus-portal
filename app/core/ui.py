"""Shared look and feel: a university-portal theme, masthead, navigation, ticker, live status strip, footer."""
import html
import os
from datetime import datetime, timedelta, timezone

import streamlit as st

from . import bootstrap

IST = timezone(timedelta(hours=5, minutes=30))
UNIVERSITY = os.getenv("UNIVERSITY_NAME", "Northbridge University")
TAGLINE = os.getenv("UNIVERSITY_TAGLINE", "Examination & Results Management System")
HELPLINE = os.getenv("HELPLINE", "1800-000-2026")


def esc(x):
    return html.escape(str(x))


def initials(name, n=2):
    words = [w for w in str(name).replace("&", " ").split() if w[:1].isalpha() and w.lower() not in ("of", "and", "the")]
    return "".join(w[0] for w in words[:n]).upper() or "U"


def crest(size=64):
    ini = esc(initials(UNIVERSITY))
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<defs><linearGradient id="cg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#F5C04A"/><stop offset="1" stop-color="#C8901A"/></linearGradient></defs>'
        '<path d="M32 3 L57 11 V30 C57 45 46 56 32 61 C18 56 7 45 7 30 V11 Z" fill="url(#cg)"/>'
        '<path d="M32 8 L52 14.5 V30 C52 42 43.5 51 32 55.5 C20.5 51 12 42 12 30 V14.5 Z" fill="#0B2552"/>'
        '<path d="M19 22 Q25.5 19 32 22 Q38.5 19 45 22 V31 Q38.5 28 32 31 Q25.5 28 19 31 Z" fill="#F5C04A" opacity=".95"/>'
        '<line x1="32" y1="22" x2="32" y2="31" stroke="#0B2552" stroke-width="1.2"/>'
        f'<text x="32" y="46" text-anchor="middle" font-family="Georgia,serif" font-size="12" font-weight="700" fill="#F5C04A">{ini}</text>'
        '</svg>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Merriweather:wght@700;900&display=swap');
:root { --navy:#0B2552; --navy2:#143A7B; --gold:#F2B33D; --gold2:#C8901A; --ink:#0F172A; --muted:#5B6B82;
        --line:#E3E8F0; --bg:#F3F5F9; --ok:#16A34A; --bad:#DC2626; }
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea, select { font-family:'Inter',sans-serif; }
.stApp { background: var(--bg); }
#MainMenu, footer, [data-testid="stDecoration"], header[data-testid="stHeader"] { display:none !important; }
.block-container { padding-top:0 !important; padding-bottom:0 !important; max-width:1240px; }
.bleed { margin-left:calc(50% - 50vw); margin-right:calc(50% - 50vw); }

/* ---- top bar + masthead ---- */
.topbar { background:#061733; color:#C9D4E8; font-size:.78rem; }
.topbar .in, .masthead .in, .ticker .in { max-width:1240px; margin:0 auto; padding:0 1rem; }
.topbar .in { display:flex; gap:22px; align-items:center; height:34px; flex-wrap:wrap; overflow:hidden; }
.topbar .right { margin-left:auto; display:flex; align-items:center; gap:7px; }
.dot { width:8px; height:8px; border-radius:50%; display:inline-block; }
.dot.ok { background:#22C55E; box-shadow:0 0 0 3px rgba(34,197,94,.25); animation:pulse 2s infinite; }
.dot.warn { background:#F59E0B; }
@keyframes pulse { 0%,100%{box-shadow:0 0 0 3px rgba(34,197,94,.25)} 50%{box-shadow:0 0 0 6px rgba(34,197,94,.08)} }
.nodepill { background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.18); padding:1px 8px; border-radius:99px;
            font-weight:700; letter-spacing:.06em; font-size:.7rem; }
.nodepill.blue { color:#93C5FD; } .nodepill.green { color:#86EFAC; }
.masthead { background:linear-gradient(100deg,#0B2552 0%,#143A7B 60%,#1E4C96 100%); color:#fff;
            border-bottom:4px solid var(--gold); position:relative; overflow:hidden; }
.masthead::after { content:""; position:absolute; right:-80px; top:-120px; width:420px; height:420px; border-radius:50%;
                   background:radial-gradient(circle, rgba(242,179,61,.18), transparent 65%); }
.masthead .in { display:flex; align-items:center; gap:18px; padding-top:18px; padding-bottom:18px; position:relative; z-index:1; }
.masthead .uni { font-family:'Merriweather',Georgia,serif; font-size:1.75rem; font-weight:900; letter-spacing:.02em; line-height:1.1; }
.masthead .sub { color:#F5D27A; font-weight:600; font-size:.92rem; margin-top:4px; letter-spacing:.03em; }
.masthead .meta { margin-left:auto; text-align:right; font-size:.8rem; color:#C9D4E8; line-height:1.55; }
.masthead .meta b { color:#fff; }

/* ---- navigation (st.page_link inside a keyed container) ---- */
.st-key-navbar { background:#fff; border-bottom:1px solid var(--line); box-shadow:0 2px 10px -6px rgba(11,37,82,.25);
                 margin-left:calc(50% - 50vw); margin-right:calc(50% - 50vw); padding:4px calc(50vw - 50% + 1rem); }
.st-key-navbar [data-testid="stHorizontalBlock"] { gap:4px; flex-wrap:wrap; }
.st-key-navbar [data-testid="stColumn"] { width:auto !important; flex:0 0 auto !important; min-width:0 !important; }
.st-key-navbar [data-testid="stPageLink"] a { border-radius:8px; padding:6px 14px; }
.st-key-navbar [data-testid="stPageLink"] a p { font-weight:600; color:var(--navy); font-size:.92rem; }
.st-key-navbar [data-testid="stPageLink"] a:hover { background:#EEF3FB; }
.st-key-navbar [data-testid="stPageLink-NavLink"][aria-current="page"],
.st-key-navbar [data-testid="stPageLink"] a[aria-current="page"] { background:var(--navy); }
.st-key-navbar [data-testid="stPageLink"] a[aria-current="page"] p { color:#fff; }

/* ---- ticker ---- */
.ticker { background:#FFF8E6; border-bottom:1px solid #F3DFA8; }
.ticker .in { display:flex; align-items:center; height:38px; gap:12px; overflow:hidden; }
.ticker .lbl { background:var(--bad); color:#fff; font-weight:800; font-size:.7rem; letter-spacing:.1em; padding:4px 10px;
               border-radius:4px; flex:0 0 auto; }
.ticker .track { overflow:hidden; flex:1; mask-image:linear-gradient(90deg,transparent,#000 4%,#000 96%,transparent); }
.ticker .move { display:inline-block; white-space:nowrap; animation:tick 38s linear infinite; padding-left:100%; }
.ticker .move span { margin-right:48px; color:#5A4410; font-size:.88rem; font-weight:500; }
.ticker .move span b { color:#9A3412; }
@keyframes tick { from{transform:translateX(0)} to{transform:translateX(-100%)} }

/* ---- page title band (canteen/admin) ---- */
.hero { background:#fff; border:1px solid var(--line); border-left:6px solid var(--gold); border-radius:14px;
        padding:22px 26px; margin:22px 0 20px; box-shadow:0 10px 30px -22px rgba(11,37,82,.5); }
.hero .eyebrow { text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; color:var(--gold2); font-weight:800; }
.hero h1 { color:var(--navy); font-family:'Merriweather',Georgia,serif; font-size:1.9rem; margin:4px 0 2px; padding:0; }
.hero p { margin:0; color:var(--muted); }

/* ---- live status strip ---- */
.live { display:grid; grid-template-columns:repeat(5,1fr); gap:12px; margin:18px 0 6px; }
.live .t { background:#fff; border:1px solid var(--line); border-radius:12px; padding:12px 14px; position:relative; overflow:hidden; }
.live .t::before { content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:var(--navy2); }
.live .t.g::before { background:var(--ok); } .live .t.y::before { background:var(--gold); }
.live .k { font-size:.7rem; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; font-weight:700; }
.live .v { font-size:1.35rem; font-weight:800; color:var(--ink); margin-top:2px; }
.live .s { font-size:.72rem; color:var(--muted); }
.live-cap { font-size:.75rem; color:var(--muted); display:flex; align-items:center; gap:6px; }
@media (max-width:900px){ .live{grid-template-columns:repeat(2,1fr);} .masthead .meta{display:none;} .masthead .uni{font-size:1.3rem;} }

/* ---- cards / forms ---- */
.card { background:#fff; border:1px solid var(--line); border-radius:14px; padding:20px 22px;
        box-shadow:0 12px 30px -24px rgba(11,37,82,.45); }
.card h4 { margin:0 0 10px; color:var(--navy); font-size:1.02rem; display:flex; align-items:center; gap:8px; }
.card ul { margin:0; padding-left:0; list-style:none; }
.card li { padding:9px 0; border-top:1px dashed var(--line); font-size:.88rem; color:#334155; display:flex; gap:10px; }
.card li:first-child { border-top:0; }
.card li .d { flex:0 0 auto; background:#EEF3FB; color:var(--navy2); font-weight:700; font-size:.72rem; padding:2px 7px; border-radius:6px; height:fit-content; }
.new { background:var(--bad); color:#fff; font-size:.62rem; font-weight:800; padding:1px 6px; border-radius:4px; margin-left:6px; letter-spacing:.06em; }
[data-testid="stForm"] { background:#fff; border:1px solid var(--line) !important; border-top:4px solid var(--navy) !important;
                         border-radius:14px; padding:22px 24px !important; box-shadow:0 18px 40px -28px rgba(11,37,82,.55); }
.stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
.stDownloadButton button[kind="primary"] { background:linear-gradient(180deg,#143A7B,#0B2552); border:1px solid #0B2552;
        font-weight:700; letter-spacing:.02em; }
.stButton button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button:hover { border-color:var(--gold); color:#fff; }
.formhead { display:flex; gap:12px; align-items:center; margin-bottom:6px; }
.formhead .ic { width:42px; height:42px; border-radius:10px; background:#EEF3FB; display:grid; place-items:center; font-size:1.3rem; }
.formhead .t1 { font-weight:800; color:var(--navy); font-size:1.12rem; }
.formhead .t2 { color:var(--muted); font-size:.82rem; }
.secure { font-size:.75rem; color:var(--muted); text-align:center; margin-top:4px; }

.notice { background:#fff; border:1px solid var(--line); border-radius:16px; padding:34px; text-align:center;
          max-width:680px; margin:18px auto; box-shadow:0 18px 40px -30px rgba(11,37,82,.5); }
.notice .icon { font-size:2.8rem; }
.notice h3 { margin:8px 0 6px; color:var(--navy); }
.notice p { color:var(--muted); margin:0; }

/* ---- waiting room ---- */
.queue { background:#fff; border:1px solid var(--line); border-radius:18px; padding:36px; text-align:center; max-width:640px;
         margin:26px auto; box-shadow:0 24px 50px -30px rgba(11,37,82,.6); }
.queue .pos { font-size:3.6rem; font-weight:900; color:var(--navy); line-height:1; margin:14px 0 4px; }
.queue .bar { height:10px; background:#EEF3FB; border-radius:99px; overflow:hidden; margin:18px 0 8px; }
.queue .bar div { height:100%; background:linear-gradient(90deg,var(--gold),var(--navy2)); border-radius:99px; transition:width .6s; }
.queue .tip { font-size:.85rem; color:var(--muted); }

/* ---- marksheet ---- */
.ms { background:#fff; border:1px solid var(--line); border-radius:16px; overflow:hidden; position:relative;
      box-shadow:0 24px 50px -32px rgba(11,37,82,.6); margin-top:20px; }
.ms-head { background:linear-gradient(100deg,#0B2552,#143A7B); color:#fff; display:flex; align-items:center; gap:14px; padding:16px 22px;
           border-bottom:3px solid var(--gold); }
.ms-head .t1 { font-family:'Merriweather',Georgia,serif; font-weight:900; font-size:1.2rem; }
.ms-head .t2 { color:#F5D27A; font-size:.82rem; font-weight:600; }
.ms-head .doc { margin-left:auto; text-align:right; font-size:.72rem; color:#C9D4E8; }
.ms-head .doc b { color:#fff; font-family:ui-monospace,monospace; font-size:.8rem; }
.ms-body { padding:20px 22px; position:relative; }
.ms-wm { position:absolute; right:30px; top:40px; opacity:.05; pointer-events:none; }
.who { display:flex; gap:18px; align-items:center; flex-wrap:wrap; }
.avatar { width:74px; height:74px; border-radius:14px; background:linear-gradient(135deg,#143A7B,#0B2552); color:#F5C04A;
          display:grid; place-items:center; font-weight:900; font-size:1.6rem; border:3px solid #F5D27A; }
.who .nm { font-size:1.4rem; font-weight:800; color:var(--ink); }
.who .grid { display:grid; grid-template-columns:repeat(4,auto); gap:4px 26px; margin-top:6px; }
.who .grid div { font-size:.82rem; color:var(--muted); } .who .grid b { color:var(--ink); display:block; font-size:.92rem; }
.stamp { margin-left:auto; border:3px solid; border-radius:10px; padding:6px 16px; font-weight:900; letter-spacing:.18em;
         transform:rotate(-8deg); font-size:1.15rem; }
.stamp.pass { color:var(--ok); border-color:var(--ok); background:rgba(22,163,74,.05); }
.stamp.fail { color:var(--bad); border-color:var(--bad); background:rgba(220,38,38,.05); }
.summary { display:grid; grid-template-columns:170px repeat(4,1fr); gap:14px; margin:20px 0; align-items:stretch; }
.ring { width:150px; height:150px; border-radius:50%; display:grid; place-items:center; margin:auto; }
.ring .inner { width:118px; height:118px; border-radius:50%; background:#fff; display:grid; place-items:center; text-align:center; }
.ring .num { font-size:2rem; font-weight:900; color:var(--navy); line-height:1; }
.ring .lab { font-size:.7rem; color:var(--muted); font-weight:700; letter-spacing:.1em; }
.stat { background:#F8FAFD; border:1px solid var(--line); border-radius:12px; padding:14px; display:flex; flex-direction:column; justify-content:center; }
.stat .k { font-size:.7rem; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; font-weight:700; }
.stat .v { font-size:1.45rem; font-weight:800; color:var(--ink); }
.stat .s { font-size:.75rem; color:var(--muted); }
@media (max-width:900px){ .summary{grid-template-columns:1fr 1fr;} .who .grid{grid-template-columns:repeat(2,auto);} }
table.marks { width:100%; border-collapse:separate; border-spacing:0; border:1px solid var(--line); border-radius:12px; overflow:hidden; font-size:.92rem; }
table.marks th { background:#0B2552; color:#fff; text-align:left; padding:11px 14px; font-weight:600; font-size:.8rem; letter-spacing:.05em; text-transform:uppercase; }
table.marks td { padding:11px 14px; border-top:1px solid #EEF2F7; }
table.marks tr:nth-child(even) td { background:#FAFBFD; }
table.marks tfoot td { background:#FFF8E6; font-weight:800; color:var(--navy); }
.mbar { height:6px; background:#EEF2F7; border-radius:99px; width:110px; display:inline-block; vertical-align:middle; margin-left:8px; overflow:hidden; }
.mbar i { display:block; height:100%; border-radius:99px; }
.chip { display:inline-block; min-width:36px; text-align:center; padding:3px 9px; border-radius:7px; font-weight:800; font-size:.82rem; }
.g-top { background:#DCFCE7; color:#166534; } .g-mid { background:#DBEAFE; color:#1E40AF; }
.g-low { background:#FEF3C7; color:#92400E; } .g-fail { background:#FEE2E2; color:#991B1B; }
.ms-foot { display:flex; justify-content:space-between; align-items:flex-end; gap:20px; padding:14px 22px 20px; font-size:.75rem; color:var(--muted); flex-wrap:wrap; }
.sign { text-align:center; } .sign .ln { font-family:'Brush Script MT',cursive; font-size:1.4rem; color:var(--navy2); }
.sign .who2 { border-top:1px solid #94A3B8; padding-top:3px; font-weight:700; color:#334155; }
.served { font-size:.75rem; color:var(--muted); text-align:right; margin-top:6px; }

/* ---- canteen bits (kept) ---- */
.food { font-size:2.4rem; line-height:1; }
.veg { display:inline-block; width:12px; height:12px; border:2px solid; border-radius:3px; position:relative; top:1px; margin-right:4px; }
.veg.v { border-color:#16A34A; } .veg.n { border-color:#B91C1C; }
.price { font-weight:800; font-size:1.05rem; color:var(--navy); }
.muted { color:var(--muted); font-size:.88rem; }
.steps { display:flex; gap:6px; margin:14px 0; }
.step { flex:1; text-align:center; padding:10px 6px; border-radius:10px; background:#EEF2F7; color:#94A3B8; font-weight:600; font-size:.9rem; }
.step.done { background:#DBEAFE; color:#1E40AF; }
.step.now { background:var(--navy); color:#fff; box-shadow:0 6px 16px -6px rgba(11,37,82,.7); }
.order-id { font-size:2.6rem; font-weight:900; color:var(--navy); letter-spacing:.02em; }
.badge { padding:6px 14px; border-radius:999px; font-weight:700; font-size:.85rem; }
.badge.pass { background:#DCFCE7; color:#166534; } .badge.fail { background:#FEE2E2; color:#991B1B; }
div[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:12px; padding:14px 16px; }
[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; }

/* ---- footer ---- */
.foot { background:#061733; color:#AEBBD3; margin-top:48px; }
.foot .in { max-width:1240px; margin:0 auto; padding:34px 1rem 10px; display:grid; grid-template-columns:1.6fr 1fr 1fr 1.2fr; gap:28px; }
.foot h5 { color:#F5D27A; font-size:.8rem; letter-spacing:.12em; text-transform:uppercase; margin:0 0 10px; }
.foot p, .foot li { font-size:.84rem; line-height:1.7; margin:0; }
.foot ul { list-style:none; padding:0; margin:0; }
.foot .brand { display:flex; gap:12px; align-items:center; color:#fff; font-family:'Merriweather',serif; font-weight:900; font-size:1.1rem; margin-bottom:8px; }
.foot .base { border-top:1px solid rgba(255,255,255,.08); max-width:1240px; margin:0 auto; padding:12px 1rem 18px; font-size:.75rem;
              display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; color:#7F8FAD; }
@media (max-width:900px){ .foot .in{grid-template-columns:1fr 1fr;} }
</style>
"""

NAV = [
    ("views/results.py", "Results", "🎓"),
    ("views/canteen.py", "Campus Dining", "🍽️"),
    ("views/admin.py", "Exam Cell Login", "🔐"),
]


def _html(s):
    st.markdown(s, unsafe_allow_html=True)


def ticker(items):
    body = "".join(f"<span>{t}</span>" for t in items)
    _html(f'<div class="bleed ticker"><div class="in"><span class="lbl">LATEST</span>'
          f'<div class="track"><div class="move">{body}</div></div></div></div>')


def setup():
    """Call at the top of every page: theme, masthead, navigation, start-up checks."""
    _html(CSS)
    now = datetime.now(IST)
    color = os.getenv("APP_COLOR", "local").lower()
    _html(
        '<div class="bleed">'
        '<div class="topbar"><div class="in">'
        f'<span>📅 {now:%A, %d %B %Y}</span>'
        f'<span>📞 Exam helpline: <b>{esc(HELPLINE)}</b> (toll-free, 9 AM to 6 PM)</span>'
        f'<span class="right"><span class="dot ok"></span> All systems operational'
        f'<span class="nodepill {esc(color)}">NODE {esc(color.upper())}</span></span>'
        '</div></div>'
        '<div class="masthead"><div class="in">'
        f'{crest(68)}'
        f'<div><div class="uni">{esc(UNIVERSITY.upper())}</div><div class="sub">{esc(TAGLINE)}</div></div>'
        f'<div class="meta">Academic session <b>{now.year}-{str(now.year + 1)[2:]}</b><br>'
        'Controller of Examinations<br>Office of the Registrar</div>'
        '</div></div></div>')

    with st.container(key="navbar"):
        cols = st.columns(len(NAV))
        for col, (page, label, icon) in zip(cols, NAV):
            col.page_link(page, label=label, icon=icon)

    try:
        bootstrap.boot()
    except Exception:
        notice("🛠️", "We're having a little trouble",
               "The portal couldn't reach its database. Our systems are recovering automatically, "
               "so please try again in a minute.")
        footer()
        st.stop()


def hero(title, subtitle, eyebrow=""):
    _html(f'<div class="hero"><div class="eyebrow">{esc(eyebrow)}</div>'
          f'<h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>')


def notice(icon, title, text):
    _html(f'<div class="notice"><div class="icon">{icon}</div><h3>{esc(title)}</h3><p>{esc(text)}</p></div>')


def live_tiles(snap):
    """The live status strip. snap comes from traffic.snapshot()."""
    if not snap:
        _html('<div class="live-cap"><span class="dot warn"></span> Live statistics are temporarily unavailable.</div>')
        return
    p95 = f'{snap["p95_ms"]:.0f} ms' if snap["p95_ms"] is not None else "–"
    hit = f'{snap["hit_rate"]:.0f}%' if snap["hit_rate"] is not None else "–"
    tiles = [
        ("", "Students online", f'{snap["online"]:,}', "active in the last 30 s"),
        ("g", "Results served", f'{snap["lookups"]:,}', "since publication"),
        ("y", "Cache hit rate", hit, "answered from Redis"),
        ("g", "Response time", p95, "95th percentile"),
        ("", "In waiting room", f'{snap["queued"]:,}', f'serving node: {esc(snap["node"]).upper()}'),
    ]
    body = "".join(f'<div class="t {c}"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'
                   for c, k, v, s in tiles)
    _html(f'<div class="live">{body}</div>'
          '<div class="live-cap"><span class="dot ok"></span> Live · updates every 10 seconds</div>')


def grade_chip(grade):
    cls = {"O": "g-top", "A+": "g-top", "A": "g-mid", "B+": "g-mid", "B": "g-mid",
           "C": "g-low", "P": "g-low"}.get(grade, "g-fail")
    return f'<span class="chip {cls}">{esc(grade)}</span>'


def status_steps(current, statuses):
    idx = statuses.index(current) if current in statuses else 0
    parts = []
    for i, s in enumerate(statuses):
        cls = "now" if i == idx else ("done" if i < idx else "")
        parts.append(f'<div class="step {cls}">{esc(s)}</div>')
    _html(f'<div class="steps">{"".join(parts)}</div>')


def footer():
    year = datetime.now(IST).year
    _html(
        '<div class="bleed foot"><div class="in">'
        f'<div><div class="brand">{crest(40)}<span>{esc(UNIVERSITY)}</span></div>'
        '<p>The official examination results portal. Built to stay online on result day, '
        'when the whole university checks in at once.</p></div>'
        '<div><h5>Students</h5><ul><li>Semester results</li><li>Download marksheet</li>'
        '<li>Re-evaluation (opens after results)</li><li>Campus dining pre-order</li></ul></div>'
        '<div><h5>Examination cell</h5><ul><li>Publish results</li><li>Bulk upload (CSV)</li>'
        '<li>Grading scheme</li><li>Exam calendar</li></ul></div>'
        f'<div><h5>Help desk</h5><p>📞 {esc(HELPLINE)} (toll-free)<br>✉️ exams@university.example<br>'
        'Mon to Sat · 9 AM to 6 PM</p></div>'
        '</div><div class="base">'
        f'<span>© {year} {esc(UNIVERSITY)} · Academic demo project, not an official university website</span>'
        '<span>Docker · Jenkins · Trivy · Prometheus · Grafana · AWS</span>'
        '</div></div>')
