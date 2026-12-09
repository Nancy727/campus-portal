"""Results page: the heart of the portal, built for the result-day rush."""
import hashlib
import re
import time
import uuid

import streamlit as st

from core import pdf, results, traffic, ui

ui.setup()
status = results.portal_status()
exam = status["exam"]


def session_id():
    """One ID per browser that survives page refreshes.

    A refresh opens a brand-new Streamlit session, so an ID kept only in session_state would count the
    same student again on every refresh. Streamlit gives each browser a cookie (_streamlit_xsrf) that stays
    the same across refreshes and tabs, so we derive the ID from it (hashed, never stored raw).
    That also means opening ten tabs doesn't let someone take ten places in the queue.
    Fallbacks: an ?sid= in the URL, then a random ID for this session.
    """
    if st.session_state.get("sid"):
        return st.session_state["sid"]
    sid = None
    try:
        cookie = st.context.cookies.get("_streamlit_xsrf")
        if cookie:
            parts = cookie.split("|")
            if len(parts) >= 3 and parts[0] == "2":
                # Format "2|mask|masked_token|time": the mask is re-randomised on every page load,
                # so un-mask it to get the token, which stays the same for this browser.
                mask, masked = bytes.fromhex(parts[1]), bytes.fromhex(parts[2])
                token = bytes(b ^ mask[i % len(mask)] for i, b in enumerate(masked))
            else:
                token = cookie.encode()
            sid = hashlib.sha256(token).hexdigest()[:16]
    except Exception:
        pass
    if not sid:
        q = st.query_params.get("sid")
        sid = q if q and re.fullmatch(r"[0-9a-f]{16}", q) else uuid.uuid4().hex[:16]
        try:
            st.query_params["sid"] = sid
        except Exception:
            pass
    st.session_state["sid"] = sid
    return sid


sid = session_id()

if status["published"]:
    ui.ticker([
        f"<b>RESULT DECLARED:</b> {ui.esc(exam)}",
        "Enter your roll number and registration number exactly as printed on your admit card",
        "<b>Heavy traffic expected:</b> if the portal is busy you'll be queued automatically, and refreshing won't lose your place",
        "Re-evaluation applications open 72 hours after result declaration",
        f"Exam helpline: <b>{ui.esc(ui.HELPLINE)}</b> (toll-free, 9 AM to 6 PM)",
    ])
else:
    ui.ticker([
        f"Results for <b>{ui.esc(exam)}</b> will be announced on this portal",
        "No need to keep refreshing: results appear for everyone at the same moment",
        "Pre-order lunch from Campus Dining and skip the queue",
    ])


# ---------------- virtual waiting room ----------------
@st.fragment(run_every="5s")
def waiting_room():
    s = results.portal_status()
    admitted, pos, qlen = traffic.admit(sid, s["capacity"])
    if admitted or not s["waiting_room"]:
        st.session_state.pop("q_start", None)
        st.rerun()
    start = st.session_state.setdefault("q_start", pos)
    done = 0 if start <= 1 else max(0, min(100, round(100 * (start - pos) / (start - 1))))
    eta = max(1, round(pos / max(s["capacity"], 1) * 1.5))
    st.markdown(
        '<div class="queue">'
        '<div style="font-size:2.4rem">⏳</div>'
        '<h3 style="color:#0B2552;margin:6px 0 2px">You are in the virtual queue</h3>'
        '<div class="tip">Thousands of students are checking results right now. To keep the portal fast for everyone, '
        'we let students in a few at a time.</div>'
        f'<div class="pos">#{pos:,}</div><div class="tip">your place in line · {qlen:,} waiting</div>'
        f'<div class="bar"><div style="width:{done}%"></div></div>'
        f'<div class="tip">Estimated wait: about <b>{eta} min</b>. This page updates by itself. '
        'Refreshing is safe: you keep your place in line.</div>'
        '</div>', unsafe_allow_html=True)


if status["published"] and status["waiting_room"]:
    ok, _, _ = traffic.admit(sid, status["capacity"])
    if not ok:
        traffic.heartbeat(sid)
        waiting_room()
        ui.footer()
        st.stop()


# ---------------- live status strip ----------------
@st.fragment(run_every="10s")
def live_strip():
    traffic.heartbeat(sid)
    s = results.portal_status()
    if s["published"] and s["waiting_room"]:
        traffic.admit(sid, s["capacity"])   # keeps this student's slot while the tab is open
    ui.live_tiles(traffic.snapshot())


live_strip()

NOTICES = [
    ("NEW", f"Results of the <b>{ui.esc(exam)}</b> are now available."),
    ("INFO", "Marksheets downloaded here are provisional. Original grade cards are issued by the exam cell."),
    ("INFO", "Re-evaluation and re-checking applications open 72 hours after declaration."),
    ("TIP", "If the portal is busy you'll be placed in a short virtual queue. Refreshing won't lose your place."),
    ("HELP", f"Details missing or wrong? Contact the exam cell on {ui.esc(ui.HELPLINE)}."),
]


def notices_card():
    items = "".join(f'<li><span class="d">{t}</span><span>{x}</span></li>' for t, x in NOTICES)
    st.markdown(f'<div class="card"><h4>📢 Important notices <span class="new">NEW</span></h4><ul>{items}</ul></div>',
                unsafe_allow_html=True)
    st.write("")
    grades = " · ".join(f"<b>{g}</b> {c}+" for c, g, _ in results.GRADES[:-1]) + " · <b>F</b> below 40"
    st.markdown(f'<div class="card"><h4>📐 Grading scheme</h4><div class="muted">{grades}</div>'
                '<div class="muted" style="margin-top:6px">SGPA = Σ(credits × grade point) ÷ Σ credits</div></div>',
                unsafe_allow_html=True)


# ---------------- not published yet ----------------
if not status["published"]:
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        ui.notice("🗓️", "Results haven't been declared yet",
                  f"{exam} results will appear here the moment the Controller of Examinations publishes them. "
                  "Everyone gets access at the same time, so there's no advantage in refreshing.")
    with right:
        st.write("")
        notices_card()
    ui.footer()
    st.stop()


# ---------------- marksheet ----------------
def doc_id(r):
    h = hashlib.sha256(f'{r["roll_no"]}|{r["reg_no"]}|{exam}'.encode()).hexdigest()[:12].upper()
    return f"{h[:4]}-{h[4:8]}-{h[8:]}"


def division(pct):
    if pct >= 75:
        return "First with distinction"
    if pct >= 60:
        return "First division"
    if pct >= 50:
        return "Second division"
    return "Pass class" if pct >= 40 else "–"


BAR = {"g-top": "#16A34A", "g-mid": "#2563EB", "g-low": "#D97706", "g-fail": "#DC2626"}


def marksheet(r, meta):
    earned = sum(s["credits"] for s in r["subjects"] if s["gp"] > 0)
    rows = ""
    for s in r["subjects"]:
        chip = ui.grade_chip(s["grade"])
        color = next(c for k, c in BAR.items() if k in chip)
        rows += (f'<tr><td><b>{ui.esc(s["code"])}</b></td><td>{ui.esc(s["name"])}</td><td>{s["credits"]}</td>'
                 f'<td>{s["marks"]}<span class="mbar"><i style="width:{s["marks"]}%;background:{color}"></i></span></td>'
                 f'<td>{chip}</td><td>{s["gp"]}</td></tr>')
    ring = f'background:conic-gradient(#F2B33D {r["sgpa"] * 10:.1f}%, #EEF2F7 0)'
    stamp = '<div class="stamp pass">PASS</div>' if r["passed"] else '<div class="stamp fail">BACKLOG</div>'
    st.markdown(
        '<div class="ms">'
        f'<div class="ms-head">{ui.crest(46)}<div><div class="t1">{ui.esc(ui.UNIVERSITY)}</div>'
        f'<div class="t2">Statement of marks · {ui.esc(exam)}</div></div>'
        f'<div class="doc">Document ID<br><b>{doc_id(r)}</b></div></div>'
        '<div class="ms-body">'
        f'<div class="ms-wm">{ui.crest(220)}</div>'
        '<div class="who">'
        f'<div class="avatar">{ui.esc(ui.initials(r["name"]))}</div>'
        f'<div><div class="nm">{ui.esc(r["name"])}</div><div class="grid">'
        f'<div>Roll number<b>{ui.esc(r["roll_no"])}</b></div>'
        f'<div>Registration no.<b>{ui.esc(r["reg_no"])}</b></div>'
        f'<div>Programme<b>{ui.esc(r["program"] or "–")}</b></div>'
        f'<div>Semester<b>{ui.esc(r["semester"] or "–")}</b></div>'
        '</div></div>'
        f'{stamp}</div>'
        '<div class="summary">'
        f'<div class="ring" style="{ring}"><div class="inner"><div><div class="num">{r["sgpa"]:.2f}</div>'
        '<div class="lab">SGPA / 10</div></div></div></div>'
        f'<div class="stat"><div class="k">Percentage</div><div class="v">{r["percentage"]:.1f}%</div>'
        f'<div class="s">{division(r["percentage"])}</div></div>'
        f'<div class="stat"><div class="k">Total marks</div><div class="v">{r["total_marks"]}</div>'
        f'<div class="s">out of {r["max_marks"]}</div></div>'
        f'<div class="stat"><div class="k">Credits earned</div><div class="v">{earned}</div>'
        f'<div class="s">of {r["credits"]} registered</div></div>'
        f'<div class="stat"><div class="k">Subjects</div><div class="v">{len(r["subjects"])}</div>'
        f'<div class="s">{sum(1 for s in r["subjects"] if s["gp"] == 0)} backlog</div></div>'
        '</div>'
        '<table class="marks"><thead><tr><th>Code</th><th>Subject</th><th>Credits</th><th>Marks (100)</th>'
        f'<th>Grade</th><th>Grade point</th></tr></thead><tbody>{rows}</tbody>'
        f'<tfoot><tr><td colspan="2">Total</td><td>{r["credits"]}</td><td>{r["total_marks"]} / {r["max_marks"]}</td>'
        f'<td colspan="2">SGPA {r["sgpa"]:.2f}</td></tr></tfoot></table>'
        '</div>'
        '<div class="ms-foot"><div>This is a computer-generated provisional statement of marks and does not need a signature.<br>'
        f'Verify with Document ID <b>{doc_id(r)}</b> at the examination cell.</div>'
        '<div class="sign"><div class="ln">Controller</div><div class="who2">Controller of Examinations</div></div></div>'
        '</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="served">⚡ Served from <b>{meta["source"].upper()}</b> in {meta["ms"]:.1f} ms '
                f'by node <b>{ui.esc(traffic.node().upper())}</b></div>', unsafe_allow_html=True)


r = st.session_state.get("result")
if r:
    marksheet(r, st.session_state.get("result_meta", {"source": "cache", "ms": 0.0}))
    st.write("")
    b1, b2, _ = st.columns([1.2, 1, 2])
    b1.download_button("⬇️ Download marksheet (PDF)", data=pdf.marksheet(r, exam),
                       file_name=f'marksheet_{r["roll_no"]}.pdf', mime="application/pdf",
                       type="primary", use_container_width=True)
    if b2.button("🔁 Check another result", use_container_width=True):
        st.session_state.pop("result", None)
        st.rerun()
    ui.footer()
    st.stop()


# ---------------- lookup form ----------------
st.write("")
left, right = st.columns([1.15, 1], gap="large")
with left:
    with st.form("lookup", border=False):
        st.markdown('<div class="formhead"><div class="ic">🎓</div><div><div class="t1">Student result login</div>'
                    f'<div class="t2">{ui.esc(exam)}</div></div></div>', unsafe_allow_html=True)
        roll = st.text_input("Roll number", placeholder="e.g. 72", max_chars=20)
        reg = st.text_input("Registration number", placeholder="e.g. 12300072", max_chars=20)
        submitted = st.form_submit_button("View result", type="primary", use_container_width=True)
        st.markdown('<div class="secure">🔒 Secure connection · Results are read-only and cached for speed</div>',
                    unsafe_allow_html=True)

    if submitted:
        if not roll.strip() or not reg.strip():
            st.warning("Please enter both your roll number and registration number.")
        else:
            t0 = time.perf_counter()
            with st.spinner("Fetching your result…"):
                result, source = results.lookup(roll, reg)
            if result is None:
                st.error("We couldn't find a result for those details. "
                         "Check that both numbers match your admit card.")
            else:
                st.session_state["result"] = result
                st.session_state["result_meta"] = {"source": source, "ms": (time.perf_counter() - t0) * 1000}
                st.rerun()
with right:
    notices_card()

ui.footer()
