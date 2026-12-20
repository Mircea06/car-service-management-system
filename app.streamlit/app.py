import hmac
import streamlit as st
from db import run_query
from views import analytics, billing, clients_fleet, inventory, mechanics_services, orders_work


st.set_page_config(
    page_title="Car Service Manager",
    page_icon="🔧",
    layout="wide",
)


def check_credentials(username: str, password: str) -> bool:
    """Validate credentials against secrets.toml using constant-time comparison."""
    auth_cfg = st.secrets["auth"]
    valid_user = hmac.compare_digest(username.strip(), auth_cfg["username"])
    valid_pass = hmac.compare_digest(password, auth_cfg["password"])
    return valid_user and valid_pass


def render_login():
    _, col, _ = st.columns([1, 1.4, 1])
    with col:
        st.title("🔧 Car Service Manager")
        st.caption("Sign in to the automotive workshop management system")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)

            if submitted:
                if check_credentials(username, password):
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = username.strip()
                    st.rerun()
                else:
                    st.error("Invalid username or password.")


def render_dashboard():
    st.title("📊 Workshop Dashboard")

    clients_cnt = run_query("SELECT COUNT(*) AS cnt FROM clients;")["cnt"].iloc[0]
    vehicles_cnt = run_query("SELECT COUNT(*) AS cnt FROM vehicles;")["cnt"].iloc[0]
    active_orders_cnt = run_query(
        "SELECT COUNT(*) AS cnt FROM orders WHERE status IN ('In Progress', 'Waiting for Parts');"
    )["cnt"].iloc[0]
    low_stock_cnt = run_query(
        "SELECT COUNT(*) AS cnt FROM vehicle_parts WHERE current_stock <= minimum_stock;"
    )["cnt"].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered Clients", int(clients_cnt))
    c2.metric("Fleet Vehicles", int(vehicles_cnt))
    c3.metric("Active Work Orders", int(active_orders_cnt))
    c4.metric("Low-Stock Parts", int(low_stock_cnt))

    st.divider()
    st.subheader("Recent Work Orders")

    recent_orders = run_query(
        """
        SELECT
            v.license_plate_number AS "License Plate",
            v.brand || ' ' || v.model AS "Vehicle",
            c.first_name || ' ' || c.surname AS "Client",
            o.checkin_date AS "Check-in Date",
            o.status AS "Status"
        FROM orders o
        JOIN vehicles v ON o.vehicle_id = v.vehicle_id
        JOIN clients c ON v.client_id = c.client_id
        ORDER BY o.checkin_date DESC
        LIMIT 8;
        """
    )
    st.dataframe(recent_orders, use_container_width=True, hide_index=True)


def main():
    if not st.session_state.get("authenticated", False):
        render_login()
        return

    with st.sidebar:
        st.title("🔧 Car Service")
        st.caption(f"Signed in as: **{st.session_state.get('username', 'admin')}**")
        st.divider()

        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Clients & Fleet",
                "Orders & Repairs",
                "Mechanics & Services",
                "Inventory & Parts",
                "Invoices & Billing",
                "Analytics & Reports",
            ],
        )

        st.divider()
        if st.button("Sign Out", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state.pop("username", None)
            st.rerun()

    if page == "Dashboard":
        render_dashboard()
    elif page == "Clients & Fleet":
        clients_fleet.render()
    elif page == "Orders & Repairs":
        orders_work.render()
    elif page == "Mechanics & Services":
        mechanics_services.render()
    elif page == "Inventory & Parts":
        inventory.render()
    elif page == "Invoices & Billing":
        billing.render()
    elif page == "Analytics & Reports":
        analytics.render()


if __name__ == "__main__":
    main()