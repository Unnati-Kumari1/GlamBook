import streamlit as st
import pandas as pd
from database import get_connection
from chatbot_widget import render_floating_chatbot

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="GlamBook Admin Dashboard",
    page_icon="🛡️",
    layout="wide"
)

# ==================================================
# ADMIN SECURITY
# ==================================================

user = st.session_state.get("user")

if not user or user.get("role") != "admin":
    st.error("Access denied. Admin login required.")
    st.stop()

if not st.session_state.get("admin_verified"):
    st.error("Please complete Admin OTP verification.")
    st.stop()

# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>
[data-testid="stSidebarNav"] {
    display: none;
}

.stApp {
    background-color: #fff8fa;
}

h1, h2, h3 {
    color: #a31550;
}

.metric-card {
    background: white;
    padding: 15px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.title("🛡️ GlamBook Admin")

    st.write(f"Welcome, {user.get('name', 'Admin')}")

    st.divider()

    if st.button("🏠 Dashboard", use_container_width=True):
        st.rerun()

    if st.button("👥 Owner Management", use_container_width=True):
        st.switch_page("pages/_Admin_Owners.py")

    # Customer Management is a separate sidebar option.
    if st.button("👥 Customer Management", use_container_width=True):
        st.switch_page("pages/_Admin_Customers.py")

    if st.button("📊 Monthly Reports", use_container_width=True):
        st.switch_page("pages/_Admin_Reports.py")

    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()

    st.divider()

    if st.button("🚪 Logout", use_container_width=True):

        for key in list(st.session_state.keys()):
            if key.startswith("admin_") or key in (
                "user",
                "logged_in",
                "customer_id",
                "owner_id",
                "owner_name"
            ):
                st.session_state.pop(key, None)

        st.switch_page("app.py")

# ==================================================
# DASHBOARD HEADER
# ==================================================

st.title("🛡️ GlamBook Admin Dashboard")

st.caption(
    "Manage parlours, customers, owners and bookings."
)

conn = get_connection()

try:

    # ==================================================
    # PLATFORM OVERVIEW
    # ==================================================

    st.subheader("📊 Platform Overview")

    def count_records(query):
        return conn.execute(query).fetchone()[0]

    total_customers = count_records("""
        SELECT COUNT(*) FROM users
        WHERE role = 'customer'
    """)

    total_owners = count_records("""
        SELECT COUNT(*) FROM users
        WHERE role = 'owner'
    """)

    total_parlours = count_records("""
        SELECT COUNT(*) FROM parlours
    """)

    pending_parlours = count_records("""
        SELECT COUNT(*) FROM parlours
        WHERE is_verified = 0
        AND COALESCE(status, 'pending') = 'pending'
    """)

    total_bookings = count_records("""
        SELECT COUNT(*) FROM bookings
    """)

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Customers", total_customers)
    c2.metric("Owners", total_owners)
    c3.metric("Parlours", total_parlours)
    c4.metric("Pending Parlours", pending_parlours)
    c5.metric("Bookings", total_bookings)

    st.divider()

    # ==================================================
    # PARLOUR APPROVAL
    # ==================================================

    st.subheader("🏬 Parlour Approval")

    pending = pd.read_sql_query("""
        SELECT
            p.id,
            p.name,
            p.address,
            p.city,
            p.phone,
            u.name AS owner_name,
            u.email AS owner_email
        FROM parlours p
        LEFT JOIN users u ON p.owner_id = u.id
        WHERE p.is_verified = 0
        AND COALESCE(p.status, 'pending') = 'pending'
        ORDER BY p.id DESC
    """, conn)

    if not pending.empty:

        for _, p in pending.iterrows():

            with st.expander(
                f"🏬 {p['name']} - {p['city']}"
            ):

                st.write("Address:", p["address"])
                st.write("City:", p["city"])
                st.write("Phone:", p["phone"])
                st.write("Owner:", p["owner_name"])
                st.write("Owner Email:", p["owner_email"])

                col1, col2 = st.columns(2)

                with col1:

                    if st.button(
                        "✅ Approve",
                        key=f"approve_{p['id']}"
                    ):

                        conn.execute("""
                            UPDATE parlours
                            SET is_verified = 1,
                                status = 'approved'
                            WHERE id = ?
                        """, (int(p["id"]),))

                        conn.commit()

                        st.success("Parlour approved!")
                        st.rerun()

                with col2:

                    if st.button(
                        "❌ Reject",
                        key=f"reject_{p['id']}"
                    ):

                        conn.execute("""
                            UPDATE parlours
                            SET is_verified = 0,
                                status = 'rejected'
                            WHERE id = ?
                        """, (int(p["id"]),))

                        conn.commit()

                        st.warning("Parlour rejected!")
                        st.rerun()

    else:

        st.success("No pending parlour approvals.")

    st.divider()

    # ==================================================
    # BOOKING DATA
    # ==================================================

    st.subheader("📅 All Bookings")

    bookings = pd.read_sql_query("""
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

    if not bookings.empty:

        bookings["status"] = (
            bookings["status"]
            .fillna("unknown")
            .str.lower()
        )

        # ==================================================
        # BOOKING ANALYTICS
        # ==================================================

        st.subheader("📈 Booking Analytics")

        status_counts = bookings["status"].value_counts()

        st.bar_chart(status_counts)

        confirmed = int(
            (bookings["status"] == "confirmed").sum()
        )

        pending_count = int(
            (bookings["status"] == "pending").sum()
        )

        rejected = int(
            (bookings["status"] == "rejected").sum()
        )

        cancelled = int(
            (bookings["status"] == "cancelled").sum()
        )

        a, b, c, d = st.columns(4)

        a.metric("Confirmed", confirmed)
        b.metric("Pending", pending_count)
        c.metric("Rejected", rejected)
        d.metric("Cancelled", cancelled)

        st.divider()

        # ==================================================
        # SEARCH AND FILTER
        # ==================================================

        st.subheader("🔎 Search & Filter Bookings")

        search = st.text_input(
            "Search Customer, Parlour or Service",
            placeholder="Enter name or service..."
        )

        status_options = [
            "All"
        ] + sorted(
            bookings["status"].unique().tolist()
        )

        selected_status = st.selectbox(
            "Filter by Booking Status",
            status_options
        )

        filtered = bookings.copy()

        if search.strip():

            term = search.strip().lower()

            mask = (
                filtered["customer"]
                .fillna("")
                .str.lower()
                .str.contains(term, regex=False)

                |

                filtered["parlour"]
                .fillna("")
                .str.lower()
                .str.contains(term, regex=False)

                |

                filtered["service"]
                .fillna("")
                .str.lower()
                .str.contains(term, regex=False)
            )

            filtered = filtered[mask]

        if selected_status != "All":

            filtered = filtered[
                filtered["status"] == selected_status
            ]

        st.write(
            f"Showing {len(filtered)} booking records"
        )

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download All Bookings CSV",
            data=filtered.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="GlamBook_All_Bookings.csv",
            mime="text/csv"
        )

        st.divider()

        # ==================================================
        # MONTHLY REPORTS
        # ==================================================

        st.subheader("📅 Monthly Reports")

        report_data = bookings.copy()

        report_data["booking_date"] = pd.to_datetime(
            report_data["booking_date"],
            errors="coerce"
        )

        valid_dates = report_data.dropna(
            subset=["booking_date"]
        ).copy()

        if not valid_dates.empty:

            valid_dates["month"] = (
                valid_dates["booking_date"]
                .dt.strftime("%Y-%m")
            )

            months = sorted(
                valid_dates["month"].unique(),
                reverse=True
            )

            selected_month = st.selectbox(
                "Select Report Month",
                months
            )

            monthly = valid_dates[
                valid_dates["month"] == selected_month
            ].copy()

            monthly_revenue = monthly.loc[
                monthly["status"] == "confirmed",
                "price"
            ].fillna(0).sum()

            m1, m2, m3 = st.columns(3)

            m1.metric(
                "Monthly Bookings",
                len(monthly)
            )

            m2.metric(
                "Confirmed Bookings",
                int(
                    (monthly["status"] == "confirmed").sum()
                )
            )

            m3.metric(
                "Confirmed Booking Value",
                f"₹{monthly_revenue:,.2f}"
            )

            monthly_export = monthly.drop(
                columns=["month"]
            )

            st.download_button(
                "⬇️ Download Monthly Report",
                data=monthly_export.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name=f"GlamBook_Report_{selected_month}.csv",
                mime="text/csv"
            )

            st.caption(
                "Booking value is calculated from confirmed service prices, "
                "not actual collected payments."
            )

        else:

            st.info("No valid booking dates available.")

    else:

        st.info("No bookings available yet.")

    st.divider()

    # ==================================================
    # REGISTERED USERS
    # ==================================================

    st.subheader("👥 Registered Users")

    users = pd.read_sql_query("""
        SELECT
            id,
            name,
            email,
            role,
            created_at
        FROM users
        ORDER BY id DESC
    """, conn)

    if not users.empty:

        user_search = st.text_input(
            "Search User by Name or Email",
            key="admin_user_search"
        )

        if user_search.strip():

            term = user_search.strip().lower()

            user_mask = (
                users["name"]
                .fillna("")
                .str.lower()
                .str.contains(term, regex=False)

                |

                users["email"]
                .fillna("")
                .str.lower()
                .str.contains(term, regex=False)
            )

            users = users[user_mask]

        st.dataframe(
            users,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered users found.")

finally:
    conn.close()

# Shared floating chatbot
render_floating_chatbot()
