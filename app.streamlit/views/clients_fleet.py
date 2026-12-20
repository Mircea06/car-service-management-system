from datetime import date
import psycopg2
import streamlit as st
from db import execute_action, run_query
from queries import SIMPLE_Q1_VEHICLE_HISTORY, SIMPLE_Q6_RECENT_CLIENTS_FLEET

FUEL_OPTIONS = ["Petrol", "Diesel", "Hybrid", "Electric", "LPG"]


def _handle_db_error(err: psycopg2.Error, entity: str) -> None:
    """Translate PostgreSQL constraint errors into user-friendly UI messages."""
    if err.pgcode == "23505":
        st.error(f"Duplicate value detected: a {entity} with this unique field already exists.")
    elif err.pgcode == "23503":
        st.error(
            f"Cannot delete this {entity} because it is still referenced by existing records "
            "(ON DELETE RESTRICT)."
        )
    elif err.pgcode == "23514":
        st.error(f"Validation failed: one or more fields violate {entity} database constraints.")
    else:
        st.error(f"Database error: {err.pgerror or str(err)}")


def _render_clients_tab() -> None:
    st.subheader("Registered Clients")

    clients_df = run_query(
        """
        SELECT client_id, first_name, surname, phone_number, email, register_date
        FROM clients
        ORDER BY register_date DESC, surname ASC;
        """
    )

    display_df = clients_df.drop(columns=["client_id"]).rename(
        columns={
            "first_name": "First Name",
            "surname": "Surname",
            "phone_number": "Phone Number",
            "email": "Email",
            "register_date": "Register Date",
        }
    )
    display_df["Email"] = display_df["Email"].fillna("N/A")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    col_add, col_edit = st.columns(2)

    # --- INSERT Client ---
    with col_add:
        st.markdown("#### Add New Client")
        with st.form("add_client_form", clear_on_submit=True):
            first_name = st.text_input("First Name *")
            surname = st.text_input("Surname *")
            phone = st.text_input("Phone Number *", placeholder="+1-555-0199")
            email = st.text_input("Email (optional)")
            reg_date = st.date_input("Register Date", value=date.today())

            if st.form_submit_button("Add Client", use_container_width=True):
                if not first_name.strip() or not surname.strip() or not phone.strip():
                    st.warning("First Name, Surname, and Phone Number are required.")
                else:
                    clean_email = email.strip() or None
                    try:
                        execute_action(
                            """
                            INSERT INTO clients (first_name, surname, phone_number, email, register_date)
                            VALUES (%s, %s, %s, %s, %s);
                            """,
                            (first_name.strip(), surname.strip(), phone.strip(), clean_email, reg_date),
                        )
                        st.success("Client added successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "client")

    # --- UPDATE / DELETE Client ---
    with col_edit:
        st.markdown("#### Edit or Delete Client")
        if clients_df.empty:
            st.info("No clients available to edit.")
            return

        client_options = {
            f"{row['first_name']} {row['surname']} ({row['phone_number']})": int(row["client_id"])
            for _, row in clients_df.iterrows()
        }
        selected_label = st.selectbox("Select Client", list(client_options.keys()), key="edit_client_select")
        selected_id = client_options[selected_label]
        selected_row = clients_df[clients_df["client_id"] == selected_id].iloc[0]

        with st.form("edit_client_form"):
            upd_first = st.text_input("First Name *", value=selected_row["first_name"])
            upd_surname = st.text_input("Surname *", value=selected_row["surname"])
            upd_phone = st.text_input("Phone Number *", value=selected_row["phone_number"])
            upd_email = st.text_input("Email (optional)", value=selected_row["email"] or "")
            upd_reg_date = st.date_input("Register Date", value=selected_row["register_date"])

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Client", use_container_width=True)

            if update_clicked:
                if not upd_first.strip() or not upd_surname.strip() or not upd_phone.strip():
                    st.warning("First Name, Surname, and Phone Number are required.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE clients
                            SET first_name = %s,
                                surname = %s,
                                phone_number = %s,
                                email = %s,
                                register_date = %s
                            WHERE client_id = %s;
                            """,
                            (
                                upd_first.strip(),
                                upd_surname.strip(),
                                upd_phone.strip(),
                                upd_email.strip() or None,
                                upd_reg_date,
                                selected_id,
                            ),
                        )
                        st.success("Client updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "client")

            if delete_clicked:
                try:
                    execute_action("DELETE FROM clients WHERE client_id = %s;", (selected_id,))
                    st.success("Client deleted successfully.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "client")


def _render_vehicles_tab() -> None:
    st.subheader("Fleet Vehicles")

    vehicles_df = run_query(
        """
        SELECT
            v.vehicle_id,
            v.client_id,
            c.first_name || ' ' || c.surname AS owner_name,
            v.license_plate_number,
            v.vin,
            v.brand,
            v.model,
            v.fabrication_year,
            v.fuel
        FROM vehicles v
        JOIN clients c ON v.client_id = c.client_id
        ORDER BY v.license_plate_number ASC;
        """
    )

    clients_df = run_query(
        "SELECT client_id, first_name, surname, phone_number FROM clients ORDER BY surname, first_name;"
    )

    display_df = vehicles_df.drop(columns=["vehicle_id", "client_id"]).rename(
        columns={
            "owner_name": "Owner",
            "license_plate_number": "License Plate",
            "vin": "VIN",
            "brand": "Brand",
            "model": "Model",
            "fabrication_year": "Year",
            "fuel": "Fuel",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    max_year = date.today().year + 1
    client_options = {
        f"{row['first_name']} {row['surname']} ({row['phone_number']})": int(row["client_id"])
        for _, row in clients_df.iterrows()
    }
    client_labels = list(client_options.keys())
    id_to_label = {v: k for k, v in client_options.items()}

    col_add, col_edit = st.columns(2)

    # --- INSERT Vehicle ---
    with col_add:
        st.markdown("#### Add New Vehicle")
        if not client_labels:
            st.info("Add a client first before registering a vehicle.")
        else:
            with st.form("add_vehicle_form", clear_on_submit=True):
                owner_label = st.selectbox("Owner *", client_labels)
                plate = st.text_input("License Plate *", placeholder="CA-123-XYZ")
                vin = st.text_input("VIN (17 characters) *", max_chars=17)
                brand = st.text_input("Brand *", placeholder="Toyota")
                model = st.text_input("Model *", placeholder="Corolla")
                year = st.number_input("Fabrication Year *", min_value=1950, max_value=max_year, value=2022, step=1)
                fuel = st.selectbox("Fuel Type *", FUEL_OPTIONS)

                if st.form_submit_button("Add Vehicle", use_container_width=True):
                    clean_vin = vin.strip().upper()
                    clean_plate = plate.strip().upper()
                    if not clean_plate or not brand.strip() or not model.strip():
                        st.warning("License Plate, Brand, and Model are required.")
                    elif len(clean_vin) != 17:
                        st.warning("VIN must be exactly 17 characters long.")
                    else:
                        try:
                            execute_action(
                                """
                                INSERT INTO vehicles (
                                    client_id, license_plate_number, vin, brand, model, fabrication_year, fuel
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s);
                                """,
                                (
                                    client_options[owner_label],
                                    clean_plate,
                                    clean_vin,
                                    brand.strip(),
                                    model.strip(),
                                    int(year),
                                    fuel,
                                ),
                            )
                            st.success("Vehicle added successfully.")
                            st.rerun()
                        except psycopg2.Error as err:
                            _handle_db_error(err, "vehicle")

    # --- UPDATE / DELETE Vehicle ---
    with col_edit:
        st.markdown("#### Edit or Delete Vehicle")
        if vehicles_df.empty:
            st.info("No vehicles available to edit.")
            return

        vehicle_options = {
            f"{row['license_plate_number']} — {row['brand']} {row['model']} ({row['owner_name']})": int(
                row["vehicle_id"]
            )
            for _, row in vehicles_df.iterrows()
        }
        selected_v_label = st.selectbox("Select Vehicle", list(vehicle_options.keys()), key="edit_vehicle_select")
        selected_v_id = vehicle_options[selected_v_label]
        v_row = vehicles_df[vehicles_df["vehicle_id"] == selected_v_id].iloc[0]

        current_owner_idx = client_labels.index(id_to_label[int(v_row["client_id"])])
        current_fuel_idx = FUEL_OPTIONS.index(v_row["fuel"])

        with st.form("edit_vehicle_form"):
            upd_owner_label = st.selectbox("Owner *", client_labels, index=current_owner_idx)
            upd_plate = st.text_input("License Plate *", value=v_row["license_plate_number"])
            upd_vin = st.text_input("VIN (17 characters) *", value=v_row["vin"], max_chars=17)
            upd_brand = st.text_input("Brand *", value=v_row["brand"])
            upd_model = st.text_input("Model *", value=v_row["model"])
            upd_year = st.number_input(
                "Fabrication Year *",
                min_value=1950,
                max_value=max_year,
                value=int(v_row["fabrication_year"]),
                step=1,
            )
            upd_fuel = st.selectbox("Fuel Type *", FUEL_OPTIONS, index=current_fuel_idx)

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Vehicle", use_container_width=True)

            if update_clicked:
                clean_vin = upd_vin.strip().upper()
                clean_plate = upd_plate.strip().upper()
                if not clean_plate or not upd_brand.strip() or not upd_model.strip():
                    st.warning("License Plate, Brand, and Model are required.")
                elif len(clean_vin) != 17:
                    st.warning("VIN must be exactly 17 characters long.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE vehicles
                            SET client_id = %s,
                                license_plate_number = %s,
                                vin = %s,
                                brand = %s,
                                model = %s,
                                fabrication_year = %s,
                                fuel = %s
                            WHERE vehicle_id = %s;
                            """,
                            (
                                client_options[upd_owner_label],
                                clean_plate,
                                clean_vin,
                                upd_brand.strip(),
                                upd_model.strip(),
                                int(upd_year),
                                upd_fuel,
                                selected_v_id,
                            ),
                        )
                        st.success("Vehicle updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "vehicle")

            if delete_clicked:
                try:
                    execute_action("DELETE FROM vehicles WHERE vehicle_id = %s;", (selected_v_id,))
                    st.success("Vehicle deleted successfully.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "vehicle")


def _render_reports_tab() -> None:
    # --- Simple Query 1 ---
    st.subheader("Vehicle Service History")
    plates_df = run_query("SELECT license_plate_number FROM vehicles ORDER BY license_plate_number;")
    if not plates_df.empty:
        selected_plate = st.selectbox("Select License Plate", plates_df["license_plate_number"].tolist())
        history_df = run_query(SIMPLE_Q1_VEHICLE_HISTORY, (selected_plate,))
        if history_df.empty:
            st.info(f"No work orders found for vehicle {selected_plate}.")
        else:
            st.dataframe(history_df, use_container_width=True, hide_index=True)
    else:
        st.info("No vehicles registered yet.")

    st.divider()

    # --- Simple Query 6 ---
    st.subheader("Recently Registered Clients & Fleet")
    min_reg_date = st.date_input("Registered On or After", value=date(2026, 1, 1), key="sq6_date")
    fleet_df = run_query(SIMPLE_Q6_RECENT_CLIENTS_FLEET, (min_reg_date,))
    if fleet_df.empty:
        st.info("No clients registered on or after the selected date.")
    else:
        st.dataframe(fleet_df, use_container_width=True, hide_index=True)


def render() -> None:
    st.title("👥 Clients & Fleet Management")
    tab_clients, tab_vehicles, tab_reports = st.tabs(["Clients", "Vehicles", "Fleet Reports"])

    with tab_clients:
        _render_clients_tab()
    with tab_vehicles:
        _render_vehicles_tab()
    with tab_reports:
        _render_reports_tab()