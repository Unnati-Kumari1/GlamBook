import streamlit as st
import sqlite3
from datetime import date, datetime, timedelta

from database import get_connection
from notify import send_owner_email


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="GlamBook - Book Appointment",
    page_icon="📅",
    layout="wide"
)


# --------------------------------------------------
# HIDE DEFAULT STREAMLIT NAVIGATION
# --------------------------------------------------

st.markdown("""
<style>
section[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] {
    display: none !important;
}
.stApp {
    background-color: #fff8fa;
}
.stApp, .stApp p, .stApp label, .stApp span {
    color: #35232b;
}
h1, h2, h3 {
    color: #a31550 !important;
}
div[data-testid="stSidebar"] {
    background: #fff0f5 !important;
}
.main-title {
    color: #c2185b;
    font-size: 38px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# CUSTOMER LOGIN AND ROLE VERIFICATION
# --------------------------------------------------

user = st.session_state.get("user")
customer_id = st.session_state.get("customer_id")

if isinstance(user, dict) and str(user.get("role", "")).lower() == "customer":
    customer_id = user.get("id")
    st.session_state["customer_id"] = customer_id

if not customer_id:
    st.warning("Please login with your customer account first.")
    if st.button("Go to Login", type="primary"):
        st.switch_page("app.py")
    st.stop()

try:
    customer_id = int(customer_id)

    with get_connection() as conn:
        db_user = conn.execute(
            """
            SELECT id, name, email, role
            FROM users
            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

    if not db_user or str(db_user["role"]).lower() != "customer":
        for key in (
            "user", "logged_in", "customer_id",
            "owner_id", "owner_name", "admin_id"
        ):
            st.session_state.pop(key, None)

        st.error("Access denied. This page is only for customer accounts.")
        if st.button("Return to Login"):
            st.switch_page("app.py")
        st.stop()

    user = {
        "id": db_user["id"],
        "name": db_user["name"],
        "email": db_user["email"],
        "role": "customer"
    }
    st.session_state["user"] = user
    st.session_state["customer_id"] = user["id"]
    st.session_state["logged_in"] = True

except (TypeError, ValueError):
    st.error("Customer session is invalid. Please login again.")
    st.stop()
except Exception as error:
    st.error(f"Could not verify customer account: {error}")
    st.stop()


# --------------------------------------------------
# CUSTOMER-ONLY SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown("## GlamBook")
    st.caption(f"Customer Menu · {user['name']}")

    st.page_link("app.py", label="Home", icon="🏠")
    st.page_link("pages/_Customer_Panel.py", label="Customer Dashboard", icon="💗")
    st.page_link("pages/Search_Results.py", label="Search Parlours", icon="🔍")
    st.page_link("pages/_Book_Appointment.py", label="Book Appointment", icon="📅")
    st.page_link("pages/_My_Bookings.py", label="My Bookings", icon="🧾")
    st.page_link("pages/_Glambook_Chatbot.py", label="Beauty Assistant", icon="💬")

    st.divider()
    if st.button("Logout", key="booking_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id",
            "owner_id", "owner_name", "admin_id",
            "selected_parlour_id", "last_booking"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown('<div class="main-title">GlamBook</div>', unsafe_allow_html=True)
st.subheader("Book Your Beauty Appointment")
st.caption("Your Beauty, Your Style, Your Choice")


# --------------------------------------------------
# FETCH APPROVED PARLOURS
# --------------------------------------------------

with get_connection() as conn:
    parlours = conn.execute(
        """
        SELECT id, name, address, city, phone, description
        FROM parlours
        WHERE LOWER(COALESCE(status, '')) = 'approved'
          AND is_verified = 1
        ORDER BY name
        """
    ).fetchall()

if not parlours:
    st.info("No approved parlours are available currently.")
    st.stop()


# --------------------------------------------------
# PARLOUR SELECTION
# --------------------------------------------------

st.divider()
st.subheader("1. Select Your Parlour")

parlour_map = {parlour["id"]: parlour for parlour in parlours}
parlour_ids = list(parlour_map.keys())

preferred_parlour_id = st.session_state.get("selected_parlour_id")
try:
    preferred_parlour_id = int(preferred_parlour_id)
except (TypeError, ValueError):
    preferred_parlour_id = None

default_index = (
    parlour_ids.index(preferred_parlour_id)
    if preferred_parlour_id in parlour_ids else 0
)

selected_parlour_id = st.selectbox(
    "Choose a Parlour",
    options=parlour_ids,
    index=default_index,
    format_func=lambda parlour_id: (
        f"{parlour_map[parlour_id]['name']} - "
        f"{parlour_map[parlour_id]['city']}"
    )
)

selected_parlour = parlour_map[selected_parlour_id]

with get_connection() as conn:
    owner_contact = conn.execute(
        """
        SELECT u.name AS owner_name,
               u.email AS owner_email,
               p.phone AS owner_phone
        FROM parlours p
        JOIN users u ON u.id = p.owner_id
        WHERE p.id = ?
        """,
        (selected_parlour_id,)
    ).fetchone()


# --------------------------------------------------
# DISPLAY PARLOUR DETAILS
# --------------------------------------------------

with st.container(border=True):
    st.subheader(selected_parlour["name"])
    st.write("Address:", selected_parlour["address"])
    st.write("City:", selected_parlour["city"])
    st.write("Contact:", selected_parlour["phone"] or "Not provided")
    st.write("About:", selected_parlour["description"] or "No description available.")


# --------------------------------------------------
# FETCH AVAILABLE SERVICES
# --------------------------------------------------

with get_connection() as conn:
    services = conn.execute(
        """
        SELECT id, service_name, category, price, duration, description
        FROM services
        WHERE parlour_id = ?
          AND COALESCE(is_available, 0) = 1
        ORDER BY service_name
        """,
        (selected_parlour_id,)
    ).fetchall()

if not services:
    st.warning("This parlour has not added any available services.")
    st.stop()


# --------------------------------------------------
# SERVICE SELECTION
# --------------------------------------------------

st.divider()
st.subheader("2. Select Your Beauty Service")

service_map = {service["id"]: service for service in services}

selected_service_id = st.selectbox(
    "Choose Service",
    options=list(service_map.keys()),
    format_func=lambda service_id: (
        f"{service_map[service_id]['service_name']} - "
        f"₹{float(service_map[service_id]['price'] or 0):g}"
    )
)

selected_service = service_map[selected_service_id]

price_column, duration_column = st.columns(2)
price_column.metric("Service Price", f"₹{float(selected_service['price'] or 0):g}")
duration_column.metric("Duration", f"{selected_service['duration']} minutes")

if selected_service["description"]:
    st.caption(selected_service["description"])


# --------------------------------------------------
# DATE AND TIME SLOT SELECTION
# --------------------------------------------------

st.divider()
st.subheader("3. Select Appointment Date & Time")

start_time = datetime.strptime("09:00", "%H:%M")
all_times = [
    (start_time + timedelta(minutes=30 * index)).strftime("%I:%M %p")
    for index in range(19)
]

booking_date = st.date_input(
    "Appointment Date",
    min_value=date.today(),
    value=date.today(),
    key="appointment_date"
)

with get_connection() as conn:
    booked_rows = conn.execute(
        """
        SELECT booking_time
        FROM bookings
        WHERE parlour_id = ?
          AND booking_date = ?
          AND LOWER(status) IN ('pending', 'confirmed')
        """,
        (selected_parlour_id, booking_date.isoformat())
    ).fetchall()

booked_times = {row["booking_time"] for row in booked_rows}
available_times = [slot for slot in all_times if slot not in booked_times]

if booked_times:
    st.caption(
        f"{len(booked_times)} slot(s) are already reserved for this date "
        "and are hidden from the list."
    )

if not available_times:
    st.warning(
        "No slots are available for this parlour on the selected date. "
        "Please choose another date."
    )
    booking_time = None
    confirm_booking = False
else:
    with st.form("booking_form"):
        booking_time = st.selectbox(
            "Available Time Slots",
            options=available_times
        )
        st.caption(
            "Demo timings: 9:00 AM to 6:00 PM. "
            "Pending and confirmed bookings reserve their selected slot."
        )
        confirm_booking = st.form_submit_button(
            "Confirm Booking",
            type="primary",
            use_container_width=True
        )


# --------------------------------------------------
# SAVE BOOKING AND SEND OWNER EMAIL
# --------------------------------------------------

if confirm_booking:
    try:
        with get_connection() as conn:
            # Recheck the slot immediately before inserting to reduce
            # duplicate booking attempts from simultaneous sessions.
            slot_taken = conn.execute(
                """
                SELECT id
                FROM bookings
                WHERE parlour_id = ?
                  AND booking_date = ?
                  AND booking_time = ?
                  AND LOWER(status) IN ('pending', 'confirmed')
                LIMIT 1
                """,
                (
                    selected_parlour_id,
                    booking_date.isoformat(),
                    booking_time
                )
            ).fetchone()

            if slot_taken:
                st.error("This time slot has just been booked. Please choose another slot.")
                st.stop()

            cursor = conn.execute(
                """
                INSERT INTO bookings (
                    customer_id,
                    parlour_id,
                    service_id,
                    booking_date,
                    booking_time,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (
                    customer_id,
                    selected_parlour_id,
                    selected_service_id,
                    booking_date.isoformat(),
                    booking_time
                )
            )
            booking_id = cursor.lastrowid

            customer_row = conn.execute(
                "SELECT name FROM users WHERE id = ?",
                (customer_id,)
            ).fetchone()
            customer_name = customer_row["name"] if customer_row else "GlamBook customer"

        notification_details = {
            "booking_id": booking_id,
            "customer_name": customer_name,
            "parlour": selected_parlour["name"],
            "service": selected_service["service_name"],
            "date": booking_date.isoformat(),
            "time": booking_time,
            "price": selected_service["price"]
        }

        st.session_state["last_booking"] = {
            "id": booking_id,
            "parlour": selected_parlour["name"],
            "service": selected_service["service_name"],
            "date": booking_date.isoformat(),
            "time": booking_time,
            "price": selected_service["price"]
        }

        st.success("Appointment request submitted successfully.")

        email_ok, email_message = send_owner_email(
            owner_contact["owner_email"] if owner_contact else None,
            notification_details
        )

        if email_ok:
            st.success(email_message)
        else:
            st.warning(f"Booking saved, but owner email could not be sent: {email_message}")

    except sqlite3.IntegrityError:
        st.error("This time slot is already booked. Please select another slot.")
    except sqlite3.OperationalError as error:
        st.error(f"Database error: {error}")
    except Exception as error:
        st.error(f"Could not complete booking: {error}")


# --------------------------------------------------
# BOOKING CONFIRMATION
# --------------------------------------------------

booking = st.session_state.get("last_booking")

if booking:
    st.divider()
    st.subheader("4. Booking Confirmation")
    with st.container(border=True):
        st.success("Booking request submitted!")
        st.write("Booking ID:", booking["id"])
        st.write("Parlour:", booking["parlour"])
        st.write("Service:", booking["service"])
        st.write("Date:", booking["date"])
        st.write("Time:", booking["time"])
        st.markdown(f"### Amount: ₹{float(booking['price'] or 0):g}")
        st.warning("Status: Pending Owner Confirmation")

st.divider()
st.caption("GlamBook | Your Beauty Booking Partner")