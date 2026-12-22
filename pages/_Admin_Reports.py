import streamlit as st
import pandas as pd
from database import get_connection

st.set_page_config(
    page_title="GlamBook Admin Reports",
    page_icon="📊",
    layout="wide"
)

# Admin security
user = st.session_state.get("user")

if not user or user.get("role") != "admin":
    st.error("Access denied. Admin login required.")
    st.stop()

if not st.session_state.get("admin_verified"):
    st.error("Please complete Admin OTP verification.")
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
    st.write(f"Welcome, {user.get('name', 'Admin')}")

    if st.button("Dashboard", use_container_width=True):
        st.switch_page("pages/_Admin_Dashboard.py")

    if st.button("Logout", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key.startswith("admin_") or key in ("user", "logged_in"):
                st.session_state.pop(key, None)
        st.switch_page("app.py")

st.title("📊 GlamBook Monthly Reports")
st.write("View and download monthly booking reports.")

conn = get_connection()

try:
    df = pd.read_sql_query("""
        SELECT
            b.id AS booking_id,
            u.name AS customer,
            p.name AS parlour,
            s.service_name AS service,
            s.price AS price,
            b.booking_date,
            b.booking_time,
            b.status
        FROM bookings b
        LEFT JOIN users u ON b.customer_id = u.id
        LEFT JOIN parlours p ON b.parlour_id = p.id
        LEFT JOIN services s ON b.service_id = s.id
        ORDER BY b.id DESC
    """, conn)

    if df.empty:
        st.info("No bookings available yet.")
    else:
        df["booking_date"] = pd.to_datetime(
            df["booking_date"], errors="coerce"
        )

        df["status"] = df["status"].fillna("").str.lower()

        valid = df.dropna(subset=["booking_date"]).copy()
        valid["month"] = valid["booking_date"].dt.strftime("%Y-%m")

        if valid.empty:
            st.info("No valid booking dates found.")
        else:
            months = sorted(valid["month"].unique(), reverse=True)

            selected_month = st.selectbox(
                "Select Month",
                months
            )

            report = valid[valid["month"] == selected_month].copy()

            total = len(report)
            confirmed = int((report["status"] == "confirmed").sum())
            pending = int((report["status"] == "pending").sum())
            cancelled = int((report["status"] == "cancelled").sum())
            rejected = int((report["status"] == "rejected").sum())

            revenue = report.loc[
                report["status"] == "confirmed", "price"
            ].fillna(0).sum()

            st.subheader(f"Report for {selected_month}")

            c1, c2, c3 = st.columns(3)
            c1.metric("Total Bookings", total)
            c2.metric("Confirmed Bookings", confirmed)
            c3.metric("Confirmed Booking Value", f"₹{revenue:,.2f}")

            c4, c5 = st.columns(2)
            c4.metric("Pending", pending)
            c5.metric("Cancelled", cancelled)

            st.metric("Rejected", rejected)

            st.divider()

            st.subheader("Booking Details")
            display = report.drop(columns=["month"])

            st.dataframe(
                display,
                use_container_width=True,
                hide_index=True
            )

            csv = display.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇️ Download Monthly Report",
                data=csv,
                file_name=f"GlamBook_Report_{selected_month}.csv",
                mime="text/csv"
            )

            st.subheader("Booking Status Chart")
            st.bar_chart(report["status"].value_counts())

finally:
    conn.close()