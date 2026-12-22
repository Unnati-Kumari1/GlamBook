import streamlit as st
import secrets
import time
import hashlib
import hmac

from auth import login_user
from notify import send_admin_otp

st.set_page_config(
    page_title="GlamBook Admin Login",
    page_icon="🔐",
    layout="centered"
)

st.markdown("""
<style>
.stApp { background-color: #fff8fa; }
h1, h2 { color: #a31550; }
</style>
""", unsafe_allow_html=True)

st.title("🔐 GlamBook Admin Login")
st.caption("Restricted access for authorized administrators only.")

admin_email = st.secrets.get("admin", {}).get("email", "").strip().lower()

if not admin_email:
    st.error("Admin email is not configured in secrets.toml.")
    st.stop()

# ---------------- PASSWORD STAGE ----------------

if "admin_otp_hash" not in st.session_state:

    with st.form("admin_login_form"):
        email = st.text_input("Admin Email")
        password = st.text_input("Password", type="password")

        submitted = st.form_submit_button(
            "Continue",
            type="primary",
            use_container_width=True
        )

    if submitted:
        email = email.strip().lower()

        if not email or not password:
            st.error("Please enter email and password.")

        elif email != admin_email:
            st.error("Access denied. Unauthorized admin email.")

        else:
            try:
                result = login_user(email, password)

                if isinstance(result, tuple):
                    user, message = result
                else:
                    user = result
                    message = "Login successful."

                if not isinstance(user, dict):
                    st.error(message or "Invalid login details.")

                elif user.get("role") != "admin":
                    st.error("Access denied. Admin account required.")

                else:
                    otp = str(secrets.randbelow(900000) + 100000)

                    result = send_admin_otp(admin_email, otp)

                    if isinstance(result, tuple):
                        sent = result[0]
                        message = result[1] if len(result) > 1 else ""
                    else:
                        sent = bool(result)
                        message = ""

                    if sent:
                        st.session_state["admin_otp_hash"] = hashlib.sha256(
                            otp.encode()
                        ).hexdigest()

                        st.session_state["admin_otp_expiry"] = time.time() + 300
                        st.session_state["admin_otp_attempts"] = 0
                        st.session_state["admin_pending_user"] = user

                        st.success("OTP sent to your registered Gmail.")
                        st.rerun()
                    else:
                        st.error(f"OTP email could not be sent. {message}")

            except Exception as error:
                st.error(f"Login failed: {error}")

# ---------------- OTP STAGE ----------------

else:
    st.info("Enter the 6-digit OTP sent to your Gmail.")

    with st.form("admin_otp_form"):
        entered_otp = st.text_input(
            "Enter OTP",
            max_chars=6,
            type="password"
        )

        verify = st.form_submit_button(
            "Verify OTP",
            type="primary",
            use_container_width=True
        )

    if verify:
        if time.time() > st.session_state["admin_otp_expiry"]:
            st.error("OTP expired. Please login again.")
            for key in list(st.session_state.keys()):
                if key.startswith("admin_otp") or key == "admin_pending_user":
                    st.session_state.pop(key, None)
            st.rerun()

        elif st.session_state["admin_otp_attempts"] >= 3:
            st.error("Too many incorrect attempts. Please login again.")
            for key in list(st.session_state.keys()):
                if key.startswith("admin_otp") or key == "admin_pending_user":
                    st.session_state.pop(key, None)
            st.rerun()

        else:
            st.session_state["admin_otp_attempts"] += 1

            entered_hash = hashlib.sha256(
                entered_otp.encode()
            ).hexdigest()

            if hmac.compare_digest(
                entered_hash,
                st.session_state["admin_otp_hash"]
            ):
                user = st.session_state["admin_pending_user"]

                for key in list(st.session_state.keys()):
                    if key.startswith("admin_otp") or key == "admin_pending_user":
                        st.session_state.pop(key, None)

                for key in (
                    "customer_id", "owner_id", "owner_name"
                ):
                    st.session_state.pop(key, None)

                st.session_state["user"] = user
                st.session_state["logged_in"] = True
                st.session_state["admin_verified"] = True

                st.success("Admin verification successful!")
                st.switch_page("pages/_Admin_Dashboard.py")

            else:
                st.error("Incorrect OTP. Please try again.")

    if st.button("Cancel Login"):
        for key in list(st.session_state.keys()):
            if key.startswith("admin_otp") or key == "admin_pending_user":
                st.session_state.pop(key, None)
        st.rerun()

if st.button("Back to Customer / Owner Login"):
    st.switch_page("app.py")
