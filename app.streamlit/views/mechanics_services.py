from datetime import date
import psycopg2
import streamlit as st
from db import execute_action, run_query
from queries import SIMPLE_Q5_ACTIVE_MECHANICS_WORK


def _handle_db_error(err: psycopg2.Error, entity: str) -> None:
    """Translate PostgreSQL constraint errors into user-friendly UI messages."""
    if err.pgcode == "23505":
        st.error(f"Duplicate value detected: a {entity} with this unique field already exists.")
    elif err.pgcode == "23503":
        st.error(
            f"Cannot delete this {entity} because it is still referenced by existing work orders "
            "(ON DELETE RESTRICT). For mechanics with history, set Active = False instead."
        )
    elif err.pgcode == "23514":
        st.error(f"Validation failed: one or more fields violate {entity} database constraints.")
    else:
        st.error(f"Database error: {err.pgerror or str(err)}")


def _render_mechanics_tab() -> None:
    st.subheader("Workshop Mechanics")

    mechanics_df = run_query(
        """
        SELECT
            mechanic_id,
            first_name,
            surname,
            specialization,
            phone_number,
            hourly_rate,
            employment_date,
            active
        FROM mechanics
        ORDER BY active DESC, surname ASC, first_name ASC;
        """
    )

    display_df = mechanics_df.drop(columns=["mechanic_id"]).rename(
        columns={
            "first_name": "First Name",
            "surname": "Surname",
            "specialization": "Specialization",
            "phone_number": "Phone Number",
            "hourly_rate": "Hourly Rate ($)",
            "employment_date": "Employment Date",
            "active": "Active",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    col_add, col_edit = st.columns(2)

    # --- INSERT Mechanic ---
    with col_add:
        st.markdown("#### Add New Mechanic")
        with st.form("add_mechanic_form", clear_on_submit=True):
            first_name = st.text_input("First Name *")
            surname = st.text_input("Surname *")
            specialization = st.text_input("Specialization *", placeholder="Engine & Diagnostics")
            phone = st.text_input("Phone Number *", placeholder="+1-555-0299")
            hourly_rate = st.number_input("Hourly Rate ($) *", min_value=0.01, value=75.00, step=5.0)
            emp_date = st.date_input("Employment Date *", value=date.today())
            active = st.checkbox("Active", value=True)

            if st.form_submit_button("Add Mechanic", use_container_width=True):
                if (
                    not first_name.strip()
                    or not surname.strip()
                    or not specialization.strip()
                    or not phone.strip()
                ):
                    st.warning("First Name, Surname, Specialization, and Phone Number are required.")
                else:
                    try:
                        execute_action(
                            """
                            INSERT INTO mechanics (
                                first_name, surname, specialization, phone_number,
                                hourly_rate, employment_date, active
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s);
                            """,
                            (
                                first_name.strip(),
                                surname.strip(),
                                specialization.strip(),
                                phone.strip(),
                                float(hourly_rate),
                                emp_date,
                                active,
                            ),
                        )
                        st.success("Mechanic added successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "mechanic")

    # --- UPDATE / DELETE Mechanic ---
    with col_edit:
        st.markdown("#### Edit or Delete Mechanic")
        if mechanics_df.empty:
            st.info("No mechanics available to edit.")
            return

        mech_options = {
            f"{r['first_name']} {r['surname']} — {r['specialization']} ({'Active' if r['active'] else 'Inactive'})": int(
                r["mechanic_id"]
            )
            for _, r in mechanics_df.iterrows()
        }
        selected_label = st.selectbox("Select Mechanic", list(mech_options.keys()), key="edit_mech_select")
        selected_id = mech_options[selected_label]
        m_row = mechanics_df[mechanics_df["mechanic_id"] == selected_id].iloc[0]

        with st.form(f"edit_mechanic_form_{selected_id}"):
            upd_first = st.text_input("First Name *", value=m_row["first_name"])
            upd_surname = st.text_input("Surname *", value=m_row["surname"])
            upd_spec = st.text_input("Specialization *", value=m_row["specialization"])
            upd_phone = st.text_input("Phone Number *", value=m_row["phone_number"])
            upd_rate = st.number_input(
                "Hourly Rate ($) *", min_value=0.01, value=float(m_row["hourly_rate"]), step=5.0
            )
            upd_emp_date = st.date_input("Employment Date *", value=m_row["employment_date"])
            upd_active = st.checkbox("Active", value=bool(m_row["active"]))

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Mechanic", use_container_width=True)

            if update_clicked:
                if (
                    not upd_first.strip()
                    or not upd_surname.strip()
                    or not upd_spec.strip()
                    or not upd_phone.strip()
                ):
                    st.warning("First Name, Surname, Specialization, and Phone Number are required.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE mechanics
                            SET first_name = %s,
                                surname = %s,
                                specialization = %s,
                                phone_number = %s,
                                hourly_rate = %s,
                                employment_date = %s,
                                active = %s
                            WHERE mechanic_id = %s;
                            """,
                            (
                                upd_first.strip(),
                                upd_surname.strip(),
                                upd_spec.strip(),
                                upd_phone.strip(),
                                float(upd_rate),
                                upd_emp_date,
                                upd_active,
                                selected_id,
                            ),
                        )
                        st.success("Mechanic updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "mechanic")

            if delete_clicked:
                try:
                    execute_action("DELETE FROM mechanics WHERE mechanic_id = %s;", (selected_id,))
                    st.success("Mechanic deleted successfully.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "mechanic")


def _render_services_tab() -> None:
    st.subheader("Service Catalog")

    services_df = run_query(
        """
        SELECT
            service_id,
            service_name,
            service_category,
            standard_price,
            estimated_duration_hours
        FROM services
        ORDER BY service_category ASC, service_name ASC;
        """
    )

    display_df = services_df.drop(columns=["service_id"]).rename(
        columns={
            "service_name": "Service Name",
            "service_category": "Category",
            "standard_price": "Standard Price ($)",
            "estimated_duration_hours": "Est. Duration (h)",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    existing_cats = sorted(services_df["service_category"].unique().tolist()) if not services_df.empty else []
    if existing_cats:
        st.caption(f"Existing categories: {', '.join(existing_cats)}")

    st.divider()
    col_add, col_edit = st.columns(2)

    # --- INSERT Service ---
    with col_add:
        st.markdown("#### Add New Service")
        with st.form("add_service_form", clear_on_submit=True):
            srv_name = st.text_input("Service Name *", placeholder="Wheel Alignment")
            srv_cat = st.text_input("Service Category *", placeholder="Suspension")
            std_price = st.number_input("Standard Price ($) *", min_value=0.01, value=120.00, step=10.0)
            est_hours = st.number_input(
                "Estimated Duration (hours) *", min_value=0.25, max_value=99.99, value=1.50, step=0.25
            )

            if st.form_submit_button("Add Service", use_container_width=True):
                if not srv_name.strip() or not srv_cat.strip():
                    st.warning("Service Name and Service Category are required.")
                else:
                    try:
                        execute_action(
                            """
                            INSERT INTO services (
                                service_name, service_category, standard_price, estimated_duration_hours
                            )
                            VALUES (%s, %s, %s, %s);
                            """,
                            (srv_name.strip(), srv_cat.strip(), float(std_price), float(est_hours)),
                        )
                        st.success("Service added to catalog.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "service")

    # --- UPDATE / DELETE Service ---
    with col_edit:
        st.markdown("#### Edit or Delete Service")
        if services_df.empty:
            st.info("No services available to edit.")
            return

        srv_options = {
            f"{r['service_name']} ({r['service_category']}) — ${float(r['standard_price']):.2f}": int(
                r["service_id"]
            )
            for _, r in services_df.iterrows()
        }
        selected_label = st.selectbox("Select Service", list(srv_options.keys()), key="edit_srv_select")
        selected_id = srv_options[selected_label]
        s_row = services_df[services_df["service_id"] == selected_id].iloc[0]

        with st.form(f"edit_service_form_{selected_id}"):
            upd_name = st.text_input("Service Name *", value=s_row["service_name"])
            upd_cat = st.text_input("Service Category *", value=s_row["service_category"])
            upd_price = st.number_input(
                "Standard Price ($) *", min_value=0.01, value=float(s_row["standard_price"]), step=10.0
            )
            upd_hours = st.number_input(
                "Estimated Duration (hours) *",
                min_value=0.25,
                max_value=99.99,
                value=float(s_row["estimated_duration_hours"]),
                step=0.25,
            )

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Service", use_container_width=True)

            if update_clicked:
                if not upd_name.strip() or not upd_cat.strip():
                    st.warning("Service Name and Service Category are required.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE services
                            SET service_name = %s,
                                service_category = %s,
                                standard_price = %s,
                                estimated_duration_hours = %s
                            WHERE service_id = %s;
                            """,
                            (
                                upd_name.strip(),
                                upd_cat.strip(),
                                float(upd_price),
                                float(upd_hours),
                                selected_id,
                            ),
                        )
                        st.success("Service updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "service")

            if delete_clicked:
                try:
                    execute_action("DELETE FROM services WHERE service_id = %s;", (selected_id,))
                    st.success("Service deleted from catalog.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "service")


def _render_reports_tab() -> None:
    # --- Simple Query 5 ---
    st.subheader("Active Mechanics' Work by Service Category")
    cats_df = run_query("SELECT DISTINCT service_category FROM services ORDER BY service_category;")

    if cats_df.empty:
        st.info("No service categories available.")
        return

    categories = cats_df["service_category"].tolist()
    default_idx = categories.index("Engine") if "Engine" in categories else 0
    selected_category = st.selectbox("Select Service Category", categories, index=default_idx, key="sq5_cat")

    q5_df = run_query(SIMPLE_Q5_ACTIVE_MECHANICS_WORK, (selected_category,))
    if q5_df.empty:
        st.info(f"No services performed by active mechanics in category '{selected_category}'.")
    else:
        st.dataframe(q5_df, use_container_width=True, hide_index=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Completed Operations", len(q5_df))
        c2.metric("Total Hours Worked", f"{float(q5_df['Hours Worked'].sum()):.2f} h")
        c3.metric("Total Labor Generated", f"${float(q5_df['Labor Cost'].sum()):,.2f}")


def render() -> None:
    st.title("👨‍🔧 Mechanics & Service Catalog")
    tab_mechanics, tab_services, tab_reports = st.tabs(
        ["Mechanics", "Service Catalog", "Mechanic Reports"]
    )

    with tab_mechanics:
        _render_mechanics_tab()
    with tab_services:
        _render_services_tab()
    with tab_reports:
        _render_reports_tab()