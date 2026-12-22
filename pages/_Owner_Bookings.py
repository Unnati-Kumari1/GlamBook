import streamlit as st

from database import get_connection
from notify import send_customer_status_email


st.set_page_config(
    page_title="GlamBook - Owner Bookings",
    page_icon="📋",
    layout="wide"
)

st.markdown("""
<style>
section[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] { display: none !important; }
.stApp { background: #fff8fa !important; }
.stApp, .stApp p, .stApp label, .stApp span { color: #35232b; }
h1, h2, h3 { color: #a31550 !important; }
div[data-testid="stSidebar"] { background: #fff0f5 !important; }
</style>
""", unsafe_allow_html=True)

user = st.session_state.get("user")
owner_id = st.session_state.get("owner_id")

if isinstance(user, dict):
    if str(user.get("role", "")).lower() != "owner":
        st.error("Access denied. This page is only for parlour owners.")
        st.stop()
    owner_id = user.get("id")
    st.session_state["owner_id"] = owner_id
    st.session_state["owner_name"] = user.get("name", "Owner")

if not owner_id:
    st.warning("Please login with your owner account first.")
    if st.button("Go to Login", type="primary"):
        st.switch_page("app.py")
    st.stop()

try:
    owner_id = int(owner_id)
    with get_connection() as conn:
        verified_owner = conn.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?",
            (owner_id,)
        ).fetchone()

    if not verified_owner or str(verified_owner["role"]).lower() != "owner":
        st.error("Owner account could not be verified. Please login again.")
        st.stop()

    st.session_state["user"] = {
        "id": verified_owner["id"],
        "name": verified_owner["name"],
        "email": verified_owner["email"],
        "role": "owner"
    }
    st.session_state["owner_id"] = owner_id
    st.session_state["owner_name"] = verified_owner["name"]
    st.session_state["logged_in"] = True

except (TypeError, ValueError):
    st.error("Owner session is invalid. Please login again.")
    st.stop()

owner_name = st.session_state.get("owner_name", "Owner")

with st.sidebar:
    st.markdown("## GlamBook")
    st.caption(f"Owner Menu · {owner_name}")
    st.page_link("pages/_Owner_panel.py", label="Owner Dashboard", icon="🏬")
    st.page_link("pages/_Manage_Services.py", label="Manage Services", icon="💅")
    st.page_link("pages/_Owner_Bookings.py", label="Owner Bookings", icon="📋")
    st.divider()
    if st.button("Logout", key="owner_bookings_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id", "owner_id",
            "owner_name", "admin_id", "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")

with get_connection() as conn:
    bookings = conn.execute(
        """
        SELECT
            b.id,
            b.booking_date,
            b.booking_time,
            b.status,
            p.id AS parlour_id,
            p.name AS parlour_name,
            s.service_name,
            s.price,
            s.duration,
            u.name AS customer_name,
            u.email AS customer_email
        FROM bookings b
        JOIN parlours p ON p.id = b.parlour_id
        JOIN services s ON s.id = b.service_id
        JOIN users u ON u.id = b.customer_id
        WHERE p.owner_id = ?
        ORDER BY
            CASE b.status
                WHEN 'pending' THEN 0
                WHEN 'confirmed' THEN 1
                WHEN 'rejected' THEN 2
                ELSE 3
            END,
            b.booking_date ASC,
            b.booking_time ASC
        """,
        (owner_id,)
    ).fetchall()

total = len(bookings)
pending_count = sum(1 for item in bookings if item["status"] == "pending")
confirmed_count = sum(1 for item in bookings if item["status"] == "confirmed")
rejected_count = sum(1 for item in bookings if item["status"] == "rejected")
cancelled_count = sum(1 for item in bookings if item["status"] == "cancelled")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total bookings", total)
c2.metric("Pending", pending_count)
c3.metric("Confirmed", confirmed_count)
c4.metric("Rejected / Cancelled", rejected_count + cancelled_count)

st.divider()

status_filter = st.selectbox(
    "Filter bookings",
    ["All", "Pending", "Confirmed", "Rejected", "Cancelled"]
)

if status_filter == "All":
    visible_bookings = bookings
else:
    visible_bookings = [
        item for item in bookings
        if str(item["status"]).lower() == status_filter.lower()
    ]


def make_booking_details(booking):
    return {
        "booking_id": booking["id"],
        "customer_name": booking["customer_name"],
        "parlour": booking["parlour_name"],
        "service": booking["service_name"],
        "date": booking["booking_date"],
        "time": booking["booking_time"],
        "price": booking["price"],
    }


if not bookings:
    st.info("No booking requests have been received for your parlour yet.")
elif not visible_bookings:
    st.info(f"No {status_filter.lower()} bookings found.")
else:
    for booking in visible_bookings:
        with st.container(border=True):
            st.subheader(
                f"{booking['parlour_name']} — {booking['service_name']}"
            )

            left, right = st.columns([3, 1])

            with left:
                st.write(f"**Booking ID:** {booking['id']}")
                st.write(
                    f"**Customer:** {booking['customer_name']} "
                    f"({booking['customer_email']})"
                )
                st.write(
                    f"**Appointment:** {booking['booking_date']} "
                    f"at {booking['booking_time']}"
                )
                st.write(f"**Duration:** {booking['duration']} minutes")
                st.write(f"**Amount:** ₹{booking['price']:g}")

            with right:
                current_status = str(booking["status"]).lower()
                st.markdown(f"**Status: {current_status.title()}**")

                if current_status == "pending":
                    if st.button(
                        "Accept Booking",
                        key=f"accept_booking_{booking['id']}",
                        type="primary",
                        use_container_width=True
                    ):
                        with get_connection() as conn:
                            result = conn.execute(
                                """
                                UPDATE bookings
                                SET status = 'confirmed'
                                WHERE id = ?
                                  AND status = 'pending'
                                  AND parlour_id IN (
                                      SELECT id
                                      FROM parlours
                                      WHERE owner_id = ?
                                  )
                                """,
                                (booking["id"], owner_id)
                            )
                            conn.commit()

                        if result.rowcount == 1:
                            email_ok, email_message = send_customer_status_email(
                                booking["customer_email"],
                                make_booking_details(booking),
                                "confirmed"
                            )
                            st.success("Booking confirmed.")
                            if email_ok:
                                st.success("Confirmation email sent to the customer.")
                            else:
                                st.warning(
                                    "Booking is confirmed, but customer email "
                                    f"could not be sent: {email_message}"
                                )
                        else:
                            st.warning(
                                "Booking could not be updated. "
                                "It may already have been changed."
                            )
                        st.rerun()

                    if st.button(
                        "Reject Booking",
                        key=f"reject_booking_{booking['id']}",
                        use_container_width=True
                    ):
                        with get_connection() as conn:
                            result = conn.execute(
                                """
                                UPDATE bookings
                                SET status = 'rejected'
                                WHERE id = ?
                                  AND status = 'pending'
                                  AND parlour_id IN (
                                      SELECT id
                                      FROM parlours
                                      WHERE owner_id = ?
                                  )
                                """,
                                (booking["id"], owner_id)
                            )
                            conn.commit()

                        if result.rowcount == 1:
                            email_ok, email_message = send_customer_status_email(
                                booking["customer_email"],
                                make_booking_details(booking),
                                "rejected"
                            )
                            st.success("Booking rejected.")
                            if email_ok:
                                st.success("Rejection email sent to the customer.")
                            else:
                                st.warning(
                                    "Booking is rejected, but customer email "
                                    f"could not be sent: {email_message}"
                                )
                        else:
                            st.warning(
                                "Booking could not be updated. "
                                "It may already have been changed."
                            )
                        st.rerun()

st.divider()
st.caption("GlamBook | Owner Booking Management")