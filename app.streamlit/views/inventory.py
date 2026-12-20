from datetime import date
import psycopg2
import streamlit as st
from db import execute_action, run_query
from queries import COMPLEX_Q2_DEAD_STOCK


def _handle_db_error(err: psycopg2.Error) -> None:
    """Translate PostgreSQL constraint errors into user-friendly UI messages."""
    if err.pgcode == "23505":
        st.error("Duplicate value detected: a part with this Part Code already exists.")
    elif err.pgcode == "23503":
        st.error(
            "Cannot delete this part because it is referenced in past or active work orders "
            "(ON DELETE RESTRICT)."
        )
    elif err.pgcode == "23514":
        st.error(
            "Validation failed: Unit Price must be > 0, and Current/Minimum Stock must be >= 0."
        )
    else:
        st.error(f"Database error: {err.pgerror or str(err)}")


def _render_inventory_tab() -> None:
    st.subheader("Parts Catalog & Stock Levels")

    parts_df = run_query(
        """
        SELECT
            part_id,
            part_code,
            part_name,
            producer,
            unit_price,
            current_stock,
            minimum_stock,
            (current_stock * unit_price) AS stock_value
        FROM vehicle_parts
        ORDER BY (current_stock <= minimum_stock) DESC, part_code ASC;
        """
    )

    # --- Top Inventory KPIs ---
    total_skus = len(parts_df)
    total_units = int(parts_df["current_stock"].sum()) if not parts_df.empty else 0
    total_value = float(parts_df["stock_value"].sum()) if not parts_df.empty else 0.0
    low_stock_df = (
        parts_df[parts_df["current_stock"] <= parts_df["minimum_stock"]]
        if not parts_df.empty
        else parts_df
    )
    low_stock_cnt = len(low_stock_df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Distinct Parts (SKUs)", total_skus)
    c2.metric("Total Units in Stock", total_units)
    c3.metric("Total Inventory Value", f"${total_value:,.2f}")
    c4.metric("Low-Stock Alerts", low_stock_cnt)

    if low_stock_cnt > 0:
        st.warning(
            f"{low_stock_cnt} part(s) are at or below their minimum stock threshold and should be restocked."
        )

    show_low_only = st.checkbox("Show low-stock parts only", value=False)
    filtered_df = low_stock_df if show_low_only else parts_df

    if filtered_df.empty:
        st.info("No parts match the current filter.")
    else:
        display_df = filtered_df.drop(columns=["part_id"]).copy()
        display_df["Stock Status"] = display_df.apply(
            lambda r: "Low Stock" if r["current_stock"] <= r["minimum_stock"] else "OK",
            axis=1,
        )
        display_df = display_df.rename(
            columns={
                "part_code": "Part Code",
                "part_name": "Part Name",
                "producer": "Producer",
                "unit_price": "Unit Price ($)",
                "current_stock": "Current Stock",
                "minimum_stock": "Min Stock",
                "stock_value": "Stock Value ($)",
            }
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    col_add, col_edit = st.columns(2)

    # --- INSERT Part ---
    with col_add:
        st.markdown("#### Add New Part")
        with st.form("add_part_form", clear_on_submit=True):
            part_code = st.text_input("Part Code *", placeholder="BRK-PAD-900")
            part_name = st.text_input("Part Name *", placeholder="Ceramic Brake Pads Set")
            producer = st.text_input("Producer *", placeholder="Brembo")
            unit_price = st.number_input("Unit Price ($) *", min_value=0.01, value=50.00, step=5.0)
            current_stock = st.number_input("Current Stock *", min_value=0, value=10, step=1)
            minimum_stock = st.number_input("Minimum Stock *", min_value=0, value=3, step=1)

            if st.form_submit_button("Add Part", use_container_width=True):
                clean_code = part_code.strip().upper()
                if not clean_code or not part_name.strip() or not producer.strip():
                    st.warning("Part Code, Part Name, and Producer are required.")
                else:
                    try:
                        execute_action(
                            """
                            INSERT INTO vehicle_parts (
                                part_code, part_name, producer, unit_price, current_stock, minimum_stock
                            )
                            VALUES (%s, %s, %s, %s, %s, %s);
                            """,
                            (
                                clean_code,
                                part_name.strip(),
                                producer.strip(),
                                float(unit_price),
                                int(current_stock),
                                int(minimum_stock),
                            ),
                        )
                        st.success("Part added to inventory.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err)

    # --- UPDATE / DELETE Part ---
    with col_edit:
        st.markdown("#### Edit or Delete Part")
        if parts_df.empty:
            st.info("No parts available to edit.")
            return

        part_options = {
            f"{r['part_code']} — {r['part_name']} ({r['producer']}) | Stock: {int(r['current_stock'])}": int(
                r["part_id"]
            )
            for _, r in parts_df.iterrows()
        }
        selected_label = st.selectbox("Select Part", list(part_options.keys()), key="edit_part_select")
        selected_id = part_options[selected_label]
        p_row = parts_df[parts_df["part_id"] == selected_id].iloc[0]

        with st.form(f"edit_part_form_{selected_id}"):
            upd_code = st.text_input("Part Code *", value=p_row["part_code"])
            upd_name = st.text_input("Part Name *", value=p_row["part_name"])
            upd_producer = st.text_input("Producer *", value=p_row["producer"])
            upd_price = st.number_input(
                "Unit Price ($) *", min_value=0.01, value=float(p_row["unit_price"]), step=5.0
            )
            upd_stock = st.number_input(
                "Current Stock *", min_value=0, value=int(p_row["current_stock"]), step=1
            )
            upd_min_stock = st.number_input(
                "Minimum Stock *", min_value=0, value=int(p_row["minimum_stock"]), step=1
            )

            btn_upd, btn_del = st.columns(2)
            update_clicked = btn_upd.form_submit_button("Save Changes", use_container_width=True)
            delete_clicked = btn_del.form_submit_button("Delete Part", use_container_width=True)

            if update_clicked:
                clean_code = upd_code.strip().upper()
                if not clean_code or not upd_name.strip() or not upd_producer.strip():
                    st.warning("Part Code, Part Name, and Producer are required.")
                else:
                    try:
                        execute_action(
                            """
                            UPDATE vehicle_parts
                            SET part_code = %s,
                                part_name = %s,
                                producer = %s,
                                unit_price = %s,
                                current_stock = %s,
                                minimum_stock = %s
                            WHERE part_id = %s;
                            """,
                            (
                                clean_code,
                                upd_name.strip(),
                                upd_producer.strip(),
                                float(upd_price),
                                int(upd_stock),
                                int(upd_min_stock),
                                selected_id,
                            ),
                        )
                        st.success("Part updated successfully.")
                        st.rerun()
                    except psycopg2.Error as err:
                        _handle_db_error(err)

            if delete_clicked:
                try:
                    execute_action("DELETE FROM vehicle_parts WHERE part_id = %s;", (selected_id,))
                    st.success("Part deleted from inventory.")
                    st.rerun()
                except psycopg2.Error as err:
                    _handle_db_error(err)


def _render_dead_stock_tab() -> None:
    # --- Complex Query 2 ---
    st.subheader("Dead Stock Analysis")
    st.caption(
        "Identifies inventory parts not used on any non-cancelled work order since the selected date "
        "and computes the capital tied up in stock."
    )

    since_date = st.date_input("Unused Since Date", value=date(2026, 9, 1), key="cq2_since_date")
    dead_df = run_query(COMPLEX_Q2_DEAD_STOCK, (since_date,))

    if dead_df.empty:
        st.success(f"No dead stock found — every inventory part has been used since {since_date}.")
        return

    total_blocked = float(dead_df["Blocked Value"].sum())
    c1, c2 = st.columns(2)
    c1.metric("Unused Parts Count", len(dead_df))
    c2.metric("Total Blocked Capital", f"${total_blocked:,.2f}")

    st.dataframe(dead_df, use_container_width=True, hide_index=True)

    st.markdown("#### Blocked Capital by Part")
    chart_df = dead_df[["Part Name", "Blocked Value"]].copy()
    chart_df["Blocked Value"] = chart_df["Blocked Value"].astype(float)
    st.bar_chart(chart_df.set_index("Part Name"), horizontal=True)


def render() -> None:
    st.title("📦 Inventory & Parts Management")
    tab_catalog, tab_dead_stock = st.tabs(["Parts Catalog & Stock", "Dead Stock Analysis"])

    with tab_catalog:
        _render_inventory_tab()
    with tab_dead_stock:
        _render_dead_stock_tab()