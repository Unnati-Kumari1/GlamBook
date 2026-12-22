import os
import streamlit as st
from database import get_connection
from chatbot_widget import render_floating_chatbot


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="GlamBook | Your Beauty Destination",
    page_icon="💗",
    layout="wide"
)


# ==================================================
# CUSTOMER SESSION RECOVERY AND SECURITY
# ==================================================

user = st.session_state.get("user")
customer_id = st.session_state.get("customer_id")

if isinstance(user, dict) and str(user.get("role", "")).lower() == "customer":
    customer_id = user.get("id")
    st.session_state["customer_id"] = customer_id
else:
    user = None

if not customer_id:
    st.warning("Please login from the GlamBook Home page first.")
    if st.button("Go to Login", type="primary"):
        st.switch_page("app.py")
    st.stop()

try:
    with get_connection() as conn:
        db_user = conn.execute(
            """
            SELECT id, name, email, role
            FROM users
            WHERE id = ?
            """,
            (int(customer_id),)
        ).fetchone()

    if not db_user or str(db_user["role"]).lower() != "customer":
        st.error("This page is only available to customer accounts.")
        for key in ("user", "logged_in", "customer_id"):
            st.session_state.pop(key, None)
        if st.button("Go to Login"):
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


# ==================================================
# PREMIUM BURGUNDY / BLUSH DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background: #fff8fa !important;
}
[data-testid="stSidebar"] {
    background: #fff0f5 !important;
}
section[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] {
    display: none !important;
}
h1, h2, h3 {
    color: #70213A !important;
}
div[data-testid="stMetricValue"] {
    color: #70213A !important;
}
.glambook-brand {
    color: #70213A;
    font-size: 30px;
    font-weight: 850;
    letter-spacing: -1px;
    padding: 2px 0 0 0;
}
.glambook-tagline {
    color: #8c6673;
    font-size: 12px;
    margin-top: -7px;
}
.hero-panel {
    background: linear-gradient(120deg, #70213A 0%, #8E3454 58%, #A64D6D 100%);
    border-radius: 22px;
    padding: 28px 30px;
    color: white;
    margin: 12px 0 20px 0;
    box-shadow: 0 10px 26px rgba(112, 33, 58, 0.16);
}
.hero-panel h1 {
    color: white !important;
    font-size: 32px;
    line-height: 1.2;
    margin: 0 0 8px 0;
}
.hero-panel p {
    color: #fff0f4 !important;
    margin: 0;
    font-size: 15px;
}
.section-heading {
    color: #70213A;
    font-size: 22px;
    font-weight: 800;
    margin: 12px 0 2px 0;
}
.section-subtitle {
    color: #8c7780;
    font-size: 13px;
    margin-bottom: 12px;
}
.category-fallback {
    background: linear-gradient(145deg, #f8dfe8, #f2cbd9);
    border: 1px solid #efd0dc;
    border-radius: 15px;
    padding: 24px 8px;
    text-align: center;
    font-size: 38px;
}
div.stButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"] {
    background: #70213A !important;
    border-color: #70213A !important;
    color: white !important;
}
div.stButton > button {
    border-radius: 11px !important;
}
div[data-testid="stForm"] {
    background: white;
    border: 1px solid #f0dce4;
    border-radius: 16px;
    padding: 14px 16px 8px 16px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #f0dce4;
    padding: 14px;
    border-radius: 14px;
}
div[data-testid="stImage"] img {
    border-radius: 13px;
}
.small-muted {
    color: #8c7780;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:
    st.markdown(
        '<div class="glambook-brand">GlamBook ✨</div>'
        '<div class="glambook-tagline">Your Beauty, Your Style</div>',
        unsafe_allow_html=True
    )
    st.divider()
    st.caption(f"Signed in as {user['name']}")
    st.page_link("app.py", label="Home", icon="🏠")
    st.page_link("pages/_Customer_Panel.py", label="Customer Dashboard", icon="💗")
    st.page_link("pages/Search_Results.py", label="Search Parlours", icon="🔍")
    st.page_link("pages/_Book_Appointment.py", label="Book Appointment", icon="📅")
    st.page_link("pages/_My_Bookings.py", label="My Bookings", icon="🧾")
    st.page_link("pages/_Glambook_Chatbot.py", label="Beauty Assistant", icon="💬")
    st.divider()
    if st.button("🚪 Logout", key="customer_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id", "owner_id",
            "owner_name", "admin_id", "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")


# ==================================================
# LOAD CUSTOMER DASHBOARD DATA
# ==================================================

try:
    with get_connection() as conn:
        total_bookings = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE customer_id = ?",
            (user["id"],)
        ).fetchone()[0]

        upcoming_bookings = conn.execute(
            """
            SELECT COUNT(*)
            FROM bookings
            WHERE customer_id = ?
              AND booking_date >= date('now')
              AND LOWER(status) IN ('pending', 'confirmed')
            """,
            (user["id"],)
        ).fetchone()[0]

        area_rows = conn.execute("""
            SELECT DISTINCT TRIM(city) AS city
            FROM parlours
            WHERE is_verified = 1
              AND LOWER(COALESCE(status, '')) = 'approved'
              AND TRIM(COALESCE(city, '')) <> ''
            ORDER BY city COLLATE NOCASE
        """).fetchall()

        recommended_parlours = conn.execute("""
            SELECT
                p.id, p.name, p.address, p.city, p.description,
                p.image_path,
                COUNT(DISTINCT s.id) AS service_count
            FROM parlours p
            LEFT JOIN services s
                ON s.parlour_id = p.id
               AND COALESCE(s.is_available, 0) = 1
            WHERE p.is_verified = 1
              AND LOWER(COALESCE(p.status, '')) = 'approved'
            GROUP BY p.id, p.name, p.address, p.city, p.description, p.image_path
            ORDER BY service_count DESC, p.name COLLATE NOCASE
            LIMIT 4
        """).fetchall()

        service_rows = conn.execute("""
            SELECT service_name, category, image_path
            FROM services
            WHERE COALESCE(is_available, 0) = 1
            ORDER BY service_name COLLATE NOCASE
        """).fetchall()

except Exception as error:
    st.error("Could not load the customer dashboard. Please check the database.")
    print(f"GlamBook customer dashboard error: {error}")
    st.stop()

available_areas = ["All Areas"] + [row["city"] for row in area_rows]


# ==================================================
# TOP BRAND BAR
# ==================================================

brand_col, account_col = st.columns([5, 1])

with brand_col:
    st.markdown(
        '<div class="glambook-brand">GlamBook ✨</div>'
        '<div class="glambook-tagline">Your Beauty, Your Style, Your Choice</div>',
        unsafe_allow_html=True
    )

with account_col:
    st.write("")
    st.write(f"👋 {user['name'].split()[0]}")


# ==================================================
# HERO + SEARCH
# ==================================================

st.markdown(f"""
<div class="hero-panel">
    <h1>Find your beauty moment, {user['name'].split()[0]}.</h1>
    <p>Discover trusted parlours, explore beauty services and book your next appointment.</p>
</div>
""", unsafe_allow_html=True)

saved_query = str(st.session_state.get("glambook_search_query", "")).strip()
saved_area = str(st.session_state.get("glambook_search_area", "")).strip()
if saved_area not in available_areas:
    saved_area = "All Areas"
area_index = available_areas.index(saved_area)

with st.form("customer_parlour_search_form"):
    st.markdown("**Where would you like to glow today?**")
    search_text = st.text_input(
        "Search",
        value=saved_query,
        placeholder="Try parlour name, Nail Art, Facial, Hair Spa..."
    )
    selected_area = st.selectbox(
        "Choose your area",
        available_areas,
        index=area_index
    )
    search_col, clear_col = st.columns([3, 1])
    with search_col:
        search_submitted = st.form_submit_button(
            "🔍  Search Beauty Services",
            type="primary",
            use_container_width=True
        )
    with clear_col:
        clear_search = st.form_submit_button(
            "Clear",
            use_container_width=True
        )

if search_submitted:
    st.session_state["glambook_search_query"] = search_text.strip()
    st.session_state["glambook_search_area"] = (
        "" if selected_area == "All Areas" else selected_area
    )
    st.session_state["glambook_search_city"] = ""
    st.session_state["glambook_search_service"] = ""
    st.switch_page("pages/Search_Results.py")

if clear_search:
    st.session_state["glambook_search_query"] = ""
    st.session_state["glambook_search_area"] = ""
    st.session_state["glambook_search_city"] = ""
    st.session_state["glambook_search_service"] = ""
    st.rerun()


# ==================================================
# QUICK BOOKING OVERVIEW
# ==================================================

st.markdown('<div class="section-heading">Your GlamBook</div>', unsafe_allow_html=True)
metric1, metric2, metric3 = st.columns(3)
metric1.metric("Total Bookings", total_bookings)
metric2.metric("Upcoming Appointments", upcoming_bookings)
metric3.metric("Available Parlours", len(recommended_parlours) if recommended_parlours else 0)


# ==================================================
# EXPLORE BEAUTY CATEGORIES
# ==================================================

st.markdown('<div class="section-heading">Explore Beauty Categories</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-subtitle">A little inspiration for your next self-care day.</div>',
    unsafe_allow_html=True
)

category_definitions = [
    ("Nail Art", "💅", ("nail", "manicure", "pedicure")),
    ("Facial & Skin", "🧖", ("facial", "skin", "cleanup")),
    ("Hair Care", "💇", ("hair", "spa", "smoothening")),
    ("Makeup", "💄", ("makeup", "bridal", "party")),
    ("Waxing", "✨", ("wax",)),
    ("Massage & Spa", "🌸", ("massage", "spa", "body"))
]

category_columns = st.columns(3)
for index, (category_name, emoji, keywords) in enumerate(category_definitions):
    matched_image = None
    for service_item in service_rows:
        service_text = (
            str(service_item["service_name"] or "").lower()
            + " "
            + str(service_item["category"] or "").lower()
        )
        if any(word in service_text for word in keywords):
            image_candidate = service_item["image_path"]
            if image_candidate and os.path.exists(str(image_candidate)):
                matched_image = str(image_candidate)
                break

    with category_columns[index % 3]:
        with st.container(border=True):
            if matched_image:
                st.image(matched_image, use_container_width=True)
            else:
                st.markdown(
                    f'<div class="category-fallback">{emoji}</div>',
                    unsafe_allow_html=True
                )
            st.markdown(f"**{category_name}**")
            if st.button(
                "Explore",
                key=f"explore_category_{index}",
                use_container_width=True
            ):
                st.session_state["glambook_search_query"] = category_name
                st.session_state["glambook_search_area"] = ""
                st.session_state["glambook_search_city"] = ""
                st.session_state["glambook_search_service"] = category_name
                st.switch_page("pages/Search_Results.py")


# ==================================================
# RECOMMENDED PARLOURS
# ==================================================

st.markdown('<div class="section-heading">Recommended Parlours</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-subtitle">Explore approved parlours available on GlamBook.</div>',
    unsafe_allow_html=True
)

if recommended_parlours:
    rec_columns = st.columns(2)
    for index, parlour in enumerate(recommended_parlours):
        with rec_columns[index % 2]:
            with st.container(border=True):
                image_path = parlour["image_path"]
                if image_path and os.path.exists(str(image_path)):
                    st.image(str(image_path), use_container_width=True)
                else:
                    st.markdown(
                        '<div class="category-fallback">💇‍♀️</div>',
                        unsafe_allow_html=True
                    )

                st.markdown(f"**{parlour['name']}**")
                st.caption(f"📍 {parlour['city']} · {parlour['service_count']} available services")
                if parlour["address"]:
                    st.caption(str(parlour["address"]))

                if st.button(
                    "View Services",
                    key=f"recommended_parlour_{parlour['id']}",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state["glambook_search_query"] = parlour["name"]
                    st.session_state["glambook_search_area"] = parlour["city"] or ""
                    st.session_state["glambook_search_city"] = ""
                    st.session_state["glambook_search_service"] = ""
                    st.switch_page("pages/Search_Results.py")
else:
    st.info("New approved parlours will appear here as they join GlamBook.")


# ==================================================
# QUICK ACTIONS
# ==================================================

st.markdown('<div class="section-heading">Your Beauty, One Tap Away</div>', unsafe_allow_html=True)
action1, action2, action3 = st.columns(3)

with action1:
    if st.button("📅 Book Appointment", use_container_width=True):
        st.switch_page("pages/_Book_Appointment.py")

with action2:
    if st.button("🧾 My Bookings", use_container_width=True):
        st.switch_page("pages/_My_Bookings.py")

with action3:
    if st.button("💬 Beauty Assistant", use_container_width=True):
        st.switch_page("pages/_Glambook_Chatbot.py")


# ==================================================
# FOOTER + SHARED FLOATING CHATBOT
# ==================================================

st.divider()
st.caption("GlamBook | Your Beauty, Your Style, Your Choice.")

render_floating_chatbot()