"""Admin console: publish results, upload CSV, manage canteen orders."""
import hmac
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from datetime import datetime

from core import cache, canteen, metrics, results, traffic, ui

ui.setup()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

if not st.session_state.get("is_admin"):
    ui.hero("Examination cell login", "Authorised exam cell and canteen staff only.", eyebrow="Restricted area")
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.form("login"):
        pw = st.text_input("Admin password", type="password")
        if st.form_submit_button("Sign in", type="primary", use_container_width=True):
            if hmac.compare_digest(pw, ADMIN_PASSWORD):
                st.session_state["is_admin"] = True
                metrics.ADMIN_ACTIONS.labels("login").inc()
                st.rerun()
            st.error("Wrong password.")
    if ADMIN_PASSWORD == "admin123":
        mid.caption("⚠️ Default password in use. Set ADMIN_PASSWORD in .env.")
    st.stop()

ui.hero("Examination cell console", "Publish results, run result day and manage campus dining.", eyebrow="Signed in")
overview, res_tab, day_tab, orders_tab, system_tab = st.tabs(
    ["📊 Overview", "🎓 Results", "🚦 Result-day control room", "🍽️ Canteen orders", "⚙️ System"])

# ---------------- Overview ----------------
with overview:
    status = results.portal_status()
    s = results.stats()
    t = canteen.today_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Results", "LIVE" if status["published"] else "Hidden")
    c2.metric("Students loaded", s["students"])
    c3.metric("Pass rate", f'{s["pass_pct"]}%')
    c4.metric("Subjects", s["subjects"])
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Orders today", t["orders"])
    c6.metric("Pending orders", t["pending"])
    c7.metric("Revenue today", f'₹{t["revenue"]}')
    c8.metric("Cache", "Online" if cache.ping() else "Offline")

# ---------------- Results ----------------
with res_tab:
    status = results.portal_status()
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.markdown("#### Publish")
        exam = st.text_input("Exam name shown to students", value=status["exam"])
        if exam != status["exam"] and st.button("Save exam name"):
            results.set_setting("exam_name", exam)
            st.toast("Exam name updated")
            st.rerun()
        live = st.toggle("Results are live for students", value=status["published"],
                         help="Everyone sees results the moment you switch this on.")
        if live != status["published"]:
            results.set_setting("published", "true" if live else "false")
            if live:
                results.set_setting("published_at", datetime.now(ui.IST).strftime("%d %b %Y, %I:%M %p"))
            metrics.ADMIN_ACTIONS.labels("publish" if live else "unpublish").inc()
            st.toast("Results are now LIVE 🎉" if live else "Results hidden")
            st.rerun()
    with right:
        st.markdown("#### Template")
        st.caption("One row per student per subject. Required columns: " + ", ".join(results.REQUIRED_COLUMNS))
        sample = Path(__file__).resolve().parent.parent / "sample_data" / "results.csv"
        if sample.exists():
            st.download_button("⬇️ Download sample CSV", sample.read_bytes(), "results_template.csv",
                               "text/csv")

    st.divider()
    st.markdown("#### Upload results")
    up = st.file_uploader("Results CSV", type=["csv"], label_visibility="collapsed")
    if up is not None:
        df = pd.read_csv(up, dtype=str).fillna("")
        df.columns = [c.strip().lower() for c in df.columns]
        errors = results.validate(df)
        if errors:
            for e in errors:
                st.error(e)
        else:
            st.success(f"Looks good: {len(df)} rows · {df['roll_no'].nunique()} students · "
                       f"{df['subject_code'].nunique()} subjects")
            st.dataframe(df.head(20), use_container_width=True, hide_index=True)
            if st.button(f"Replace all results with these {len(df)} rows", type="primary"):
                n = results.replace_all(df)
                st.toast(f"Imported {n} rows and cleared the result cache", icon="✅")

# ---------------- Result-day control room ----------------
with day_tab:
    status = results.portal_status()

    @st.fragment(run_every="5s")
    def live_room():
        ui.live_tiles(traffic.snapshot())
        room = traffic.room_stats()
        if room:
            a, b, c = st.columns(3)
            a.metric("Slots in use", f'{room["active"]} / {results.portal_status()["capacity"]}')
            b.metric("Waiting in queue", room["queued"])
            c.metric("Admitted from queue (total)", room["admitted_total"])

    live_room()
    st.divider()
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.markdown("#### Virtual waiting room")
        st.caption("When thousands of students arrive at once, the portal admits up to *capacity* active sessions "
                   "and queues the rest fairly, first come first served. Slots free up automatically when "
                   "students close the tab.")
        wr = st.toggle("Waiting room enabled", value=status["waiting_room"])
        if wr != status["waiting_room"]:
            results.set_setting("waiting_room", "true" if wr else "false")
            metrics.ADMIN_ACTIONS.labels("waiting_room_on" if wr else "waiting_room_off").inc()
            st.toast("Waiting room ON" if wr else "Waiting room OFF")
            st.rerun()
        cap = st.number_input("Capacity (active students at once)", min_value=1, max_value=100000,
                              value=status["capacity"], step=10)
        if cap != status["capacity"] and st.button("Save capacity", type="primary"):
            results.set_setting("capacity", int(cap))
            st.toast(f"Capacity set to {int(cap)}")
            st.rerun()
    with right:
        st.markdown("#### Demo tip")
        st.info("Set capacity to **1**, switch the waiting room on, then open the portal in a second "
                "browser (or an incognito window). The second student lands in the queue and gets in "
                "automatically when the first closes their tab.")
        c1, c2 = st.columns(2)
        if c1.button("Empty the queue", use_container_width=True):
            traffic.reset_room()
            st.toast("Queue and slots cleared")
        if c2.button("Reset live stats", use_container_width=True):
            traffic.reset_stats()
            st.toast("Counters reset")

# ---------------- Canteen orders ----------------
with orders_tab:
    f1, f2 = st.columns([3, 1])
    show = f1.pills("Show", canteen.STATUSES, default=["Placed", "Preparing", "Ready"],
                    selection_mode="multi")
    f2.button("🔄 Refresh", use_container_width=True)
    orders = canteen.list_orders(show or None)
    if not orders:
        st.info("No orders here right now.")
    for o in orders:
        with st.container(border=True):
            a, b, c = st.columns([1, 3.2, 1.6], vertical_alignment="center")
            a.markdown(f'<div class="order-id" style="font-size:1.6rem">#{o["id"]}</div>',
                       unsafe_allow_html=True)
            items = ", ".join(f"{i['qty']}× {ui.esc(i['name'])}" for i in o["items"])
            b.markdown(f"**{ui.esc(o['student'])}** · pickup {o['pickup_slot']} · ₹{o['total']}<br>"
                       f"<span class='muted'>{items}</span>",
                       unsafe_allow_html=True)
            idx = canteen.STATUSES.index(o["status"])
            if idx < len(canteen.STATUSES) - 1:
                nxt = canteen.STATUSES[idx + 1]
                if c.button(f"Mark {nxt}", key=f"o{o['id']}", type="primary" if nxt == "Ready" else "secondary",
                            use_container_width=True):
                    canteen.update_status(o["id"], nxt)
                    st.rerun()
            else:
                c.markdown("✅ Done")

# ---------------- System ----------------
with system_tab:
    st.markdown("#### Running build")
    st.code(f"colour   = {os.getenv('APP_COLOR', 'local')}\nversion  = {os.getenv('APP_VERSION', 'dev')}\n"
            f"cache    = {'enabled' if cache.ENABLED else 'disabled'} ({'online' if cache.ping() else 'offline'})")
    if st.button("Clear result cache"):
        n = cache.flush("result:") + cache.flush("portal:")
        st.toast(f"Removed {n} cached entries")
    if st.button("Sign out"):
        st.session_state.pop("is_admin", None)
        st.rerun()

ui.footer()
