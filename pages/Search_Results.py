import streamlit as st
from database import get_connection
from chatbot_widget import render_floating_chatbot

st.set_page_config(
    page_title="GlamBook - Search Results",
    page_icon="🔎",
    layout="wide"
)

st.markdown("""
<style>
section[data-testid="stSidebarNav"], [data-testid="stSidebarNav"] {
    display: none !important;
}
.stApp { background-color: #fff8fa; }
.stApp, .stApp p, .stApp label, .stApp span { color: #35232b; }
h1, h2, h3 { color: #a31550 !important; }
div[data-testid="stSidebar"] { background: #fff0f5 !important; }
.result-title { color: #c2185b; font-size: 34px; font-weight: 700; }
.service-card {
    background: white; padding: 16px; border-radius: 14px;
    border: 1px solid #f4dce5; margin-bottom: 12px;
}
</style>
""", unsafe_allow_html=True)

# CUSTOMER LOGIN AND ROLE VERIFICATION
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
            "SELECT id, name, email, role FROM users WHERE id = ?",
            (customer_id,)
        ).fetchone()

    if not db_user or str(db_user["role"]).lower() != "customer":
        for key in ("user", "logged_in", "customer_id", "owner_id", "owner_name", "admin_id"):
            st.session_state.pop(key, None)
        st.error("Access denied. This page is only for customer accounts.")
        if st.button("Return to Login"):
            st.switch_page("app.py")
        st.stop()

    user = {
        "id": db_user["id"], "name": db_user["name"],
        "email": db_user["email"], "role": "customer"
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

# CUSTOMER SIDEBAR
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
    if st.button("Logout", key="search_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id", "owner_id",
            "owner_name", "admin_id", "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")

# HEADER
back_col, title_col = st.columns([1, 4])
with back_col:
    if st.button("← Customer Dashboard", use_container_width=True):
        st.switch_page("pages/_Customer_Panel.py")
with title_col:
    st.markdown('<div class="result-title">Find Your Beauty Service</div>', unsafe_allow_html=True)

st.caption("Search by parlour name or service and filter by area.")
st.divider()

# DYNAMIC AREA OPTIONS
try:
    with get_connection() as conn:
        area_rows = conn.execute("""
            SELECT DISTINCT TRIM(city) AS city
            FROM parlours
            WHERE is_verified = 1
              AND LOWER(COALESCE(status, '')) = 'approved'
              AND TRIM(COALESCE(city, '')) <> ''
            ORDER BY city COLLATE NOCASE
        """).fetchall()
    available_areas = ["All Areas"] + [row["city"] for row in area_rows]
except Exception as error:
    available_areas = ["All Areas"]
    st.error(f"Could not load area filters: {error}")

legacy_service = str(st.session_state.get("glambook_search_service", "")).strip()
legacy_city = str(st.session_state.get("glambook_search_city", "")).strip()
saved_query = str(st.session_state.get("glambook_search_query", "") or legacy_service).strip()
saved_area = str(st.session_state.get("glambook_search_area", "") or legacy_city).strip()
if saved_area not in available_areas:
    saved_area = "All Areas"
area_index = available_areas.index(saved_area)

with st.form("search_results_filter_form"):
    search_text = st.text_input(
        "Search parlour or service",
        value=saved_query,
        placeholder="Example: Lakme, Facial, Haircut, Bridal Makeup"
    )
    selected_area = st.selectbox("Filter by Area / City", available_areas, index=area_index)
    c1, c2 = st.columns(2)
    with c1:
        apply_search = st.form_submit_button("🔍 Search", type="primary", use_container_width=True)
    with c2:
        clear_filters = st.form_submit_button("Clear Filters", use_container_width=True)

if apply_search:
    st.session_state["glambook_search_query"] = search_text.strip()
    st.session_state["glambook_search_area"] = "" if selected_area == "All Areas" else selected_area
    st.session_state["glambook_search_city"] = ""
    st.session_state["glambook_search_service"] = ""
    st.rerun()

if clear_filters:
    st.session_state["glambook_search_query"] = ""
    st.session_state["glambook_search_area"] = ""
    st.session_state["glambook_search_city"] = ""
    st.session_state["glambook_search_service"] = ""
    st.rerun()

search_term = str(st.session_state.get("glambook_search_query", "") or legacy_service).strip()
area = str(st.session_state.get("glambook_search_area", "") or legacy_city).strip()

if search_term or area:
    active = []
    if search_term:
        active.append(f"Search: **{search_term}**")
    if area:
        active.append(f"Area: **{area}**")
    st.markdown(" | ".join(active))
else:
    st.info("Showing all approved parlours. Use search or area filter to narrow results.")

# QUERY AND RESULTS
try:
    with get_connection() as conn:
        query = """
            SELECT DISTINCT p.id, p.name, p.address, p.city, p.phone,
                   p.description, u.name AS owner_name
            FROM parlours p
            JOIN users u ON p.owner_id = u.id
            WHERE LOWER(COALESCE(p.status, '')) = 'approved'
              AND p.is_verified = 1
        """
        params = []

        if area:
            query += " AND LOWER(TRIM(COALESCE(p.city, ''))) = LOWER(TRIM(?))"
            params.append(area)

        if search_term:
            pattern = f"%{search_term}%"
            query += """
                AND (
                    LOWER(COALESCE(p.name, '')) LIKE LOWER(?)
                    OR LOWER(COALESCE(p.description, '')) LIKE LOWER(?)
                    OR EXISTS (
                        SELECT 1 FROM services s
                        WHERE s.parlour_id = p.id
                          AND COALESCE(s.is_available, 0) = 1
                          AND (
                              LOWER(COALESCE(s.service_name, '')) LIKE LOWER(?)
                              OR LOWER(COALESCE(s.category, '')) LIKE LOWER(?)
                          )
                    )
                )
            """
            params.extend([pattern, pattern, pattern, pattern])

        query += " ORDER BY p.name COLLATE NOCASE"
        parlours = conn.execute(query, params).fetchall()

        if not parlours:
            st.warning("No matching approved parlours found. Try another parlour name, service or area.")
            if st.button("Back to Customer Dashboard", type="primary"):
                st.switch_page("pages/_Customer_Panel.py")
        else:
            st.success(f"{len(parlours)} parlour(s) found.")
            for parlour in parlours:
                parlour_id = parlour["id"]
                with st.container(border=True):
                    st.subheader(parlour["name"])
                    st.write("Location:", f"{parlour['address']}, {parlour['city']}")
                    st.write("Owner:", parlour["owner_name"])
                    if parlour["phone"]:
                        st.write("Contact:", parlour["phone"])
                    if parlour["description"]:
                        st.write(parlour["description"])

                    st.markdown("**Available Services**")
                    if search_term:
                        service_rows = conn.execute("""
                            SELECT service_name, category, price, duration
                            FROM services
                            WHERE parlour_id = ?
                              AND COALESCE(is_available, 0) = 1
                              AND (
                                  LOWER(COALESCE(service_name, '')) LIKE LOWER(?)
                                  OR LOWER(COALESCE(category, '')) LIKE LOWER(?)
                              )
                            ORDER BY service_name COLLATE NOCASE
                        """, (parlour_id, f"%{search_term}%", f"%{search_term}%")).fetchall()

                        if not service_rows:
                            service_rows = conn.execute("""
                                SELECT service_name, category, price, duration
                                FROM services
                                WHERE parlour_id = ?
                                  AND COALESCE(is_available, 0) = 1
                                ORDER BY service_name COLLATE NOCASE
                            """, (parlour_id,)).fetchall()
                    else:
                        service_rows = conn.execute("""
                            SELECT service_name, category, price, duration
                            FROM services
                            WHERE parlour_id = ?
                              AND COALESCE(is_available, 0) = 1
                            ORDER BY service_name COLLATE NOCASE
                        """, (parlour_id,)).fetchall()

                    if service_rows:
                        service_cols = st.columns(3)
                        for i, item in enumerate(service_rows):
                            with service_cols[i % 3]:
                                price = float(item["price"] or 0)
                                st.markdown(f"""
                                <div class="service-card">
                                    <b>{item['service_name']}</b>
                                    <p>{item['category'] or 'Beauty Service'}</p>
                                    <h3 style="color:#c2185b">₹{price:g}</h3>
                                    <small>{item['duration']} minutes</small>
                                </div>
                                """, unsafe_allow_html=True)
                    else:
                        st.info("No available services listed for this parlour.")

                    if st.button(
                        "Book Now", key=f"search_book_now_{parlour_id}",
                        type="primary", use_container_width=True
                    ):
                        st.session_state["selected_parlour_id"] = parlour_id
                        st.switch_page("pages/_Book_Appointment.py")

except Exception as error:
    st.error("Could not load search results. Please check the database connection and try again.")
    print(f"GlamBook search results error: {error}")

st.divider()
st.caption("GlamBook | Your Beauty Booking Partner")
render_floating_chatbot()