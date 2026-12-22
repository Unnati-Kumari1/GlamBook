import streamlit as st
from database import get_connection
from notify import (
    send_owner_cancellation_email,
    send_customer_cancellation_email
)
from datetime import datetime, timezone, date
import math


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="GlamBook - My Bookings",
    page_icon="🧾",
    layout="wide"
)


# --------------------------------------------------
# HIDE STREAMLIT DEFAULT PAGE NAVIGATION
# --------------------------------------------------

st.markdown("""
<style>
section[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] {
    display: none !important;
}

.stApp {
    background: #fff8fa !important;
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
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# CUSTOMER AUTHENTICATION AND ROLE VERIFICATION
# --------------------------------------------------

user = st.session_state.get("user")
customer_id = st.session_state.get("customer_id")

# Prefer the authenticated customer dictionary.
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

    # Verify the account and role against the database.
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

    # Rebuild a trusted session from the database record.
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
    st.page_link(
        "pages/_Customer_Panel.py",
        label="Customer Dashboard",
        icon="💗"
    )
    st.page_link(
        "pages/Search_Results.py",
        label="Search Parlours",
        icon="🔍"
    )
    st.page_link(
        "pages/_Book_Appointment.py",
        label="Book Appointment",
        icon="📅"
    )
    st.page_link(
        "pages/_My_Bookings.py",
        label="My Bookings",
        icon="🧾"
    )
    st.page_link(
        "pages/_Glambook_Chatbot.py",
        label="Beauty Assistant",
        icon="💬"
    )

    st.divider()

    if st.button("Logout", key="my_bookings_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id",
            "owner_id", "owner_name", "admin_id",
            "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("My Bookings")
st.caption("View your beauty appointment history and booking status.")


# --------------------------------------------------
# HELPER: CHECK CANCELLATION DEADLINE
# --------------------------------------------------

def get_cancellation_time(created_at):
    if not created_at:
        return None, None

    try:
        booking_created = datetime.fromisoformat(str(created_at))

        # SQLite CURRENT_TIMESTAMP is UTC without timezone info.
        if booking_created.tzinfo is None:
            booking_created = booking_created.replace(tzinfo=timezone.utc)
        else:
            booking_created = booking_created.astimezone(timezone.utc)

        deadline = booking_created.timestamp() + 3600
        current_time = datetime.now(timezone.utc).timestamp()
        remaining_seconds = deadline - current_time

        return remaining_seconds > 0, remaining_seconds

    except (ValueError, TypeError):
        return None, None


def appointment_is_past(booking_date, booking_time):
    """Feedback is enabled only after the scheduled appointment time."""
    try:
        appointment_date = date.fromisoformat(str(booking_date))
        appointment_clock = datetime.strptime(
            str(booking_time).strip(), "%H:%M"
        ).time()
        appointment = datetime.combine(appointment_date, appointment_clock)
        return appointment < datetime.now()
    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# FETCH ONLY THE LOGGED-IN CUSTOMER'S BOOKINGS
# --------------------------------------------------

with get_connection() as conn:
    bookings = conn.execute(
        """
        SELECT
            b.id AS booking_id,
            b.booking_date,
            b.booking_time,
            b.status,
            b.created_at,
            p.id AS parlour_id,
            p.name AS parlour_name,
            p.address AS parlour_address,
            p.phone AS parlour_phone,
            p.owner_id,
            owner.email AS owner_email,
            s.service_name,
            s.price,
            s.duration,
            customer.name AS customer_name,
            customer.email AS customer_email
        FROM bookings b
        JOIN parlours p ON p.id = b.parlour_id
        JOIN services s ON s.id = b.service_id
        JOIN users customer ON customer.id = b.customer_id
        JOIN users owner ON owner.id = p.owner_id
        WHERE b.customer_id = ?
        ORDER BY b.id DESC
        """,
        (customer_id,)
    ).fetchall()


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

total = len(bookings)

pending = sum(1 for b in bookings if str(b["status"]).lower() == "pending")
confirmed = sum(1 for b in bookings if str(b["status"]).lower() == "confirmed")
cancelled = sum(1 for b in bookings if str(b["status"]).lower() == "cancelled")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Bookings", total)
c2.metric("Pending", pending)
c3.metric("Confirmed", confirmed)
c4.metric("Cancelled", cancelled)

st.divider()


# --------------------------------------------------
# DISPLAY BOOKINGS
# --------------------------------------------------

if not bookings:
    st.info("You have not made any bookings yet.")

else:
    for booking in bookings:
        booking_id = booking["booking_id"]
        status = str(booking["status"]).lower()

        with st.container(border=True):
            st.subheader(
                f"{booking['parlour_name']} - {booking['service_name']}"
            )

            st.write(f"**Booking ID:** {booking_id}")
            st.write(f"**Customer:** {booking['customer_name']}")
            st.write(f"**Date:** {booking['booking_date']}")
            st.write(f"**Time:** {booking['booking_time']}")
            st.write(f"**Duration:** {booking['duration']} minutes")
            st.write(f"**Amount:** ₹{booking['price']:g}")
            st.write(f"**Address:** {booking['parlour_address']}")

            if booking["parlour_phone"]:
                st.write(f"**Parlour Contact:** {booking['parlour_phone']}")

            st.divider()

            # PENDING OR CONFIRMED BOOKING
            if status in ("pending", "confirmed"):
                if status == "pending":
                    st.warning("Waiting for owner confirmation.")
                else:
                    st.success(
                        "Your appointment is confirmed by the parlour."
                    )

                can_cancel, remaining_seconds = get_cancellation_time(
                    booking["created_at"]
                )

                if can_cancel is True:
                    remaining_minutes = math.ceil(remaining_seconds / 60)
                    st.info(
                        f"You can cancel this booking for the next "
                        f"{remaining_minutes} minute(s)."
                    )

                    if st.button(
                        "Cancel Booking",
                        key=f"cancel_{booking_id}",
                        use_container_width=True
                    ):
                        # Atomic database check: only allow cancellation
                        # within one hour of booking creation.
                        with get_connection() as conn:
                            result = conn.execute(
                                """
                                UPDATE bookings
                                SET status = 'cancelled'
                                WHERE id = ?
                                  AND customer_id = ?
                                  AND LOWER(status) IN ('pending', 'confirmed')
                                  AND created_at >= datetime('now', '-1 hour')
                                """,
                                (booking_id, customer_id)
                            )
                            conn.commit()

                        if result.rowcount == 1:
                            details = {
                                "booking_id": booking_id,
                                "customer_name": booking["customer_name"],
                                "parlour": booking["parlour_name"],
                                "service": booking["service_name"],
                                "date": booking["booking_date"],
                                "time": booking["booking_time"],
                                "price": booking["price"]
                            }

                            owner_success, owner_message = (
                                send_owner_cancellation_email(
                                    booking["owner_email"], details
                                )
                            )

                            customer_success, customer_message = (
                                send_customer_cancellation_email(
                                    booking["customer_email"], details
                                )
                            )

                            st.success(
                                "Your booking has been cancelled successfully."
                            )

                            if owner_success:
                                st.success(
                                    "Cancellation email sent to parlour owner."
                                )
                            else:
                                st.warning(f"Owner email: {owner_message}")

                            if customer_success:
                                st.success(
                                    "Cancellation confirmation email sent to you."
                                )
                            else:
                                st.warning(f"Customer email: {customer_message}")

                            st.rerun()
                        else:
                            st.warning(
                                "Cancellation failed. The one-hour limit may "
                                "have expired or the booking was already updated."
                            )
                            st.rerun()

                elif can_cancel is False:
                    st.info(
                        "The 1-hour cancellation window has expired. "
                        "You can no longer cancel this booking."
                    )
                else:
                    st.warning(
                        "Cancellation time could not be verified. "
                        "Please contact the parlour."
                    )

            # REJECTED
            elif status == "rejected":
                st.error("This booking request was rejected by the parlour.")

            # CANCELLED
            elif status == "cancelled":
                st.info("This appointment has been cancelled.")

            else:
                st.info(f"Booking Status: {status.title()}")

            # CUSTOMER FEEDBACK & RATING
            feedback_allowed = (
                status == "confirmed"
                and appointment_is_past(
                    booking["booking_date"],
                    booking["booking_time"]
                )
            )

            if feedback_allowed:
                with get_connection() as conn:
                    existing_feedback = conn.execute(
                        """
                        SELECT rating, review, created_at
                        FROM feedback
                        WHERE booking_id = ?
                          AND customer_id = ?
                        """,
                        (booking_id, customer_id)
                    ).fetchone()

                st.divider()
                st.subheader("⭐ Rate Your Experience")

                if existing_feedback:
                    st.success(
                        f"You rated this appointment "
                        f"{existing_feedback['rating']}/5 stars."
                    )
                    st.write(
                        existing_feedback["review"]
                        or "No written review was added."
                    )
                    st.caption(
                        f"Submitted: {existing_feedback['created_at']}"
                    )
                else:
                    st.caption(
                        "Your appointment time has passed. Share your "
                        "experience with this parlour."
                    )

                    with st.form(key=f"feedback_form_{booking_id}"):
                        rating = st.select_slider(
                            "Your rating",
                            options=[1, 2, 3, 4, 5],
                            value=5,
                            format_func=lambda value: (
                                f"{value} star" if value == 1
                                else f"{value} stars"
                            )
                        )

                        review = st.text_area(
                            "Write a review (optional)",
                            max_chars=1000,
                            placeholder="Tell us about your experience..."
                        )

                        submitted = st.form_submit_button(
                            "Submit Feedback",
                            use_container_width=True
                        )

                    if submitted:
                        try:
                            with get_connection() as conn:
                                # Recheck eligibility and ownership in the
                                # database before saving customer feedback.
                                valid_booking = conn.execute(
                                    """
                                    SELECT b.id
                                    FROM bookings b
                                    WHERE b.id = ?
                                      AND b.customer_id = ?
                                      AND LOWER(b.status) = 'confirmed'
                                    """,
                                    (booking_id, customer_id)
                                ).fetchone()

                                if not valid_booking or not appointment_is_past(
                                    booking["booking_date"],
                                    booking["booking_time"]
                                ):
                                    st.error(
                                        "Feedback is available only after a "
                                        "confirmed appointment has passed."
                                    )
                                else:
                                    conn.execute(
                                        """
                                        INSERT INTO feedback (
                                            customer_id,
                                            parlour_id,
                                            booking_id,
                                            rating,
                                            review
                                        )
                                        VALUES (?, ?, ?, ?, ?)
                                        """,
                                        (
                                            customer_id,
                                            booking["parlour_id"],
                                            booking_id,
                                            int(rating),
                                            review.strip()
                                        )
                                    )
                                    conn.commit()

                                    st.success(
                                        "Thank you! Your feedback has been "
                                        "submitted successfully."
                                    )
                                    st.rerun()

                        except Exception as error:
                            if "UNIQUE constraint failed" in str(error):
                                st.warning(
                                    "Feedback for this booking has already "
                                    "been submitted."
                                )
                            else:
                                st.error(
                                    f"Could not save feedback: {error}"
                                )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("GlamBook | Your Beauty, Your Style, Your Choice.")


