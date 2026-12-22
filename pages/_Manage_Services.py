import streamlit as st
from database import get_connection

st.set_page_config(page_title="GlamBook - Manage Services", page_icon="💅", layout="wide")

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

    user = {
        "id": verified_owner["id"],
        "name": verified_owner["name"],
        "email": verified_owner["email"],
        "role": "owner"
    }
    st.session_state["user"] = user
    st.session_state["owner_id"] = owner_id
    st.session_state["owner_name"] = user["name"]
    st.session_state["logged_in"] = True

except (TypeError, ValueError):
    st.error("Owner session is invalid. Please login again.")
    st.stop()

with st.sidebar:
    st.markdown("## GlamBook")
    st.caption(f"Owner Menu · {user['name']}")
    st.page_link("pages/_Owner_panel.py", label="Owner Dashboard", icon="🏬")
    st.page_link("pages/_Manage_Services.py", label="Manage Services", icon="💅")
    st.page_link("pages/_Owner_Bookings.py", label="Owner Bookings", icon="📋")
    st.divider()
    if st.button("Logout", key="manage_services_logout", use_container_width=True):
        for key in (
            "user", "logged_in", "customer_id", "owner_id",
            "owner_name", "admin_id", "selected_parlour_id"
        ):
            st.session_state.pop(key, None)
        st.switch_page("app.py")

st.title("Manage Your Services")

with get_connection() as conn:
    parlours = conn.execute("SELECT id,name,status FROM parlours WHERE owner_id=?",
                            (owner_id,)).fetchall()
if not parlours:
    st.info("Register a parlour first from Owner Panel.")
    st.stop()

pmap = {p["id"]: p for p in parlours}
pid = st.selectbox("Select your parlour", list(pmap), format_func=lambda x: pmap[x]["name"])
if pmap[pid]["status"] != "approved":
    st.warning("Your parlour is awaiting admin approval. You can add services now; customers will see them after approval.")

with st.form("add_service"):
    service_name = st.text_input("Service name")
    category = st.selectbox("Category", ["Hair", "Skin", "Facial", "Waxing", "Threading", "Makeup", "Nail care", "Spa", "Other"])
    price = st.number_input("Price (₹)", min_value=0.0, step=50.0)
    duration = st.number_input("Duration (minutes)", min_value=5, max_value=600, value=30, step=5)
    description = st.text_area("Service description")
    add = st.form_submit_button("Add service", type="primary")
if add:
    if not service_name.strip() or price <= 0:
        st.error("Enter a service name and a price greater than zero.")
    else:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO services(parlour_id,service_name,category,price,duration,description,is_available)
                VALUES(?,?,?,?,?,?,1)
            """, (pid, service_name.strip(), category, price, int(duration), description.strip()))
            conn.commit()
        st.success("Service added.")
        st.rerun()

st.divider()
st.subheader("Existing services")
with get_connection() as conn:
    services = conn.execute("SELECT * FROM services WHERE parlour_id=? ORDER BY service_name", (pid,)).fetchall()
if not services:
    st.info("No services added yet.")
for service in services:
    with st.container(border=True):
        c1, c2, c3 = st.columns([3,1,1])
        c1.write(f"**{service['service_name']}** ({service['category'] or 'Other'})")
        c1.write(f"₹{service['price']:g} · {service['duration']} minutes")
        c2.write("Available" if service["is_available"] else "Hidden")
        if service["is_available"]:
            if c3.button("Disable", key=f"disable_{service['id']}"):
                with get_connection() as conn:
                    conn.execute("UPDATE services SET is_available=0 WHERE id=? AND parlour_id=?", (service["id"], pid))
                    conn.commit()
                st.rerun()
        else:
            if c3.button("Enable", key=f"enable_{service['id']}"):
                with get_connection() as conn:
                    conn.execute("UPDATE services SET is_available=1 WHERE id=? AND parlour_id=?", (service["id"], pid))
                    conn.commit()
                st.rerun()