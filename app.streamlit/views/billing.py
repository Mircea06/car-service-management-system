from datetime import date
import psycopg2
import streamlit as st
from db import execute_action, run_query
from queries import SIMPLE_Q4_INVOICES_FILTERED

PAYMENT_METHODS = ["Cash", "Card", "Bank Transfer"]
PAYMENT_STATUSES = ["Unpaid", "Paid", "Cancelled"]


def _handle_db_error(err: psycopg2.Error) -> None:
    """Translate PostgreSQL constraint errors into user-friendly UI messages."""
    if err.pgcode == "23505":
        st.error(
            "Duplicate value detected: either the Invoice Serial Number already exists "
            "or this work order has already been invoiced."
        )
    elif err.pgcode == "23503":
        st.error("Foreign key violation: the referenced work order does not exist.")
    elif err.pgcode == "23514":
        st.error(
            "Validation failed: check VAT rate, Payment Method, or Payment Status constraints."
        )
    elif err.pgcode == "22003":
        st.error("Numeric overflow: VAT rate must fit within NUMERIC(4,2) (0.00 to 99.99).")
    else:
        st.error(f"Database error: {err.pgerror or str(err)}")


def _fetch_invoices_with_totals():
    """Fetch all invoices with Cartesian-safe labor, parts, and VAT-inclusive totals."""
    return run_query(
        """
        WITH order_labor AS (
            SELECT order_id, SUM(labor_cost_applied) AS labor_total
            FROM orders_services
            GROUP BY order_id
        ),
        order_parts AS (
            SELECT order_id, SUM(quantity * unit_price_applied) AS parts_total
            FROM orders_parts
            GROUP BY order_id
        )
        SELECT
            i.invoice_id,
            i.order_id,
            i.serial_number,
            i.issue_date,
            c.first_name || ' ' || c.surname AS client_name,
            v.license_plate_number,
            v.brand || ' ' || v.model AS vehicle_name,
            COALESCE(ol.labor_total, 0) AS labor_total,
            COALESCE(op.parts_total, 0) AS parts_total,
            i.vat_rate,
            ROUND(
                (COALESCE(ol.labor_total, 0) + COALESCE(op.parts_total, 0)) * (1 + i.vat_rate / 100.0),
                2
            ) AS total_with_vat,
            i.payment_method,
            i.payment_status
        FROM invoices i
        JOIN orders o ON i.order_id = o.order_id
        JOIN vehicles v ON o.vehicle_id = v.vehicle_id
        JOIN clients c ON v.client_id = c.client_id
        LEFT JOIN order_labor ol ON o.order_id = ol.order_id
        LEFT JOIN order_parts op ON o.order_id = op.order_id
        ORDER BY i.issue_date DESC, i.serial_number DESC;
        """
    )


def _fetch_uninvoiced_orders():
    """Fetch non-cancelled work orders that do not yet have an invoice."""
    return run_query(
        """
        WITH order_labor AS (
            SELECT order_id, SUM(labor_cost_applied) AS labor_total
            FROM orders_services
            GROUP BY order_id
        ),
        order_parts AS (
            SELECT order_id, SUM(quantity * unit_price_applied) AS parts_total
            FROM orders_parts
            GROUP BY order_id
        )
        SELECT
            o.order_id,
            v.license_plate_number,
            v.brand || ' ' || v.model AS vehicle_name,
            c.first_name || ' ' || c.surname AS client_name,
            o.checkin_date,
            o.status,
            COALESCE(ol.labor_total, 0) AS labor_total,
            COALESCE(op.parts_total, 0) AS parts_total
        FROM orders o
        JOIN vehicles v ON o.vehicle_id = v.vehicle_id
        JOIN clients c ON v.client_id = c.client_id
        LEFT JOIN invoices i ON o.order_id = i.order_id
        LEFT JOIN order_labor ol ON o.order_id = ol.order_id
        LEFT JOIN order_parts op ON o.order_id = op.order_id
        WHERE i.invoice_id IS NULL
          AND o.status != 'Cancelled'
        ORDER BY o.checkin_date DESC, o.order_id DESC;
        """
    )


def _render_billing_crud_tab() -> None:
    st.subheader("Issued Invoices")

    invoices_df = _fetch_invoices_with_totals()

    # --- Top Financial KPIs ---
    total_count = len(invoices_df)
    paid_total = (
        float(invoices_df.loc[invoices_df["payment_status"] == "Paid", "total_with_vat"].sum())
        if not invoices_df.empty
        else 0.0
    )
    unpaid_df = (
        invoices_df[invoices_df["payment_status"] == "Unpaid"]
        if not invoices_df.empty
        else invoices_df
    )
    unpaid_total = float(unpaid_df["total_with_vat"].sum()) if not unpaid_df.empty else 0.0
    unpaid_count = len(unpaid_df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Invoices", total_count)
    c2.metric("Collected Revenue (Paid)", f"${paid_total:,.2f}")
    c3.metric("Outstanding Balance (Unpaid)", f"${unpaid_total:,.2f}")
    c4.metric("Unpaid Invoices", unpaid_count)

    if invoices_df.empty:
        st.info("No invoices have been issued yet.")
    else:
        display_df = invoices_df.drop(columns=["invoice_id", "order_id"]).rename(
            columns={
                "serial_number": "Invoice Serial",
                "issue_date": "Issue Date",
                "client_name": "Client",
                "license_plate_number": "License Plate",
                "vehicle_name": "Vehicle",
                "labor_total": "Labor ($)",
                "parts_total": "Parts ($)",
                "vat_rate": "VAT (%)",
                "total_with_vat": "Total incl. VAT ($)",
                "payment_method": "Payment Method",
                "payment_status": "Payment Status",
            }
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    col_add, col_edit = st.columns(2)

    # --- INSERT Invoice ---
    with col_add:
        st.markdown("#### Issue New Invoice")
        uninvoiced_df = _fetch_uninvoiced_orders()

        if uninvoiced_df.empty:
            st.info("All non-cancelled work orders have already been invoiced.")
        else:
            order_options = {
                f"{r['license_plate_number']} ({r['client_name']}) | {r['checkin_date']} | {r['status']} — Subtotal: ${float(r['labor_total'] + r['parts_total']):,.2f}": int(
                    r["order_id"]
                )
                for _, r in uninvoiced_df.iterrows()
            }
            chosen_order_label = st.selectbox(
                "Select Uninvoiced Work Order *",
                list(order_options.keys()),
                key="issue_inv_order_select",
            )
            chosen_order_id = order_options[chosen_order_label]
            ord_row = uninvoiced_df[uninvoiced_df["order_id"] == chosen_order_id].iloc[0]

            ord_labor = float(ord_row["labor_total"])
            ord_parts = float(ord_row["parts_total"])
            ord_subtotal = ord_labor + ord_parts
            st.caption(
                f"Order preview — Labor: **${ord_labor:,.2f}** | Parts: **${ord_parts:,.2f}** | "
                f"Subtotal (excl. VAT): **${ord_subtotal:,.2f}**"
            )

            suggested_serial = f"INV-{date.today().year}-{total_count + 1:03d}"

            with st.form(f"issue_invoice_form_{chosen_order_id}"):
                serial_number = st.text_input("Invoice Serial Number *", value=suggested_serial)
                issue_date = st.date_input("Issue Date *", value=date.today())
                vat_rate = st.number_input(
                    "VAT Rate (%) *", min_value=0.00, max_value=99.99, value=19.00, step=1.00
                )
                payment_method = st.selectbox("Payment Method *", PAYMENT_METHODS, index=1)
                payment_status = st.selectbox("Payment Status *", PAYMENT_STATUSES, index=0)

                if st.form_submit_button("Issue Invoice", use_container_width=True):
                    clean_serial = serial_number.strip().upper()
                    if not clean_serial:
                        st.warning("Invoice Serial Number is required.")
                    else:
                        try:
                            execute_action(
                                """
                                INSERT INTO invoices (
                                    order_id, serial_number, issue_date, vat_rate, payment_method, payment_status
                                )
                                VALUES (%s, %s, %s, %s, %s, %s);
                                """,
                                (
                                    chosen_order_id,
                                    clean_serial,
                                    issue_date,
                                    float(vat_rate),
                                    payment_method,
                                    payment_status,
                                ),
                            )
                            st.success(f"Invoice {clean_serial} issued successfully.")
                            st.rerun()
                        except psycopg2.Error as err:
                            _handle_db_error(err)

    # --- UPDATE / DELETE Invoice ---
    with col_edit:
        st.markdown("#### Update or Delete Invoice")
        if invoices_df.empty:
            st.info("No invoices available to edit.")
            return

        inv_options = {
            f"{r['serial_number']} — {r['client_name']} ({r['license_plate_number']}) | ${float(r['total_with_vat']):,.2f} [{r['payment_status']}]": int(
                r["invoice_id"]
            )
            for _, r in invoices_df.iterrows()
        }
        selected_inv_label = st.selectbox(
            "Select Invoice", list(inv_options.keys()), key="edit_invoice_select"
        )
        selected_inv_id = inv_options[selected_inv_label]
        inv_row = invoices_df[invoices_df["invoice_id"] == selected_inv_id].iloc[0]

        st.caption(
            f"Linked Vehicle: **{inv_row['license_plate_number']} ({inv_row['vehicle_name']})** | "
            f"Current Total incl. VAT: **${float(inv_row['total_with_vat']):,.2f}**"
        )

        method_idx = PAYMENT_METHODS.index(inv_row["payment_method"])
        status_idx = PAYMENT_STATUSES.index(inv_row["payment_status"])

        with st.form(f"edit_invoice_form_{selected_inv_id}"):
            upd_serial = st.text_input("Invoice Serial Number *", value=inv_row["serial_number"])
            upd_issue_date = st.date_input("Issue Date *", value=inv_row["issue_date"])
            upd_vat = st.number_input(
                "VAT Rate (%) *",
                min_value=0.00,
                max_value=99.99,
                value=float(inv_row["vat_rate"]),
                step=1.00,
            )
            upd_method = st.selectbox("Payment Method *", PAYMENT_METHODS, index=method_idx)
            upd_status = st.selectbox("Payment Status *", PAYMENT_STATUSES, index=status_idx)

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Invoice", use_container_width=True)

            if update_clicked:
                clean_serial = upd_serial.strip().upper()
                if not clean_serial:
                    st.warning("Invoice Serial Number is required.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE invoices
                            SET serial_number = %s,
                                issue_date = %s,
                                vat_rate = %s,
                                payment_method = %s,
                                payment_status = %s
                            WHERE invoice_id = %s;
                            """,
                            (
                                clean_serial,
                                upd_issue_date,
                                float(upd_vat),
                                upd_method,
                                upd_status,
                                selected_inv_id,
                            ),
                        )
                        st.success("Invoice updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err)

            if delete_clicked:
                try:
                    execute_action("DELETE FROM invoices WHERE invoice_id = %s;", (selected_inv_id,))
                    st.success("Invoice deleted successfully.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err)


def _render_reports_tab() -> None:
    # --- Simple Query 4 ---
    st.subheader("Invoices Filtered by Payment Status & Method")

    c_status, c_method = st.columns(2)
    selected_status = c_status.selectbox(
        "Payment Status", PAYMENT_STATUSES, index=0, key="sq4_status"
    )
    selected_method = c_method.selectbox(
        "Payment Method", PAYMENT_METHODS, index=2, key="sq4_method"
    )

    q4_df = run_query(SIMPLE_Q4_INVOICES_FILTERED, (selected_status, selected_method))
    if q4_df.empty:
        st.info(
            f"No invoices found with status '{selected_status}' and payment method '{selected_method}'."
        )
    else:
        st.dataframe(q4_df, use_container_width=True, hide_index=True)
        st.caption(f"Matching invoices: **{len(q4_df)}**")


def render() -> None:
    st.title("🧾 Invoices & Billing")
    tab_invoices, tab_reports = st.tabs(["Invoices & Billing", "Filtered Invoices Report"])

    with tab_invoices:
        _render_billing_crud_tab()
    with tab_reports:
        _render_reports_tab()