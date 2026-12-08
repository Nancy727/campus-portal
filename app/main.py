"""Campus Portal entry point: `streamlit run main.py`."""
import streamlit as st

st.set_page_config(page_title="Campus Portal", page_icon="🎓", layout="wide",
                   initial_sidebar_state="collapsed")

pages = [
    st.Page("views/results.py", title="Results", icon="🎓", default=True),
    st.Page("views/canteen.py", title="Canteen", icon="🍽️", url_path="canteen"),
    st.Page("views/admin.py", title="Admin", icon="🔐", url_path="admin"),
]
st.navigation(pages, position="top").run()
