import streamlit as st
import pandas as pd
from database import get_connection

st.set_page_config(
    page_title="GlamBook Owner Management",
    page_icon="👥",
    layout="wide"
)

# Security
user = st.session_state.get("user")

if not user or user.get("role") != "admin":
    st.error("Access denied.")
    st.stop()

if not st.session_state.get("admin_verified"):
    st.error("Admin verification required.")
    st.stop()

st.markdown("""
<style>
[data-testid="stSidebarNav"] {display:none;}
.stApp {background-color:#fff8fa;}
h1,h2,h3 {color:#a31550;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🛡️ GlamBook Admin")

    if st.button("Dashboard", use_container_width=True):
        st.switch_page("pages/_Admin_Dashboard.py")

    if st.button("Monthly Reports", use_container_width=True):
        st.switch_page("pages/_Admin_Reports.py")

    if st.button("Logout", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key.startswith("admin_") or key in ("user", "logged_in"):
                st.session_state.pop(key, None)
        st.switch_page("app.py")

st.title("👥 Owner Management")
st.caption("View registered parlour owners and their parlour details.")

conn = get_connection()

try:
    owners = pd.read_sql_query("""
        SELECT
            u.id AS owner_id,
            u.name AS owner_name,
            u.email,
            p.name AS parlour_name,
            p.city,
            p.phone,
            p.is_verified,
            p.status
        FROM users u
        LEFT JOIN parlours p ON p.owner_id = u.id
        WHERE u.role = 'owner'
        ORDER BY u.id DESC
    """, conn)

    if owners.empty:
        st.info("No owners registered yet.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Owners", owners["owner_id"].nunique())
        c2.metric("Registered Parlours", owners["parlour_name"].notna().sum())
        c3.metric(
            "Verified Parlours",
            int((owners["is_verified"] == 1).sum())
        )

        st.divider()

        search = st.text_input("Search owner, email or parlour")

        filtered = owners.copy()

        if search.strip():
            term = search.strip().lower()
            mask = (
                filtered["owner_name"].fillna("").str.lower().str.contains(term)
                | filtered["email"].fillna("").str.lower().str.contains(term)
                | filtered["parlour_name"].fillna("").str.lower().str.contains(term)
            )
            filtered = filtered[mask]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Owner Report",
            data=filtered.to_csv(index=False).encode("utf-8"),
            file_name="GlamBook_Owners.csv",
            mime="text/csv"
        )

finally:
    conn.close()
