"""Shared look and feel: CSS, hero banner, small HTML components."""
import html

import streamlit as st

from . import bootstrap

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea { font-family: 'Inter', sans-serif; }
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; height: 0; }
.block-container { padding-top: 1.2rem; max-width: 1180px; }

.hero { background: linear-gradient(120deg, #4F46E5 0%, #7C3AED 55%, #DB2777 100%);
        border-radius: 20px; padding: 34px 38px; color: #fff; margin-bottom: 26px;
        box-shadow: 0 18px 40px -18px rgba(79,70,229,.55); }
.hero .eyebrow { text-transform: uppercase; letter-spacing: .12em; font-size: .78rem; opacity: .85; font-weight: 600; }
.hero h1 { color: #fff; font-size: 2.3rem; font-weight: 800; margin: 6px 0 4px; line-height: 1.15; }
.hero p { margin: 0; opacity: .92; font-size: 1.02rem; }

.notice { background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 30px;
          text-align: center; max-width: 620px; margin: 10px auto; }
.notice .icon { font-size: 2.6rem; }
.notice h3 { margin: 8px 0 6px; }
.notice p { color: #475569; margin: 0; }

.student { background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 20px 24px;
           display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
.student .name { font-size: 1.35rem; font-weight: 700; }
.student .meta { color: #64748B; font-size: .92rem; margin-top: 2px; }
.badge { padding: 6px 14px; border-radius: 999px; font-weight: 700; font-size: .85rem; letter-spacing: .03em; }
.badge.pass { background: #DCFCE7; color: #166534; }
.badge.fail { background: #FEE2E2; color: #991B1B; }

table.marks { width: 100%; border-collapse: separate; border-spacing: 0; background: #fff;
              border: 1px solid #E2E8F0; border-radius: 14px; overflow: hidden; font-size: .95rem; }
table.marks th { background: #EEF2FF; color: #3730A3; text-align: left; padding: 11px 14px; font-weight: 600; }
table.marks td { padding: 11px 14px; border-top: 1px solid #F1F5F9; }
table.marks tr:hover td { background: #F8FAFC; }
.chip { display: inline-block; min-width: 34px; text-align: center; padding: 3px 9px; border-radius: 8px; font-weight: 700; font-size: .85rem; }
.g-top { background: #DCFCE7; color: #166534; } .g-mid { background: #E0E7FF; color: #3730A3; }
.g-low { background: #FEF3C7; color: #92400E; } .g-fail { background: #FEE2E2; color: #991B1B; }

.food { font-size: 2.4rem; line-height: 1; }
.veg { display: inline-block; width: 12px; height: 12px; border: 2px solid; border-radius: 3px; position: relative; top: 1px; margin-right: 4px; }
.veg.v { border-color: #16A34A; } .veg.n { border-color: #B91C1C; }
.price { font-weight: 700; font-size: 1.05rem; color: #0F172A; }
.muted { color: #64748B; font-size: .88rem; }

.steps { display: flex; gap: 6px; margin: 14px 0; }
.step { flex: 1; text-align: center; padding: 10px 6px; border-radius: 10px; background: #F1F5F9; color: #94A3B8; font-weight: 600; font-size: .9rem; }
.step.done { background: #E0E7FF; color: #3730A3; }
.step.now { background: #4F46E5; color: #fff; box-shadow: 0 6px 16px -6px rgba(79,70,229,.7); }
.order-id { font-size: 2.6rem; font-weight: 800; color: #4F46E5; letter-spacing: .02em; }

.footer { text-align: center; color: #94A3B8; font-size: .8rem; margin-top: 40px; }
div[data-testid="stMetric"] { background: #fff; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px 16px; }
</style>
"""


def setup():
    """Call at the top of every page: styles + start-up checks."""
    st.markdown(CSS, unsafe_allow_html=True)
    try:
        bootstrap.boot()
    except Exception:
        notice("🛠️", "We're having a little trouble",
               "The portal couldn't reach its database. Please try again in a minute.")
        st.stop()


def esc(x):
    return html.escape(str(x))


def hero(title, subtitle, eyebrow=""):
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{esc(eyebrow)}</div>'
        f'<h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True)


def notice(icon, title, text):
    st.markdown(
        f'<div class="notice"><div class="icon">{icon}</div><h3>{esc(title)}</h3><p>{esc(text)}</p></div>',
        unsafe_allow_html=True)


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
    st.markdown(f'<div class="steps">{"".join(parts)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown('<div class="footer">Campus Portal · built with Streamlit, Docker & AWS</div>',
                unsafe_allow_html=True)
