"""
GlamBook Email Notification System
SMS notifications have been removed.
Credentials are stored in .streamlit/secrets.toml
"""

import smtplib
from email.message import EmailMessage


# --------------------------------------------------
# COMMON EMAIL SENDER
# --------------------------------------------------

def send_email(receiver, subject, body):
    import streamlit as st

    cfg = st.secrets.get("email", {})

    required = (
        "smtp_server",
        "smtp_port",
        "sender_email",
        "app_password"
    )

    if not receiver:
        return False, "Receiver email address is missing."

    if not all(cfg.get(key) for key in required):
        return False, "Email credentials are not configured."

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = cfg["sender_email"]
    msg["To"] = receiver
    msg.set_content(body)

    try:
        with smtplib.SMTP(
            cfg["smtp_server"],
            int(cfg["smtp_port"])
        ) as server:

            server.starttls()
            server.login(
                cfg["sender_email"],
                cfg["app_password"]
            )
            server.send_message(msg)

        return True, f"Email successfully sent to {receiver}."

    except Exception as exc:
        return False, f"Email sending failed: {exc}"


# --------------------------------------------------
# 1. NEW BOOKING EMAIL TO OWNER
# --------------------------------------------------

def send_owner_email(owner_email, booking_details):

    body = (
        "You have received a new booking request on GlamBook.\n\n"
        f"Booking ID: {booking_details['booking_id']}\n"
        f"Customer: {booking_details['customer_name']}\n"
        f"Parlour: {booking_details['parlour']}\n"
        f"Service: {booking_details['service']}\n"
        f"Date: {booking_details['date']}\n"
        f"Time: {booking_details['time']}\n"
        f"Amount: INR {booking_details['price']}\n"
        "Status: Pending owner confirmation\n\n"
        "Please login to GlamBook to accept or reject this request."
    )

    return send_email(
        owner_email,
        f"New GlamBook booking request #{booking_details['booking_id']}",
        body
    )


# --------------------------------------------------
# 2. CONFIRMATION / REJECTION EMAIL TO CUSTOMER
# --------------------------------------------------

def send_customer_status_email(
    customer_email,
    booking_details,
    status
):

    status = str(status).lower()

    if status not in ("confirmed", "rejected"):
        return False, "Invalid booking status."

    if status == "confirmed":

        subject = (
            f"Your GlamBook Appointment is Confirmed! "
            f"#{booking_details['booking_id']}"
        )

        message = (
            "Good news! Your appointment has been confirmed "
            "by the parlour owner."
        )

    else:

        subject = (
            f"GlamBook Booking Rejected "
            f"#{booking_details['booking_id']}"
        )

        message = (
            "Unfortunately, your appointment request has been "
            "rejected by the parlour owner. Please book another "
            "appointment through GlamBook."
        )

    body = (
        f"Hello {booking_details['customer_name']},\n\n"
        f"{message}\n\n"
        f"Booking ID: {booking_details['booking_id']}\n"
        f"Parlour: {booking_details['parlour']}\n"
        f"Service: {booking_details['service']}\n"
        f"Date: {booking_details['date']}\n"
        f"Time: {booking_details['time']}\n"
        f"Amount: INR {booking_details['price']}\n"
        f"Status: {status.title()}\n\n"
        "Thank you for choosing GlamBook!\n"
        "Your Beauty, Your Style, Your Choice."
    )

    return send_email(
        customer_email,
        subject,
        body
    )


# --------------------------------------------------
# 3. CANCELLATION EMAIL TO PARLOUR OWNER
# --------------------------------------------------

def send_owner_cancellation_email(
    owner_email,
    booking_details
):

    body = (
        "Hello,\n\n"
        "A customer has cancelled their GlamBook appointment.\n\n"
        f"Booking ID: {booking_details['booking_id']}\n"
        f"Customer: {booking_details['customer_name']}\n"
        f"Parlour: {booking_details['parlour']}\n"
        f"Service: {booking_details['service']}\n"
        f"Date: {booking_details['date']}\n"
        f"Time: {booking_details['time']}\n"
        f"Amount: INR {booking_details['price']}\n"
        "Status: Cancelled by customer\n\n"
        "Please check your GlamBook Owner Panel."
    )

    return send_email(
        owner_email,
        f"GlamBook Booking Cancelled #{booking_details['booking_id']}",
        body
    )


# --------------------------------------------------
# 4. CUSTOMER CANCELLATION CONFIRMATION EMAIL
# --------------------------------------------------

def send_customer_cancellation_email(
    customer_email,
    booking_details
):

    body = (
        f"Hello {booking_details['customer_name']},\n\n"
        "Your GlamBook appointment has been cancelled successfully.\n\n"
        f"Booking ID: {booking_details['booking_id']}\n"
        f"Parlour: {booking_details['parlour']}\n"
        f"Service: {booking_details['service']}\n"
        f"Date: {booking_details['date']}\n"
        f"Time: {booking_details['time']}\n"
        f"Amount: INR {booking_details['price']}\n"
        "Status: Cancelled\n\n"
        "Thank you for choosing GlamBook."
    )

    return send_email(
        customer_email,
        f"GlamBook Cancellation Confirmation #{booking_details['booking_id']}",
        body
    )
def send_admin_otp(receiver, otp):
    subject = "GlamBook Admin Login OTP"
    body = f"""
Hello Admin,

Your GlamBook Admin Login OTP is: {otp}

This OTP is valid for 5 minutes.
Do not share it with anyone.

Regards,
GlamBook Security Team
"""
    return send_email(receiver, subject, body)
