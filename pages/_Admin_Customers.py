import streamlit as st
import pandas as pd
from database import get_connection

st.set_page_config(
    page_title="GlamBook Customer Management",
    page_icon="👥",
    layout="wide"
)

# ---------------- ADMIN SECURITY ----------------

user = st.session_state.get("user")

if not user or user.get("role") != "admin":
    st.error("Access denied. Admin login required.")
    st.stop()

if not st.session_state.get("admin_verified"):
    st.error("Admin verification required.")
    st.stop()

# ---------------- DESIGN ----------------

st.markdown("""
<style>
[data-testid="stSidebarNav"] {display:none;}
.stApp {background-color:#fff8fa;}
h1,h2,h3 {color:#a31550;}
</style>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.title("🛡️ GlamBook Admin")
    st.write(f"Welcome, {user.get('name', 'Admin')}")

    if st.button("🏠 Dashboard", use_container_width=True):
        st.switch_page("pages/_Admin_Dashboard.py")

    if st.button("👥 Owner Management", use_container_width=True):
        st.switch_page("pages/_Admin_Owners.py")

    if st.button("📊 Monthly Reports", use_container_width=True):
        st.switch_page("pages/_Admin_Reports.py")

    if st.button("🚪 Logout", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key.startswith("admin_") or key in (
                "user", "logged_in"
            ):
                st.session_state.pop(key, None)
        st.switch_page("app.py")

# ---------------- CUSTOMER MANAGEMENT ----------------

st.title("👥 Customer Management")
st.caption("View registered customers and their booking history.")

conn = get_connection()

try:
    customers = pd.read_sql_query("""
        SELECT id, name, email, created_at
        FROM users
        WHERE role = 'customer'
        ORDER BY id DESC
    """, conn)

    if customers.empty:
        st.info("No customers registered yet.")
        st.stop()

    # Overview
    st.subheader("📊 Customer Overview")

    st.metric("Total Registered Customers", len(customers))

    st.divider()

    # Search
    st.subheader("🔎 Search Customers")

    search = st.text_input(
        "Search by customer name or email",
        placeholder="Enter customer name or email..."
    )

    filtered = customers.copy()

    if search.strip():
        term = search.strip().lower()

        mask = (
            filtered["name"].fillna("").str.lower().str.contains(
                term, regex=False
            )
            |
            filtered["email"].fillna("").str.lower().str.contains(
                term, regex=False
            )
        )

        filtered = filtered[mask]

    st.write(f"Showing {len(filtered)} customers")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    # Download
    st.download_button(
        "⬇️ Download Customer Report",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="GlamBook_Customers.csv",
        mime="text/csv"
    )

    st.divider()

    # Booking History
    st.subheader("📅 Customer Booking History")

    customer_options = {
        f"{row['name']} ({row['email']}) - ID {row['id']}": int(row["id"])
        for _, row in customers.iterrows()
    }

    selected_customer = st.selectbox(
        "Select Customer",
        list(customer_options.keys())
    )

    customer_id = customer_options[selected_customer]

    history = pd.read_sql_query("""
        SELECT
            b.id AS booking_id,
            p.name AS parlour,
            s.service_name AS service,
            s.price AS price,
            b.booking_date,
            b.booking_time,
            b.status
        FROM bookings b
        LEFT JOIN parlours p ON b.parlour_id = p.id
        LEFT JOIN services s ON b.service_id = s.id
        WHERE b.customer_id = ?
        ORDER BY b.id DESC
    """, conn, params=(customer_id,))

    if history.empty:
        st.info("This customer has not made any bookings yet.")

    else:
        total = len(history)
        confirmed = int(
            (history["status"].str.lower() == "confirmed").sum()
        )

        c1, c2 = st.columns(2)
        c1.metric("Total Bookings", total)
        c2.metric("Confirmed Bookings", confirmed)

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Booking History",
            data=history.to_csv(index=False).encode("utf-8"),
            file_name=f"Customer_{customer_id}_Bookings.csv",
            mime="text/csv"
        )

finally:
    conn.close()
