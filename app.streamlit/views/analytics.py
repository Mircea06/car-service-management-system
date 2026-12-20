import pandas as pd
import streamlit as st
from db import run_query
from queries import (
    COMPLEX_Q1_HIGH_LABOR_ORDERS,
    COMPLEX_Q3_CLIENT_SPENDING,
    COMPLEX_Q4_MECHANIC_FUEL_PERF,
)

FUEL_OPTIONS = ["Petrol", "Diesel", "Hybrid", "Electric", "LPG"]


def _render_high_labor_tab() -> None:
    # --- Complex Query 1 ---
    st.subheader("High-Labor Work Orders Above Average")
    st.caption(
        "Identifies work orders whose total labor cost exceeds the workshop average by at least "
        "the selected percentage margin."
    )

    avg_df = run_query(
        """
        SELECT AVG(order_labor) AS avg_labor
        FROM (
            SELECT SUM(labor_cost_applied) AS order_labor
            FROM orders_services
            GROUP BY order_id
        ) sub;
        """
    )
    raw_avg = avg_df["avg_labor"].iloc[0] if not avg_df.empty else None
    avg_labor = float(raw_avg) if raw_avg is not None and not pd.isna(raw_avg) else 0.0

    margin_pct = st.slider(
        "Minimum Percentage Above Workshop Average (%)",
        min_value=0,
        max_value=150,
        value=20,
        step=5,
        key="cq1_margin_pct",
    )
    threshold_val = avg_labor * (1.0 + margin_pct / 100.0)

    q1_df = run_query(COMPLEX_Q1_HIGH_LABOR_ORDERS, (margin_pct,))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Workshop Avg Labor / Order", f"${avg_labor:,.2f}")
    c2.metric(f"Active Threshold (+{margin_pct}%)", f"${threshold_val:,.2f}")
    c3.metric("Matching Orders", len(q1_df))
    top_labor = float(q1_df["Total Labor Cost"].max()) if not q1_df.empty else 0.0
    c4.metric("Highest Order Labor", f"${top_labor:,.2f}")

    if q1_df.empty:
        st.info(
            f"No work orders exceed the workshop average by at least {margin_pct}% "
            f"(threshold: ${threshold_val:,.2f})."
        )
        return

    st.dataframe(q1_df, use_container_width=True, hide_index=True)

    st.markdown("#### Total Labor Cost by Qualifying Order")
    chart_df = q1_df.copy()
    chart_df["Order Label"] = (
        chart_df["License Plate"].astype(str)
        + " ("
        + chart_df["Check-in Date"].astype(str)
        + ")"
    )
    chart_df["Total Labor Cost"] = chart_df["Total Labor Cost"].astype(float)
    st.bar_chart(chart_df.set_index("Order Label")[["Total Labor Cost"]], horizontal=True)


def _render_client_spending_tab() -> None:
    # --- Complex Query 3 ---
    st.subheader("Client Spending Ranking — Labor + Parts + VAT")
    st.caption(
        "Aggregates invoiced labor, parts, and VAT-inclusive totals per client without Cartesian "
        "multiplication, filtered by a minimum spending threshold."
    )

    min_spent = st.number_input(
        "Minimum Total Spent incl. VAT ($)",
        min_value=0.0,
        value=1000.0,
        step=100.0,
        key="cq3_min_spent",
    )

    q3_df = run_query(COMPLEX_Q3_CLIENT_SPENDING, (float(min_spent),))

    if q3_df.empty:
        st.info(f"No clients have invoiced spending of at least ${min_spent:,.2f}.")
        return

    total_rev = float(q3_df["Total Spent (incl. VAT)"].sum())
    total_inv = int(q3_df["Invoices Count"].sum())
    top_client = f"{q3_df['Client First Name'].iloc[0]} {q3_df['Client Surname'].iloc[0]}"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Qualifying Clients", len(q3_df))
    c2.metric("Combined Revenue (incl. VAT)", f"${total_rev:,.2f}")
    c3.metric("Invoices Covered", total_inv)
    c4.metric("Top Spending Client", top_client)

    st.dataframe(q3_df, use_container_width=True, hide_index=True)

    st.markdown("#### Net Spending Breakdown by Client (Labor vs. Parts, excl. VAT)")
    chart_df = q3_df.copy()
    chart_df["Client"] = (
        chart_df["Client First Name"].astype(str) + " " + chart_df["Client Surname"].astype(str)
    )
    chart_df["Total Labor"] = chart_df["Total Labor"].astype(float)
    chart_df["Total Parts"] = chart_df["Total Parts"].astype(float)
    st.bar_chart(
        chart_df.set_index("Client")[["Total Labor", "Total Parts"]],
        horizontal=True,
    )


def _render_mechanic_fuel_tab() -> None:
    # --- Complex Query 4 ---
    st.subheader("Mechanic Performance by Vehicle Fuel Type")
    st.caption(
        "Evaluates mechanic output (services completed, hours worked, and labor revenue) on "
        "non-cancelled work orders for a selected vehicle fuel type above a minimum hours threshold."
    )

    c_fuel, c_hours = st.columns(2)
    selected_fuel = c_fuel.selectbox("Vehicle Fuel Type", FUEL_OPTIONS, index=1, key="cq4_fuel")
    min_hours = c_hours.slider(
        "Minimum Hours Worked",
        min_value=0.0,
        max_value=20.0,
        value=3.0,
        step=0.5,
        key="cq4_min_hours",
    )

    q4_df = run_query(COMPLEX_Q4_MECHANIC_FUEL_PERF, (selected_fuel, float(min_hours)))

    if q4_df.empty:
        st.info(
            f"No mechanics logged at least {min_hours:.1f} hour(s) on '{selected_fuel}' vehicles."
        )
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Qualifying Mechanics", len(q4_df))
    c2.metric("Services Completed", int(q4_df["Services Completed"].sum()))
    c3.metric("Total Hours Worked", f"{float(q4_df['Total Hours'].sum()):.2f} h")
    c4.metric("Total Labor Revenue", f"${float(q4_df['Total Labor Revenue'].sum()):,.2f}")

    st.dataframe(q4_df, use_container_width=True, hide_index=True)

    st.markdown(f"#### Labor Revenue by Mechanic ({selected_fuel} Vehicles)")
    chart_df = q4_df.copy()
    chart_df["Mechanic"] = (
        chart_df["Mechanic First Name"].astype(str)
        + " "
        + chart_df["Mechanic Surname"].astype(str)
    )
    chart_df["Total Labor Revenue"] = chart_df["Total Labor Revenue"].astype(float)
    st.bar_chart(chart_df.set_index("Mechanic")[["Total Labor Revenue"]], horizontal=True)


def render() -> None:
    st.title("📈 Analytics & Executive Reports")
    tab_labor, tab_clients, tab_mechanics = st.tabs(
        ["High-Labor Orders", "Client Spending Ranking", "Mechanic Fuel Performance"]
    )

    with tab_labor:
        _render_high_labor_tab()
    with tab_clients:
        _render_client_spending_tab()
    with tab_mechanics:
        _render_mechanic_fuel_tab()