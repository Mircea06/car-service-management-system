from datetime import date
import pandas as pd
import psycopg2
import streamlit as st
from db import execute_action, get_connection, run_query
from queries import SIMPLE_Q2_ORDERS_BY_STATUS, SIMPLE_Q3_PARTS_CONSUMPTION

ORDER_STATUSES = ["Scheduled", "In Progress", "Waiting for Parts", "Completed", "Cancelled"]


def _handle_db_error(err: psycopg2.Error, context: str) -> None:
    """Translate PostgreSQL constraint errors into user-friendly UI messages."""
    if err.pgcode == "23505":
        st.error(f"Duplicate entry: this {context} is already assigned to the selected order.")
    elif err.pgcode == "23503":
        st.error(
            f"Cannot delete this {context} because it is referenced by existing records "
            "(e.g. an issued invoice — ON DELETE RESTRICT)."
        )
    elif err.pgcode == "23514":
        st.error(
            f"Validation failed: check that dates (check-out >= check-in), odometer (>= 0), "
            f"quantities, or prices satisfy database constraints."
        )
    else:
        st.error(f"Database error: {err.pgerror or str(err)}")


def _add_part_to_order_atomic(order_id: int, part_id: int, quantity: int, unit_price: float) -> tuple[bool, str]:
    """Atomically deduct inventory stock and attach the part snapshot to the work order."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE vehicle_parts
                SET current_stock = current_stock - %s
                WHERE part_id = %s AND current_stock >= %s;
                """,
                (quantity, part_id, quantity),
            )
            if cur.rowcount == 0:
                conn.rollback()
                return False, "Insufficient stock available for the requested quantity."

            cur.execute(
                """
                INSERT INTO orders_parts (order_id, part_id, quantity, unit_price_applied)
                VALUES (%s, %s, %s, %s);
                """,
                (order_id, part_id, quantity, unit_price),
            )
        conn.commit()
        return True, "Part assigned to order and inventory stock updated."
    except psycopg2.Error as err:
        conn.rollback()
        if err.pgcode == "23505":
            return False, "This part is already assigned to the selected order. Remove it first to change quantity."
        return False, f"Database error: {err.pgerror or str(err)}"
    finally:
        conn.close()


def _remove_part_from_order_atomic(order_id: int, part_id: int) -> tuple[bool, str]:
    """Atomically remove a part line from a work order and restore inventory stock."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM orders_parts
                WHERE order_id = %s AND part_id = %s
                RETURNING quantity;
                """,
                (order_id, part_id),
            )
            deleted = cur.fetchone()
            if not deleted:
                conn.rollback()
                return False, "Part assignment not found."

            restored_qty = int(deleted[0])
            cur.execute(
                """
                UPDATE vehicle_parts
                SET current_stock = current_stock + %s
                WHERE part_id = %s;
                """,
                (restored_qty, part_id),
            )
        conn.commit()
        return True, f"Part removed from order and {restored_qty} unit(s) restored to stock."
    except psycopg2.Error as err:
        conn.rollback()
        return False, f"Database error: {err.pgerror or str(err)}"
    finally:
        conn.close()


def _fetch_orders_df() -> pd.DataFrame:
    return run_query(
        """
        SELECT
            o.order_id,
            o.vehicle_id,
            v.license_plate_number,
            v.brand || ' ' || v.model AS vehicle_name,
            c.first_name || ' ' || c.surname AS client_name,
            o.checkin_date,
            o.checkout_date,
            o.odometer,
            o.issue_description,
            o.status
        FROM orders o
        JOIN vehicles v ON o.vehicle_id = v.vehicle_id
        JOIN clients c ON v.client_id = c.client_id
        ORDER BY o.checkin_date DESC, o.order_id DESC;
        """
    )


def _render_orders_crud_tab() -> None:
    st.subheader("Work Orders")

    orders_df = _fetch_orders_df()
    vehicles_df = run_query(
        """
        SELECT
            v.vehicle_id,
            v.license_plate_number,
            v.brand,
            v.model,
            c.first_name || ' ' || c.surname AS owner_name
        FROM vehicles v
        JOIN clients c ON v.client_id = c.client_id
        ORDER BY v.license_plate_number ASC;
        """
    )

    display_df = orders_df.drop(columns=["order_id", "vehicle_id"]).rename(
        columns={
            "license_plate_number": "License Plate",
            "vehicle_name": "Vehicle",
            "client_name": "Client",
            "checkin_date": "Check-in Date",
            "checkout_date": "Check-out Date",
            "odometer": "Odometer (km)",
            "issue_description": "Issue Description",
            "status": "Status",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    vehicle_options = {
        f"{r['license_plate_number']} — {r['brand']} {r['model']} ({r['owner_name']})": int(r["vehicle_id"])
        for _, r in vehicles_df.iterrows()
    }
    vehicle_labels = list(vehicle_options.keys())
    id_to_vlabel = {v: k for k, v in vehicle_options.items()}

    col_add, col_edit = st.columns(2)

    # --- INSERT Order ---
    with col_add:
        st.markdown("#### Open New Work Order")
        if not vehicle_labels:
            st.info("Register a vehicle first before creating a work order.")
        else:
            with st.form("add_order_form", clear_on_submit=True):
                v_label = st.selectbox("Vehicle *", vehicle_labels)
                checkin = st.date_input("Check-in Date *", value=date.today())
                checkout = st.date_input("Check-out Date (optional)", value=None)
                odometer = st.number_input("Odometer (km) *", min_value=0, value=50000, step=1000)
                status = st.selectbox("Status *", ORDER_STATUSES, index=0)
                issue = st.text_area("Issue Description *", placeholder="Describe reported symptoms or requested maintenance...")

                if st.form_submit_button("Create Work Order", use_container_width=True):
                    if not issue.strip():
                        st.warning("Issue Description is required.")
                    elif checkout is not None and checkout < checkin:
                        st.warning("Check-out Date cannot be earlier than Check-in Date.")
                    else:
                        try:
                            execute_action(
                                """
                                INSERT INTO orders (
                                    vehicle_id, checkin_date, checkout_date, odometer, issue_description, status
                                )
                                VALUES (%s, %s, %s, %s, %s, %s);
                                """,
                                (
                                    vehicle_options[v_label],
                                    checkin,
                                    checkout,
                                    int(odometer),
                                    issue.strip(),
                                    status,
                                ),
                            )
                            st.success("Work order created successfully.")
                            st.rerun()
                        except psycopg2.Error as err:
                            _handle_db_error(err, "work order")

    # --- UPDATE / DELETE Order ---
    with col_edit:
        st.markdown("#### Edit or Delete Work Order")
        if orders_df.empty:
            st.info("No work orders available to edit.")
            return

        order_options = {
            f"{r['license_plate_number']} | {r['checkin_date']} | {r['status']} — {r['issue_description'][:32]}": int(
                r["order_id"]
            )
            for _, r in orders_df.iterrows()
        }
        selected_label = st.selectbox("Select Work Order", list(order_options.keys()), key="edit_order_select")
        selected_id = order_options[selected_label]
        o_row = orders_df[orders_df["order_id"] == selected_id].iloc[0]

        current_v_idx = vehicle_labels.index(id_to_vlabel[int(o_row["vehicle_id"])])
        current_status_idx = ORDER_STATUSES.index(o_row["status"])
        checkout_default = None if pd.isna(o_row["checkout_date"]) else o_row["checkout_date"]

        with st.form(f"edit_order_form_{selected_id}"):
            upd_v_label = st.selectbox("Vehicle *", vehicle_labels, index=current_v_idx)
            upd_checkin = st.date_input("Check-in Date *", value=o_row["checkin_date"])
            upd_checkout = st.date_input("Check-out Date (optional)", value=checkout_default)
            upd_odometer = st.number_input("Odometer (km) *", min_value=0, value=int(o_row["odometer"]), step=1000)
            upd_status = st.selectbox("Status *", ORDER_STATUSES, index=current_status_idx)
            upd_issue = st.text_area("Issue Description *", value=o_row["issue_description"])

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Order", use_container_width=True)

            if update_clicked:
                if not upd_issue.strip():
                    st.warning("Issue Description is required.")
                elif upd_checkout is not None and upd_checkout < upd_checkin:
                    st.warning("Check-out Date cannot be earlier than Check-in Date.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE orders
                            SET vehicle_id = %s,
                                checkin_date = %s,
                                checkout_date = %s,
                                odometer = %s,
                                issue_description = %s,
                                status = %s
                            WHERE order_id = %s;
                            """,
                            (
                                vehicle_options[upd_v_label],
                                upd_checkin,
                                upd_checkout,
                                int(upd_odometer),
                                upd_issue.strip(),
                                upd_status,
                                selected_id,
                            ),
                        )
                        st.success("Work order updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "work order")

            if delete_clicked:
                try:
                    execute_action("DELETE FROM orders WHERE order_id = %s;", (selected_id,))
                    st.success("Work order deleted (associated service/part lines removed via CASCADE).")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "work order")


def _render_assignments_tab() -> None:
    st.subheader("Assign Services & Parts to a Work Order")

    orders_df = _fetch_orders_df()
    if orders_df.empty:
        st.info("Create a work order first before assigning services or parts.")
        return

    order_options = {
        f"{r['license_plate_number']} ({r['client_name']}) | {r['checkin_date']} | {r['status']} — {r['issue_description'][:30]}": int(
            r["order_id"]
        )
        for _, r in orders_df.iterrows()
    }
    selected_order_label = st.selectbox("Select Work Order", list(order_options.keys()), key="assign_order_select")
    order_id = order_options[selected_order_label]

    col_srv, col_prt = st.columns(2)

    # ========================================================================
    # LEFT COLUMN: SERVICES (orders_services)
    # ========================================================================
    with col_srv:
        st.markdown("#### Assigned Services (Labor)")

        assigned_srv_df = run_query(
            """
            SELECT
                os.service_id,
                s.service_name AS "Service",
                s.service_category AS "Category",
                m.first_name || ' ' || m.surname AS "Mechanic",
                os.hours_worked AS "Hours",
                os.labor_cost_applied AS "Labor Cost"
            FROM orders_services os
            JOIN services s ON os.service_id = s.service_id
            JOIN mechanics m ON os.mechanic_id = m.mechanic_id
            WHERE os.order_id = %s
            ORDER BY s.service_name;
            """,
            (order_id,),
        )

        if assigned_srv_df.empty:
            st.info("No services assigned to this work order yet.")
        else:
            st.dataframe(assigned_srv_df.drop(columns=["service_id"]), use_container_width=True, hide_index=True)
            total_labor = float(assigned_srv_df["Labor Cost"].sum())
            st.caption(f"Order labor subtotal: **${total_labor:,.2f}**")

        st.markdown("##### Add Service")
        services_df = run_query(
            "SELECT service_id, service_name, service_category, standard_price, estimated_duration_hours FROM services ORDER BY service_name;"
        )
        mechanics_df = run_query(
            "SELECT mechanic_id, first_name, surname, specialization FROM mechanics WHERE active = TRUE ORDER BY surname, first_name;"
        )

        if services_df.empty or mechanics_df.empty:
            st.warning("Make sure at least one service and one active mechanic exist.")
        else:
            srv_options = {
                f"{r['service_name']} ({r['service_category']}) — ${float(r['standard_price']):.2f} / {float(r['estimated_duration_hours']):.2f}h": int(
                    r["service_id"]
                )
                for _, r in services_df.iterrows()
            }
            chosen_srv_label = st.selectbox("Service", list(srv_options.keys()), key=f"srv_pick_{order_id}")
            chosen_srv_id = srv_options[chosen_srv_label]
            srv_row = services_df[services_df["service_id"] == chosen_srv_id].iloc[0]

            mech_options = {
                f"{r['first_name']} {r['surname']} ({r['specialization']})": int(r["mechanic_id"])
                for _, r in mechanics_df.iterrows()
            }

            with st.form(f"add_srv_form_{order_id}_{chosen_srv_id}"):
                chosen_mech_label = st.selectbox("Assigned Mechanic (Active)", list(mech_options.keys()))
                hours_worked = st.number_input(
                    "Hours Worked *",
                    min_value=0.25,
                    value=float(srv_row["estimated_duration_hours"]),
                    step=0.25,
                )
                labor_cost = st.number_input(
                    "Labor Cost Applied (Price Snapshot) *",
                    min_value=0.0,
                    value=float(srv_row["standard_price"]),
                    step=5.0,
                )

                if st.form_submit_button("Assign Service", use_container_width=True):
                    try:
                        execute_action(
                            """
                            INSERT INTO orders_services (
                                order_id, service_id, mechanic_id, hours_worked, labor_cost_applied
                            )
                            VALUES (%s, %s, %s, %s, %s);
                            """,
                            (
                                order_id,
                                chosen_srv_id,
                                mech_options[chosen_mech_label],
                                float(hours_worked),
                                float(labor_cost),
                            ),
                        )
                        st.success("Service assigned to work order.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err, "service")

        if not assigned_srv_df.empty:
            st.markdown("##### Remove Service")
            rem_srv_options = {
                f"{r['Service']} ({r['Mechanic']})": int(r["service_id"])
                for _, r in assigned_srv_df.iterrows()
            }
            rem_srv_label = st.selectbox("Service to Remove", list(rem_srv_options.keys()), key=f"rem_srv_{order_id}")
            if st.button("Remove Selected Service", key=f"btn_rem_srv_{order_id}", use_container_width=True):
                try:
                    execute_action(
                        "DELETE FROM orders_services WHERE order_id = %s AND service_id = %s;",
                        (order_id, rem_srv_options[rem_srv_label]),
                    )
                    st.success("Service removed from work order.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err, "service assignment")

    # ========================================================================
    # RIGHT COLUMN: PARTS (orders_parts + atomic stock update)
    # ========================================================================
    with col_prt:
        st.markdown("#### Assigned Parts (Inventory Snapshot)")

        assigned_parts_df = run_query(
            """
            SELECT
                op.part_id,
                vp.part_code AS "Part Code",
                vp.part_name AS "Part Name",
                op.quantity AS "Qty",
                op.unit_price_applied AS "Unit Price",
                (op.quantity * op.unit_price_applied) AS "Line Total"
            FROM orders_parts op
            JOIN vehicle_parts vp ON op.part_id = vp.part_id
            WHERE op.order_id = %s
            ORDER BY vp.part_code;
            """,
            (order_id,),
        )

        if assigned_parts_df.empty:
            st.info("No parts assigned to this work order yet.")
        else:
            st.dataframe(assigned_parts_df.drop(columns=["part_id"]), use_container_width=True, hide_index=True)
            total_parts = float(assigned_parts_df["Line Total"].sum())
            st.caption(f"Order parts subtotal: **${total_parts:,.2f}**")

        st.markdown("##### Add Part (Auto-Deducts Stock)")
        parts_df = run_query(
            "SELECT part_id, part_code, part_name, unit_price, current_stock FROM vehicle_parts ORDER BY part_code;"
        )

        if parts_df.empty:
            st.warning("No parts exist in inventory.")
        else:
            part_options = {
                f"{r['part_code']} — {r['part_name']} (Stock: {int(r['current_stock'])} | ${float(r['unit_price']):.2f})": int(
                    r["part_id"]
                )
                for _, r in parts_df.iterrows()
            }
            chosen_part_label = st.selectbox("Part", list(part_options.keys()), key=f"part_pick_{order_id}")
            chosen_part_id = part_options[chosen_part_label]
            part_row = parts_df[parts_df["part_id"] == chosen_part_id].iloc[0]

            with st.form(f"add_part_form_{order_id}_{chosen_part_id}"):
                qty = st.number_input("Quantity *", min_value=1, value=1, step=1)
                unit_price = st.number_input(
                    "Unit Price Applied (Price Snapshot) *",
                    min_value=0.0,
                    value=float(part_row["unit_price"]),
                    step=1.0,
                )

                if st.form_submit_button("Assign Part & Deduct Stock", use_container_width=True):
                    ok, msg = _add_part_to_order_atomic(order_id, chosen_part_id, int(qty), float(unit_price))
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        if not assigned_parts_df.empty:
            st.markdown("##### Remove Part (Restores Stock)")
            rem_part_options = {
                f"{r['Part Code']} — {r['Part Name']} (Qty: {int(r['Qty'])})": int(r["part_id"])
                for _, r in assigned_parts_df.iterrows()
            }
            rem_part_label = st.selectbox("Part to Remove", list(rem_part_options.keys()), key=f"rem_part_{order_id}")
            if st.button("Remove Part & Restore Stock", key=f"btn_rem_part_{order_id}", use_container_width=True):
                ok, msg = _remove_part_from_order_atomic(order_id, rem_part_options[rem_part_label])
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


def _render_reports_tab() -> None:
    # --- Simple Query 2 ---
    st.subheader("Work Orders & Assigned Mechanics by Status")
    selected_status = st.selectbox("Select Order Status", ORDER_STATUSES, index=2, key="sq2_status")
    q2_df = run_query(SIMPLE_Q2_ORDERS_BY_STATUS, (selected_status,))
    if q2_df.empty:
        st.info(f"No assigned services found for work orders with status '{selected_status}'.")
    else:
        st.dataframe(q2_df, use_container_width=True, hide_index=True)

    st.divider()

    # --- Simple Query 3 ---
    st.subheader("Parts Consumption Within a Date Range")
    c_start, c_end = st.columns(2)
    start_date = c_start.date_input("Start Date", value=date(2026, 1, 1), key="sq3_start")
    end_date = c_end.date_input("End Date", value=date(2026, 6, 30), key="sq3_end")

    if start_date > end_date:
        st.warning("Start Date cannot be later than End Date.")
    else:
        q3_df = run_query(SIMPLE_Q3_PARTS_CONSUMPTION, (start_date, end_date))
        if q3_df.empty:
            st.info("No parts consumed on non-cancelled orders in the selected date range.")
        else:
            st.dataframe(q3_df, use_container_width=True, hide_index=True)
            st.caption(f"Total parts cost in range: **${float(q3_df['Parts Cost'].sum()):,.2f}**")


def render() -> None:
    st.title("🛠️ Work Orders & Repairs")
    tab_orders, tab_assign, tab_reports = st.tabs(
        ["Work Orders", "Assign Services & Parts", "Orders Reports"]
    )

    with tab_orders:
        _render_orders_crud_tab()
    with tab_assign:
        _render_assignments_tab()
    with tab_reports:
        _render_reports_tab()