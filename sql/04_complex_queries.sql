-- ============================================================================
-- COMPLEX QUERY 1: High-Labor Orders Above Service Average
-- Purpose: Identifies work orders whose total labor cost exceeds the workshop's
--          per-order average by at least a chosen percentage threshold.
-- SQL Concepts: CTEs, GROUP BY, Aggregate Functions (COUNT, SUM, AVG), Scalar Subquery
-- Streamlit UI: "Analytics & Reports" tab | Widget: st.slider (0% - 100%)
-- Variable Parameter: percentage threshold (replace 50 with %s in Python)
-- ============================================================================


WITH total_labor_costs AS (
SELECT order_id, COUNT(service_id) AS n_services, SUM(labor_cost_applied) AS total_labor_cost
FROM orders_services
GROUP BY order_id
), average_labor_cost AS(
SELECT AVG(total_labor_cost) AS avg_labor
FROM total_labor_costs
)

SELECT v.license_plate_number, v.brand, v.model, c.first_name AS client_first_name, c.surname AS client_surname, o.checkin_date, o.status, t.n_services, t.total_labor_cost
FROM vehicles v
JOIN clients c ON v.client_id = c.client_id
JOIN orders o ON v.vehicle_id = o.vehicle_id
JOIN total_labor_costs t ON t.order_id = o.order_id
WHERE t.total_labor_cost >= (SELECT avg_labor FROM average_labor_cost)*(1 + 1.0*50/100) -- PARAM: %s (pct_above_avg)
ORDER BY t.total_labor_cost DESC, o.checkin_date DESC;


-- ============================================================================
-- COMPLEX QUERY 2: Dead Stock Analysis (Unused Parts Since a Given Date)
-- Purpose: Identifies inventory parts with no usage on non-cancelled orders since
--          a selected date and calculates the capital tied up in stock.
-- SQL Concepts: CTE, Subquery with NOT IN (or correlated NOT EXISTS), Computed Column
-- Streamlit UI: "Inventory & Parts" tab | Widget: st.date_input (since_date)
-- Variable Parameter: o.checkin_date (replace test date with %s in Python)
-- ============================================================================

WITH parts_used_recently AS(
SELECT op.part_id
FROM orders_parts op
JOIN orders o
ON op.order_id = o.order_id
WHERE o.checkin_date >= '2026-11-01' -- PARAM: %s (since_date)
AND o.status != 'Cancelled'
)

SELECT part_code, part_name, producer, unit_price, current_stock, minimum_stock, (current_stock*unit_price) AS blocked_value
FROM vehicle_parts 
WHERE part_id NOT IN (SELECT part_id FROM parts_used_recently)
ORDER BY blocked_value DESC, part_code ASC;



-- ============================================================================
-- COMPLEX QUERY 3: Client Spending Ranking (Labor + Parts + VAT)
-- Purpose: Aggregates invoiced labor, parts, and VAT-inclusive totals per client
--          without Cartesian multiplication, filtered by a minimum spending threshold.
-- SQL Concepts: Multiple CTEs (separate order-level aggregations), LEFT JOIN,
--               COALESCE, GROUP BY, HAVING, Aggregate Functions (COUNT, SUM)
-- Streamlit UI: "Analytics & Reports" tab | Widget: st.number_input / st.slider (min_total_spent)
-- Variable Parameter: min_total_spent (replace 1000 with %s in Python)
-- ============================================================================



WITH order_labor AS(

SELECT order_id, SUM(labor_cost_applied) AS labor_cost_per_order
FROM orders_services
GROUP BY order_id
), order_parts AS(

SELECT order_id, SUM(quantity*unit_price_applied) AS part_cost_per_order
FROM orders_parts
GROUP BY order_id
), invoices_complete AS(

SELECT c.client_id, i.invoice_id, i.vat_rate, c.first_name, c.surname, c.phone_number, COALESCE(ol.labor_cost_per_order,0) AS labor_cost_per_order, COALESCE(op.part_cost_per_order,0) AS part_cost_per_order
FROM invoices i
JOIN orders o ON i.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
JOIN clients c ON v.client_id = c.client_id
LEFT JOIN order_labor ol ON o.order_id = ol.order_id
LEFT JOIN order_parts op ON o.order_id = op.order_id
)

SELECT first_name AS client_first_name, surname AS client_surname, phone_number, COUNT(DISTINCT invoice_id) AS n_invoices, SUM(labor_cost_per_order) AS total_labor_cost, SUM(part_cost_per_order) AS total_part_cost, ROUND(SUM( (labor_cost_per_order + part_cost_per_order)*(1+vat_rate/100.0) ),2) AS total_cost 
FROM invoices_complete
GROUP BY client_id,first_name, surname, phone_number
HAVING SUM((labor_cost_per_order + part_cost_per_order) * (1 + vat_rate / 100.0)) >= 1000 -- PARAM: %s (min_total_spent)
ORDER BY total_cost DESC, surname ASC;


-- ============================================================================
-- COMPLEX QUERY 4: Mechanic Performance by Vehicle Fuel Type
-- Purpose: Aggregates services performed, hours worked, and labor revenue per
--          mechanic on vehicles of a selected fuel type, above a minimum hour threshold.
-- SQL Concepts: Uncorrelated Subquery (IN), GROUP BY, Aggregate Functions (COUNT, SUM), HAVING
-- Streamlit UI: "Analytics & Reports" tab | Widgets: st.selectbox (fuel), st.slider (min_hours)
-- Variable Parameters: v.fuel, min_hours (replace test values with %s, %s in Python)
-- ============================================================================


WITH mechanics_complete AS(

SELECT m.mechanic_id, m.first_name AS mechanic_first_name, m.surname AS mechanic_surname, m.specialization, m.active, os.service_id, os.hours_worked, os.labor_cost_applied, v.fuel
FROM mechanics m
JOIN orders_services os ON m.mechanic_id = os.mechanic_id
JOIN orders o ON os.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
WHERE o.status != 'Cancelled'
)

SELECT mechanic_first_name, mechanic_surname, specialization, active, COUNT(service_id) AS n_services_done, SUM(hours_worked) AS total_hours_worked, SUM(labor_cost_applied) AS total_labor_generated
FROM mechanics_complete
WHERE fuel = 'Diesel' -- PARAM: %s (selected_fuel)
GROUP BY mechanic_id, mechanic_first_name, mechanic_surname, specialization, active
HAVING SUM(hours_worked) >= 3 -- PARAM: %s (min_hours)
ORDER BY total_labor_generated DESC
