import streamlit as st
from auth import login_user, register_user
from chatbot_widget import render_floating_chatbot


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="GlamBook",
    page_icon="G",
    layout="wide"
)


# ==================================================
# SESSION MANAGEMENT
# ==================================================

def clear_role_session():
    for key in (
        "customer_id",
        "owner_id",
        "owner_name",
        "admin_id"
    ):
        st.session_state.pop(key, None)


def logout_session():
    for key in (
        "user",
        "logged_in",
        "customer_id",
        "owner_id",
        "owner_name",
        "admin_id",
        "selected_parlour_id"
    ):
        st.session_state.pop(key, None)


def open_dashboard(user):
    role = str(user.get("role", "")).lower()

    if role not in ("customer", "owner"):
        st.error("Invalid account role.")
        st.stop()

    user_id = user.get("id")

    if not user_id:
        st.error("User ID is missing. Please login again.")
        st.stop()

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        st.error("Invalid user ID. Please login again.")
        st.stop()

    clear_role_session()

    st.session_state["user"] = user
    st.session_state["logged_in"] = True

    if role == "customer":
        st.session_state["customer_id"] = user_id
        st.switch_page("pages/_Customer_Panel.py")
        st.stop()

    elif role == "owner":
        st.session_state["owner_id"] = user_id
        st.session_state["owner_name"] = user.get("name", "")
        st.switch_page("pages/_Owner_panel.py")
        st.stop()


# ==================================================
# GLOBAL CSS
# ==================================================

st.markdown("""
<style>
section[data-testid="stSidebarNav"] {
    display: none !important;
}

div[data-testid="stSidebar"] {
    background: #fff0f5 !important;
}

.stApp {
    background-color: #fff8fa !important;
}

.stApp, .stApp p, .stApp label,
.stApp span, .stApp div {
    color: #35232b;
}

h1, h2, h3 {
    color: #a31550 !important;
}

.main-title {
    color: #c2185b;
    font-size: 42px;
    font-weight: bold;
}

.subtitle {
    color: #777;
    font-size: 17px;
}

.offer {
    background: linear-gradient(120deg, #f8bbd0, #fce4ec);
    padding: 28px;
    border-radius: 18px;
    color: #880e4f;
}

.service-card {
    background: white;
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #f4dce5;
    margin-bottom: 12px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# CENTRAL LOGIN / ROLE-BASED REDIRECTION
# ==================================================

current_user = st.session_state.get("user")

# Recover old tuple sessions safely.
if isinstance(current_user, tuple):
    if current_user and isinstance(current_user[0], dict):
        current_user = current_user[0]
        st.session_state["user"] = current_user
    else:
        logout_session()
        current_user = None

# Remove invalid sessions.
if current_user is not None and not isinstance(current_user, dict):
    logout_session()
    current_user = None

# Redirect an already logged-in user.
if isinstance(current_user, dict):
    current_role = str(current_user.get("role", "")).lower()

    if current_role in ("customer", "owner"):
        open_dashboard(current_user)

    elif current_role == "admin":
        st.warning(
            "Admin account detected. "
            "Please use the separate Admin Login page."
        )

        if st.button("Go to Admin Login", use_container_width=True):
            logout_session()
            st.switch_page("pages/Admin_Login.py")

        st.stop()

    else:
        logout_session()
        st.error("Your account role is not recognized.")
        st.stop()


# ==================================================
# HOME PAGE HEADER
# ==================================================

st.markdown(
    "<h1 style='color:#c2185b'>GlamBook</h1>",
    unsafe_allow_html=True
)

st.subheader("Your Beauty, Your Style, Your Choice")
st.write("Login or create a Customer / Parlour Owner account.")


# ==================================================
# LOGIN AND REGISTRATION TABS
# ==================================================

login_tab, register_tab = st.tabs(["Login", "Create Account"])


# ==================================================
# LOGIN SECTION
# ==================================================

with login_tab:
    with st.form("glambook_login_form"):
        login_email = st.text_input("Email Address")
        login_password = st.text_input("Password", type="password")

        login_submit = st.form_submit_button(
            "Login",
            type="primary",
            use_container_width=True
        )

    if login_submit:
        if not login_email.strip() or not login_password:
            st.error("Please enter your email and password.")
        else:
            try:
                login_result = login_user(
                    login_email.strip(),
                    login_password
                )

                # Current auth.py returns a dictionary.
                # Older versions may return a tuple.
                if isinstance(login_result, tuple):
                    found_user = (
                        login_result[0] if len(login_result) > 0 else None
                    )
                    login_message = (
                        login_result[1]
                        if len(login_result) > 1
                        else "Login failed."
                    )
                else:
                    found_user = login_result
                    login_message = "Incorrect email or password."

                if isinstance(found_user, dict):
                    role = str(found_user.get("role", "")).lower()

                    if role == "admin":
                        st.error(
                            "Admin accounts must use the separate "
                            "Admin Login page below."
                        )

                    elif role in ("customer", "owner"):
                        # Remove previous login data, then save this user.
                        logout_session()
                        open_dashboard(found_user)

                    else:
                        st.error("This account has an invalid role.")

                else:
                    st.error(
                        login_message or "Incorrect email or password."
                    )

            except Exception as error:
                st.error(f"Login failed: {error}")


# ==================================================
# REGISTRATION SECTION
# ==================================================

with register_tab:
    with st.form("glambook_register_form"):
        register_name = st.text_input("Full Name")
        register_email = st.text_input("Email Address")
        register_password = st.text_input("Password", type="password")
        register_confirm = st.text_input(
            "Confirm Password",
            type="password"
        )

        register_role = st.selectbox(
            "Create account as",
            ["customer", "owner"],
            format_func=lambda value: (
                "Customer" if value == "customer" else "Parlour Owner"
            )
        )

        register_submit = st.form_submit_button(
            "Create Account",
            type="primary",
            use_container_width=True
        )

    if register_submit:
        if not register_name.strip() or not register_email.strip():
            st.error("Please fill in your name and email.")

        elif len(register_password) < 8:
            st.error("Password must contain at least 8 characters.")

        elif register_password != register_confirm:
            st.error("Passwords do not match.")

        else:
            try:
                registration_result = register_user(
                    register_name.strip(),
                    register_email.strip(),
                    register_password,
                    register_role
                )

                if isinstance(registration_result, tuple):
                    ok, message = registration_result
                else:
                    ok = bool(registration_result)
                    message = "Account created successfully."

                if ok:
                    st.success(
                        message or
                        "Account created successfully. Please login."
                    )
                else:
                    st.error(
                        message or "Account could not be created."
                    )

            except Exception as error:
                st.error(f"Registration failed: {error}")


# ==================================================
# ADMIN LOGIN BUTTON
# ==================================================

st.divider()
st.caption("Authorized administrator?")

if st.button("🔐 Admin Login", use_container_width=True):
    st.switch_page("pages/Admin_Login.py")


# ==================================================
# HEADER
# ==================================================

st.divider()

col1, col2 = st.columns([3, 1])

with col1:
    st.markdown(
        '<div class="main-title">GlamBook</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">'
        'Your Beauty, Your Style, Your Choice'
        '</div>',
        unsafe_allow_html=True
    )

with col2:
    st.write("Find parlours by location and service")


# ==================================================
# SEARCH FORM
# ==================================================

st.divider()
st.subheader("Find Your Beauty Service")

if "glambook_search_city" not in st.session_state:
    st.session_state.glambook_search_city = ""

if "glambook_search_service" not in st.session_state:
    st.session_state.glambook_search_service = ""

with st.form("glambook_parlour_search_form"):
    city_col, service_col = st.columns([1, 2])

    with city_col:
        city_input = st.text_input(
            "Your City",
            value=st.session_state.glambook_search_city,
            placeholder="Enter city, e.g. Ara"
        )

    with service_col:
        service_input = st.text_input(
            "Search Service",
            value=st.session_state.glambook_search_service,
            placeholder=(
                "Try facial, haircut, waxing, bridal makeup..."
            )
        )

    search_col, clear_col = st.columns([1, 1])

    with search_col:
        search_clicked = st.form_submit_button(
            "🔍 Search Parlours",
            type="primary",
            use_container_width=True
        )

    with clear_col:
        clear_clicked = st.form_submit_button(
            "Clear Search",
            use_container_width=True
        )

if search_clicked:
    st.session_state.glambook_search_city = city_input.strip()
    st.session_state.glambook_search_service = service_input.strip()
    st.switch_page("pages/Search_Results.py")

if clear_clicked:
    st.session_state.glambook_search_city = ""
    st.session_state.glambook_search_service = ""
    st.rerun()


# ==================================================
# OFFER BANNER
# ==================================================

st.markdown("""
<div class="offer">
    <h2>Welcome to GlamBook!</h2>
    <h3>Discover Your Perfect Beauty Experience</h3>
    <p>Explore beauty services and book your favourite parlour.</p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# CATEGORIES
# ==================================================

st.write("")
st.subheader("Explore Categories")

categories = [
    ("Hair Care", "Hair services"),
    ("Skin Care", "Facial and skincare"),
    ("Nail Care", "Nail services"),
    ("Makeup", "Party and bridal makeup"),
    ("Threading", "Threading services"),
    ("Spa", "Relaxation and spa")
]

cols = st.columns(3)

for i, (category, description) in enumerate(categories):
    with cols[i % 3]:
        st.markdown(f"""
        <div class="service-card">
            <h3>{category}</h3>
            <p>{description}</p>
        </div>
        """, unsafe_allow_html=True)


# ==================================================
# SHARED FLOATING GLAMBOOK CHATBOT
# ==================================================

render_floating_chatbot()


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown(
    "<center>GlamBook | Your Beauty Booking Partner</center>",
    unsafe_allow_html=True
)