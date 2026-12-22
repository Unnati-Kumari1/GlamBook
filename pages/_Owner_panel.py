import sqlite3
from datetime import date
from io import BytesIO

import pandas as pd
import streamlit as st

from database import get_connection
from auth import hash_password, verify_password, register_user, require_role
from image_utils import save_image, display_image
from chatbot_widget import render_floating_chatbot


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="GlamBook - Owner Panel",
    page_icon="💇",
    layout="wide"
)

central_user = st.session_state.get("user")
if central_user:
    central_user = require_role("owner")
    st.session_state.owner_id = central_user["id"]
    st.session_state.owner_name = central_user["name"]


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>
/* --------------------------------------------------
   GLAMBOOK OWNER PANEL — MATCHING CUSTOMER THEME
   UI-only styling; dashboard logic remains unchanged.
-------------------------------------------------- */

:root {
    --gb-pink: #c2185b;
    --gb-pink-dark: #a31550;
    --gb-pink-deep: #880e4f;
    --gb-soft-pink: #fff0f5;
    --gb-page: #fff8fa;
    --gb-border: #f3d5e1;
    --gb-text: #49313c;
    --gb-muted: #896f7b;
    --gb-white: #ffffff;
}

.stApp {
    background: var(--gb-page) !important;
    color: var(--gb-text) !important;
}

.stApp p, .stApp label, .stApp span, .stApp div,
.stApp li, .stApp small {
    color: var(--gb-text);
}

/* Main content width and typography */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4,
.main-title {
    color: var(--gb-pink-dark) !important;
    font-weight: 750 !important;
    letter-spacing: -0.35px;
}

.main-title {
    font-size: clamp(2rem, 4vw, 2.65rem);
    line-height: 1.15;
    margin-bottom: 0.2rem;
}

[data-testid="stCaptionContainer"] p,
.stCaption {
    color: var(--gb-muted) !important;
}


.owner-hero {
    background: linear-gradient(115deg, #a31550 0%, #c2185b 58%, #df6b91 100%);
    border-radius: 22px;
    padding: 30px 34px;
    margin: 8px 0 24px 0;
    box-shadow: 0 10px 26px rgba(163, 21, 80, 0.16);
}
.owner-hero-kicker {
    color: #ffe1ec !important;
    font-size: 0.76rem;
    font-weight: 750;
    letter-spacing: 2px;
    margin-bottom: 9px;
}
.owner-hero-title {
    color: #ffffff !important;
    font-size: clamp(1.55rem, 3vw, 2.15rem);
    font-weight: 800;
    line-height: 1.2;
    margin-bottom: 8px;
}
.owner-hero-subtitle {
    color: #fff1f6 !important;
    font-size: 0.98rem;
    max-width: 720px;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #ffffff;
    border: 1px solid #f3d5e1 !important;
    border-radius: 18px !important;
    padding: 18px 20px;
    box-shadow: 0 5px 18px rgba(120, 40, 75, 0.045);
}
[data-testid="stExpander"] {
    background: #ffffff;
    border: 1px solid #f3d5e1 !important;
    border-radius: 16px !important;
    overflow: hidden;
}
[data-testid="stExpander"] summary {
    color: #a31550 !important;
    font-weight: 750 !important;
}

/* Sidebar */
section[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] {
    display: none !important;
}

div[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #fff0f5 0%, #fff8fa 100%) !important;
    border-right: 1px solid var(--gb-border);
}

div[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {
    color: var(--gb-pink-dark) !important;
}

div[data-testid="stSidebar"] .stButton button,
div[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    border-radius: 12px !important;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {
    background: var(--gb-pink) !important;
    color: #ffffff !important;
    border: 1px solid var(--gb-pink) !important;
    border-radius: 12px !important;
    min-height: 2.75rem;
    font-weight: 650 !important;
    box-shadow: 0 4px 12px rgba(194, 24, 91, 0.12);
    transition: all 0.18s ease-in-out;
}

.stButton > button p,
.stFormSubmitButton > button p,
.stDownloadButton > button p {
    color: #ffffff !important;
    font-weight: 650 !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
.stDownloadButton > button:hover {
    background: var(--gb-pink-deep) !important;
    border-color: var(--gb-pink-deep) !important;
    color: #ffffff !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(136, 14, 79, 0.18);
}

/* Text inputs, dropdowns and uploaders */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input,
.stTimeInput input,
[data-baseweb="select"] > div {
    background: #ffffff !important;
    color: var(--gb-text) !important;
    border: 1px solid var(--gb-border) !important;
    border-radius: 11px !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus,
.stNumberInput input:focus,
.stDateInput input:focus,
.stTimeInput input:focus {
    border-color: var(--gb-pink) !important;
    box-shadow: 0 0 0 2px rgba(194, 24, 91, 0.10) !important;
}

[data-testid="stFileUploader"] section {
    background: #ffffff !important;
    border: 1px dashed #e8a9c2 !important;
    border-radius: 14px !important;
}

/* Radio buttons and checkboxes */
.stRadio [role="radiogroup"] label,
.stCheckbox label {
    color: var(--gb-text) !important;
}

.stRadio [role="radiogroup"] label:has(input:checked) {
    color: var(--gb-pink-dark) !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid var(--gb-border);
    border-radius: 16px;
    padding: 15px 17px;
    box-shadow: 0 4px 14px rgba(120, 40, 75, 0.045);
}

[data-testid="stMetricLabel"] p {
    color: var(--gb-muted) !important;
    font-weight: 600;
}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] div {
    color: var(--gb-pink-dark) !important;
    font-weight: 750 !important;
}

/* Forms and bordered containers */
[data-testid="stForm"],
[data-testid="stVerticalBlockBorderWrapper"] > div {
    border-color: var(--gb-border) !important;
    border-radius: 16px !important;
}

[data-testid="stForm"] {
    background: rgba(255, 255, 255, 0.82);
    padding: 1rem;
}

/* Alerts */
[data-testid="stAlert"] {
    border-radius: 13px !important;
    border: 1px solid var(--gb-border) !important;
}

/* Tables and dataframe */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid var(--gb-border);
    border-radius: 13px;
    overflow: hidden;
}

/* Dividers */
hr {
    border-color: var(--gb-border) !important;
}

/* Tabs, if used on this page */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stTabs [data-baseweb="tab"] {
    background: #fff0f5;
    border-radius: 10px 10px 0 0;
    color: var(--gb-pink-dark) !important;
    padding: 9px 16px;
}

.stTabs [aria-selected="true"] {
    background: #ffffff !important;
    border-bottom: 3px solid var(--gb-pink) !important;
}

/* Keep the shared floating chatbot above page content */
</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE / OWNER AUTHENTICATION
# ==================================================

if "owner_id" not in st.session_state:
    st.session_state.owner_id = None
if "owner_name" not in st.session_state:
    st.session_state.owner_name = None

session_user = st.session_state.get("user")
owner_id = None

if isinstance(session_user, dict):
    if str(session_user.get("role", "")).lower() != "owner":
        st.error("Access denied. This page is only for parlour owners.")
        st.stop()
    owner_id = session_user.get("id")
    st.session_state["owner_id"] = owner_id
    st.session_state["owner_name"] = session_user.get("name", "Owner")
else:
    # Compatibility with the older owner_id session used by this project.
    owner_id = st.session_state.get("owner_id")

if owner_id:
    try:
        owner_id = int(owner_id)
        with get_connection() as conn:
            verified_owner = conn.execute(
                "SELECT id, name, email, role FROM users WHERE id = ?",
                (owner_id,)
            ).fetchone()

        if not verified_owner or str(verified_owner["role"]).lower() != "owner":
            for key in (
                "user", "logged_in", "customer_id", "owner_id",
                "owner_name", "admin_id"
            ):
                st.session_state.pop(key, None)
            st.error("Owner account could not be verified. Please login again.")
            st.stop()

        owner_user = {
            "id": verified_owner["id"],
            "name": verified_owner["name"],
            "email": verified_owner["email"],
            "role": "owner"
        }
        st.session_state["user"] = owner_user
        st.session_state["owner_id"] = owner_user["id"]
        st.session_state["owner_name"] = owner_user["name"]
        st.session_state["logged_in"] = True

    except (TypeError, ValueError):
        st.error("Owner session is invalid. Please login again.")
        st.stop()
else:
    st.session_state["owner_id"] = None


# ==================================================
# OWNER-ONLY NAVIGATION
# ==================================================

if st.session_state.get("owner_id"):
    with st.sidebar:
        st.markdown("## GlamBook")
        st.caption(f"Owner Menu · {st.session_state.get('owner_name', 'Owner')}")
        st.page_link("pages/_Owner_panel.py", label="Owner Dashboard", icon="🏬")
        st.page_link("pages/_Manage_Services.py", label="Manage Services", icon="💅")
        st.page_link("pages/_Owner_Bookings.py", label="Owner Bookings", icon="📋")
        st.divider()
        if st.button("Logout", key="owner_sidebar_logout", use_container_width=True):
            for key in (
                "user", "logged_in", "customer_id", "owner_id",
                "owner_name", "admin_id", "selected_parlour_id"
            ):
                st.session_state.pop(key, None)
            st.switch_page("app.py")


# ==================================================
# HEADER
# ==================================================

st.markdown(
    '<div class="main-title">GlamBook</div>',
    unsafe_allow_html=True
)
st.write("Your Beauty Business, One Platform.")
st.divider()


# ==================================================
# HELPER: GET OWNER PARLOUR
# ==================================================

def get_owner_parlour(owner_id):
    conn = get_connection()
    try:
        return conn.execute("""
            SELECT
                id, name, address, city, phone, description,
                image_path, is_verified, status
            FROM parlours
            WHERE owner_id = ?
            ORDER BY id
            LIMIT 1
        """, (owner_id,)).fetchone()
    finally:
        conn.close()


# ==================================================
# HELPER: OWNER LOGIN
# ==================================================

def owner_login(email, password):
    email = email.strip().lower()

    conn = get_connection()
    try:
        user = conn.execute("""
            SELECT id, name, email, password, role
            FROM users
            WHERE LOWER(email) = ?
              AND role = 'owner'
        """, (email,)).fetchone()

        if not user or not verify_password(password, user["password"]):
            return None

        # Upgrade legacy SHA-256 hashes after successful verification.
        if not user["password"].startswith("pbkdf2$"):
            conn.execute("""
                UPDATE users
                SET password = ?
                WHERE id = ?
            """, (hash_password(password), user["id"]))
            conn.commit()

        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": "owner"
        }
    finally:
        conn.close()


# ==================================================
# LOGIN / REGISTRATION SCREEN
# ==================================================

if not st.session_state.owner_id:

    st.subheader("Parlour Owner Portal")

    choice = st.radio(
        "Choose an option",
        ["Login", "Register"],
        horizontal=True
    )

    if choice == "Login":

        st.subheader("Owner Login")

        with st.form("owner_login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if submitted:
            if not email.strip() or not password:
                st.error("Please enter email and password.")
            else:
                owner = owner_login(email, password)

                if owner:
                    st.session_state.owner_id = owner["id"]
                    st.session_state.owner_name = owner["name"]
                    st.session_state.user = owner
                    st.session_state.logged_in = True
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid owner email or password.")

    else:

        st.subheader("Create Owner Account")

        with st.form("owner_registration_form"):
            name = st.text_input("Owner Name")
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )
            submitted = st.form_submit_button(
                "Register",
                use_container_width=True
            )

        if submitted:
            if not name.strip() or not email.strip() or not password:
                st.error("Please fill all required fields.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = register_user(
                    name,
                    email,
                    password,
                    "owner"
                )

                if success:
                    st.success(
                        "Owner account created. Please login and register your parlour."
                    )
                else:
                    st.error(message)


# ==================================================
# OWNER DASHBOARD
# ==================================================

else:

    owner_id = st.session_state.owner_id

    st.markdown(
        f"""
        <div class="owner-hero">
            <div class="owner-hero-kicker">GLAMBOOK · OWNER SPACE</div>
            <div class="owner-hero-title">Welcome back, {st.session_state.owner_name or 'Owner'}! ✨</div>
            <div class="owner-hero-subtitle">
                Manage your parlour, showcase your services and track your business.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown("## Your Owner Dashboard")

    parlour = get_owner_parlour(owner_id)

    # ----------------------------------------------
    # PARLOUR REGISTRATION
    # ----------------------------------------------

    if parlour is None:

        with st.container(border=True):
            st.info("You have not registered a parlour yet.")
            st.subheader("Register Your Parlour")

            with st.form("parlour_registration_form"):
                parlour_name = st.text_input("Parlour Name")
                address = st.text_area("Full Address")
                city = st.text_input("City")
                phone = st.text_input("Contact Number")
                description = st.text_area("About Your Parlour")

                submitted = st.form_submit_button(
                    "Register Parlour",
                    use_container_width=True
                )

            if submitted:
                if not parlour_name.strip() or not address.strip() or not city.strip():
                    st.error("Parlour name, address and city are required.")
                else:
                    conn = get_connection()
                    try:
                        conn.execute("""
                            INSERT INTO parlours (
                                owner_id, name, address, city,
                                phone, description, status, is_verified
                            )
                            VALUES (?, ?, ?, ?, ?, ?, 'pending', 0)
                        """, (
                            owner_id,
                            parlour_name.strip(),
                            address.strip(),
                            city.strip(),
                            phone.strip(),
                            description.strip()
                        ))
                        conn.commit()
                        st.success("Parlour registered successfully. Await admin approval.")
                        st.rerun()
                    except sqlite3.IntegrityError as error:
                        conn.rollback()
                        st.error(f"Could not register parlour: {error}")
                    finally:
                        conn.close()

    else:

        # ------------------------------------------
        # PARLOUR DETAILS
        # ------------------------------------------

        with st.container(border=True):
            st.markdown("### Your Parlour Details")

            detail_col, image_col = st.columns([2, 1])

            with detail_col:
                st.write("**Parlour Name:**", parlour["name"])
                st.write("**Address:**", parlour["address"])
                st.write("**City:**", parlour["city"])
                st.write("**Contact:**", parlour["phone"] or "Not provided")
                st.write("**Description:**", parlour["description"] or "Not provided")

                if (
                    parlour["status"] == "approved"
                    and parlour["is_verified"] == 1
                ):
                    st.success("Parlour approved by Admin.")
                else:
                    st.warning(
                        "Your parlour is awaiting admin approval. "
                        "You can still manage its profile and services."
                    )

            with image_col:
                if parlour["image_path"]:
                    display_image(
                        parlour["image_path"],
                        caption=parlour["name"]
                    )
                else:
                    st.info("No parlour photo uploaded yet.")

            # ------------------------------------------
            # PARLOUR PHOTO UPLOAD
            # ------------------------------------------

            st.divider()
            st.subheader("📸 Upload / Update Parlour Photo")

            parlour_photo = st.file_uploader(
                "Choose a parlour image (JPG, PNG or WEBP; max 5 MB)",
                type=["jpg", "jpeg", "png", "webp"],
                key="owner_parlour_photo"
            )

            if st.button("Save Parlour Photo", key="save_parlour_photo"):
                if parlour_photo is None:
                    st.warning("Please choose an image first.")
                else:
                    image_path, message = save_image(
                        parlour_photo,
                        "parlour"
                    )

                    if image_path:
                        conn = get_connection()
                        try:
                            conn.execute("""
                                UPDATE parlours
                                SET image_path = ?
                                WHERE id = ? AND owner_id = ?
                            """, (image_path, parlour["id"], owner_id))
                            conn.commit()
                            st.success(message)
                            st.rerun()
                        except sqlite3.Error as error:
                            conn.rollback()
                            st.error(f"Could not save parlour image: {error}")
                        finally:
                            conn.close()
                    else:
                        st.error(message)

            # ------------------------------------------
        with st.container(border=True):
            # SERVICE IMAGE UPLOAD
            # ------------------------------------------

            st.divider()
            st.subheader("💇 Upload / Update Service Photos")

            conn = get_connection()
            try:
                services = conn.execute("""
                    SELECT id, service_name, category, price,
                           duration, image_path
                    FROM services
                    WHERE parlour_id = ?
                    ORDER BY service_name
                """, (parlour["id"],)).fetchall()
            finally:
                conn.close()

            if services:
                service_options = {
                    f"{service['service_name']} (ID: {service['id']})": service["id"]
                    for service in services
                }

                selected_label = st.selectbox(
                    "Select a service",
                    list(service_options.keys())
                )
                selected_service_id = service_options[selected_label]

                selected_service = next(
                    service for service in services
                    if service["id"] == selected_service_id
                )

                if selected_service["image_path"]:
                    display_image(
                        selected_service["image_path"],
                        caption=selected_service["service_name"]
                    )

                service_photo = st.file_uploader(
                    "Choose service image (JPG, PNG or WEBP; max 5 MB)",
                    type=["jpg", "jpeg", "png", "webp"],
                    key=f"service_photo_{selected_service_id}"
                )

                if st.button(
                    "Save Service Photo",
                    key=f"save_service_photo_{selected_service_id}"
                ):
                    if service_photo is None:
                        st.warning("Please choose an image first.")
                    else:
                        image_path, message = save_image(
                            service_photo,
                            "service"
                        )

                        if image_path:
                            conn = get_connection()
                            try:
                                conn.execute("""
                                    UPDATE services
                                    SET image_path = ?
                                    WHERE id = ?
                                      AND parlour_id = ?
                                """, (
                                    image_path,
                                    selected_service_id,
                                    parlour["id"]
                                ))
                                conn.commit()
                                st.success(message)
                                st.rerun()
                            except sqlite3.Error as error:
                                conn.rollback()
                                st.error(f"Could not save service image: {error}")
                            finally:
                                conn.close()
                        else:
                            st.error(message)

            else:
                st.info(
                    "No services found. Add services from your Manage Services page first."
                )


            # ------------------------------------------
        with st.expander("📊 Monthly Business Report", expanded=False):
            # MONTHLY BUSINESS REPORT + EXCEL DOWNLOAD
            # ------------------------------------------

            st.divider()
            st.subheader("📊 Monthly Business Report")
            st.caption(
                "Review booking activity and confirmed booking value for your parlour."
            )

            report_col1, report_col2 = st.columns(2)
            with report_col1:
                report_month = st.selectbox(
                    "Report month",
                    options=list(range(1, 13)),
                    index=date.today().month - 1,
                    format_func=lambda month: date(2000, month, 1).strftime("%B"),
                    key="owner_report_month"
                )
            with report_col2:
                current_year = date.today().year
                report_year = st.selectbox(
                    "Report year",
                    options=list(range(current_year - 5, current_year + 1)),
                    index=5,
                    key="owner_report_year"
                )

            month_key = f"{report_year:04d}-{report_month:02d}"

            report_conn = get_connection()
            try:
                report_rows = report_conn.execute("""
                    SELECT
                        b.id AS booking_id,
                        b.booking_date,
                        b.booking_time,
                        LOWER(COALESCE(b.status, 'unknown')) AS status,
                        s.service_name,
                        s.category,
                        s.price,
                        s.duration,
                        u.name AS customer_name,
                        u.email AS customer_email
                    FROM bookings b
                    JOIN parlours p ON p.id = b.parlour_id
                    JOIN services s ON s.id = b.service_id
                    LEFT JOIN users u ON u.id = b.customer_id
                    WHERE p.owner_id = ?
                      AND substr(b.booking_date, 1, 7) = ?
                    ORDER BY b.booking_date, b.booking_time, b.id
                """, (owner_id, month_key)).fetchall()
            except sqlite3.Error as error:
                report_rows = []
                st.error(f"Could not load monthly report: {error}")
            finally:
                report_conn.close()

            report_data = [dict(row) for row in report_rows]
            report_df = pd.DataFrame(report_data)

            if report_df.empty:
                st.info("No bookings found for the selected month.")
                st.metric("Total bookings", 0)
                st.metric("Confirmed booking value", "₹0")
            else:
                report_df["price"] = pd.to_numeric(
                    report_df["price"], errors="coerce"
                ).fillna(0)

                total_bookings = len(report_df)
                pending_bookings = int((report_df["status"] == "pending").sum())
                confirmed_bookings = int((report_df["status"] == "confirmed").sum())
                rejected_bookings = int((report_df["status"] == "rejected").sum())
                cancelled_bookings = int((report_df["status"] == "cancelled").sum())

                # Booking records currently store status but not payment receipts.
                # Therefore this is the value of confirmed bookings, not verified cash received.
                confirmed_value = float(
                    report_df.loc[
                        report_df["status"] == "confirmed", "price"
                    ].sum()
                )

                metric_cols = st.columns(5)
                metric_cols[0].metric("Total bookings", total_bookings)
                metric_cols[1].metric("Pending", pending_bookings)
                metric_cols[2].metric("Confirmed", confirmed_bookings)
                metric_cols[3].metric("Rejected / Cancelled",
                                      rejected_bookings + cancelled_bookings)
                metric_cols[4].metric("Confirmed booking value",
                                      f"₹{confirmed_value:,.2f}")

                st.caption(
                    "Note: Confirmed booking value is calculated from the service "
                    "price currently stored in the database. It is not a payment "
                    "or cash-received record."
                )

                st.markdown("**Booking status breakdown**")
                status_summary = (
                    report_df["status"]
                    .value_counts()
                    .rename_axis("Status")
                    .reset_index(name="Bookings")
                )
                st.bar_chart(status_summary.set_index("Status"))

                st.markdown("**Most booked services**")
                service_summary = (
                    report_df.groupby("service_name", as_index=False)
                    .agg(
                        Bookings=("booking_id", "count"),
                        Confirmed=("status", lambda values: int((values == "confirmed").sum())),
                        Listed_Value=("price", "sum")
                    )
                    .sort_values("Bookings", ascending=False)
                )
                st.dataframe(service_summary, use_container_width=True, hide_index=True)

                export_df = report_df.rename(columns={
                    "booking_id": "Booking ID",
                    "booking_date": "Booking Date",
                    "booking_time": "Booking Time",
                    "status": "Status",
                    "service_name": "Service",
                    "category": "Category",
                    "price": "Service Price (INR)",
                    "duration": "Duration (minutes)",
                    "customer_name": "Customer",
                    "customer_email": "Customer Email"
                })

                excel_buffer = BytesIO()
                with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                    export_df.to_excel(
                        writer, sheet_name="Booking Details", index=False
                    )
                    service_summary.to_excel(
                        writer, sheet_name="Service Summary", index=False
                    )
                    pd.DataFrame([{
                        "Month": date(report_year, report_month, 1).strftime("%B %Y"),
                        "Total Bookings": total_bookings,
                        "Pending": pending_bookings,
                        "Confirmed": confirmed_bookings,
                        "Rejected": rejected_bookings,
                        "Cancelled": cancelled_bookings,
                        "Confirmed Booking Value (INR)": confirmed_value
                    }]).to_excel(
                        writer, sheet_name="Monthly Summary", index=False
                    )

                st.download_button(
                    label="📥 Download Monthly Report (Excel)",
                    data=excel_buffer.getvalue(),
                    file_name=f"GlamBook_Report_{month_key}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

        st.divider()
        st.info(
            "Use the Manage Services page in the sidebar to add or update "
            "your beauty services."
        )

    # ----------------------------------------------
    # LOGOUT
    # ----------------------------------------------

    st.divider()

    if st.button("Logout", key="owner_logout"):
        for key in (
            "user", "logged_in", "customer_id", "owner_id",
            "owner_name", "admin_id", "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")


# ==================================================
# FOOTER
# ==================================================

st.divider()
st.caption("GlamBook | Parlour Owner Portal")

# Shared floating chatbot
render_floating_chatbot()