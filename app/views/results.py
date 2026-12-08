"""Results page: the main feature of the portal."""
import streamlit as st

from core import pdf, results, ui

ui.setup()
status = results.portal_status()
ui.hero("Semester Results", status["exam"], eyebrow="Official results portal")

if not status["published"]:
    ui.notice("⏳", "Results aren't published yet",
              "They will appear here the moment the exam cell publishes them. "
              "No need to keep refreshing: bookmark this page and check back later.")
    ui.footer()
    st.stop()

_, mid, _ = st.columns([1, 1.6, 1])
with mid:
    with st.form("lookup", border=True):
        st.markdown("#### 🔎 Check your result")
        st.caption("Enter the numbers exactly as printed on your admit card.")
        roll = st.text_input("Roll number", placeholder="e.g. 72", max_chars=20)
        reg = st.text_input("Registration number", placeholder="e.g. 12300072", max_chars=20)
        submitted = st.form_submit_button("View result", type="primary", use_container_width=True)

if submitted:
    if not roll.strip() or not reg.strip():
        st.warning("Please enter both your roll number and registration number.")
    else:
        with st.spinner("Fetching your result…"):
            result, source = results.lookup(roll, reg)
        if result is None:
            st.session_state.pop("result", None)
            _, m, _ = st.columns([1, 1.6, 1])
            m.error("We couldn't find a result for those details. "
                    "Check that the roll number and registration number match your admit card.")
        else:
            st.session_state["result"] = result

r = st.session_state.get("result")
if r:
    st.write("")
    st.markdown("### Statement of marks")
    badge = '<span class="badge pass">PASS</span>' if r["passed"] else '<span class="badge fail">BACKLOG</span>'
    st.markdown(
        f'<div class="student"><div><div class="name">{ui.esc(r["name"])}</div>'
        f'<div class="meta">Roll {ui.esc(r["roll_no"])} · Reg. {ui.esc(r["reg_no"])} · '
        f'{ui.esc(r["program"])} · Semester {ui.esc(r["semester"])}</div></div>{badge}</div>',
        unsafe_allow_html=True)
    st.write("")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("SGPA", f'{r["sgpa"]:.2f}', help="Credit-weighted grade point average out of 10")
    c2.metric("Total marks", f'{r["total_marks"]} / {r["max_marks"]}')
    c3.metric("Percentage", f'{r["percentage"]:.1f}%')
    c4.metric("Credits earned", sum(s["credits"] for s in r["subjects"] if s["gp"] > 0),
              help=f'out of {r["credits"]}')

    rows = "".join(
        f'<tr><td>{ui.esc(s["code"])}</td><td>{ui.esc(s["name"])}</td><td>{s["credits"]}</td>'
        f'<td>{s["marks"]}</td><td>{ui.grade_chip(s["grade"])}</td><td>{s["gp"]}</td></tr>'
        for s in r["subjects"])
    st.markdown(
        '<table class="marks"><thead><tr><th>Code</th><th>Subject</th><th>Credits</th>'
        f'<th>Marks</th><th>Grade</th><th>Grade point</th></tr></thead><tbody>{rows}</tbody></table>',
        unsafe_allow_html=True)
    st.write("")

    b1, b2, _ = st.columns([1, 1, 2])
    b1.download_button("⬇️ Download marksheet (PDF)", data=pdf.marksheet(r, status["exam"]),
                       file_name=f'marksheet_{r["roll_no"]}.pdf', mime="application/pdf",
                       type="primary", use_container_width=True)
    if b2.button("Check another result", use_container_width=True):
        st.session_state.pop("result", None)
        st.rerun()

    with st.expander("How grades are calculated"):
        st.markdown(" · ".join(f"**{g}** ≥ {c} ({gp} pts)" for c, g, gp in results.GRADES[:-1])
                    + " · **F** below 40 (0 pts)")
        st.caption("SGPA = Σ(credits × grade point) ÷ Σ credits")

ui.footer()
