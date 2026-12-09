"""Campus Portal entry point: `streamlit run main.py`."""
import os

import streamlit as st

UNIVERSITY = os.getenv("UNIVERSITY_NAME", "Northbridge University")
st.set_page_config(page_title=f"{UNIVERSITY} · Results Portal", page_icon="🎓", layout="wide",
                   initial_sidebar_state="collapsed")

pages = [
    st.Page("views/results.py", title="Results", icon="🎓", default=True),
    st.Page("views/canteen.py", title="Campus Dining", icon="🍽️", url_path="canteen"),
    st.Page("views/admin.py", title="Exam Cell", icon="🔐", url_path="admin"),
]
# The university masthead in core/ui.py draws its own navigation bar.
st.navigation(pages, position="hidden").run()
