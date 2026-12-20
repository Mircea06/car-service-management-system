-- ============================================================================
-- SIMPLE QUERY 1: Vehicle Service History
-- Purpose: Displays owner details and chronological service orders for a vehicle.
-- Streamlit UI: "Vehicle History" tab | Widget: st.selectbox (license plates)
-- Variable Parameter: license_plate_number (replace test value with %s in Python)
-- ============================================================================

WITH cars_clients AS(
SELECT v.vehicle_id, v.license_plate_number, v.brand, v.model, c.first_name, c.surname
FROM vehicles v
JOIN clients c
ON v.client_id = c.client_id
)

SELECT cc.license_plate_number, cc.brand, cc.model, cc.first_name, cc.surname, o.checkin_date, o.checkout_date, o.odometer
FROM cars_clients cc
JOIN orders o
ON cc.vehicle_id = o.vehicle_id
WHERE cc.license_plate_number = 'CA-482-KLM' -- PARAM: %s (selected_plate)
ORDER BY o.checkin_date DESC;

-- ============================================================================
-- SIMPLE QUERY 2: Work Orders & Assigned Mechanics by Status
-- Purpose: Lists vehicles, performed services, and assigned mechanics for a given order status.
-- Streamlit UI: "Work Orders" tab | Widget: st.selectbox (order statuses)
-- Variable Parameter: o.status (replace test value with %s in Python)
-- ============================================================================

SELECT v.license_plate_number, v.brand, v.model, o.checkin_date, s.service_name, s.service_category, m.first_name AS mechanic_first_name, m.surname AS mechanic_surname, os.hours_worked, os.labor_cost_applied, o.status
FROM orders_services os JOIN orders o ON os.order_id = o.order_id 
JOIN services s ON os.service_id = s.service_id 
JOIN mechanics m ON os.mechanic_id = m.mechanic_id 
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
WHERE o.status = 'Waiting for Parts' -- PARAM: %s (selected_status)
ORDER BY o.checkin_date DESC;


-- ============================================================================
-- SIMPLE QUERY 3: Parts Consumption Within a Date Range
-- Purpose: Lists parts used on non-cancelled orders and line costs between two dates.
-- Streamlit UI: "Inventory & Parts" tab | Widgets: st.date_input (start_date, end_date)
-- Variable Parameters: start_date, end_date (replace test values with %s, %s in Python)
-- ============================================================================

SELECT o.checkin_date, v.license_plate_number, vp.part_code, vp.part_name, vp.producer, op.quantity, op.unit_price_applied, (op.quantity * op.unit_price_applied) AS parts_cost
FROM orders_parts op 
JOIN vehicle_parts vp ON op.part_id = vp.part_id
JOIN orders o ON op.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
WHERE o.checkin_date BETWEEN '2026-01-01' AND '2026-06-30' -- PARAM: %s (start_date), %s (end_date)
AND o.status != 'Cancelled'
ORDER BY o.checkin_date DESC, v.license_plate_number, vp.part_name;


-- ============================================================================
-- SIMPLE QUERY 4: Invoices Filtered by Payment Status & Method
-- Purpose: Displays invoice, client, and vehicle details filtered by payment status and method.
-- Streamlit UI: "Invoices & Billing" tab | Widgets: st.selectbox (payment_status, payment_method)
-- Variable Parameters: i.payment_status, i.payment_method (replace test values with %s, %s in Python)
-- ============================================================================


SELECT i.serial_number, i.issue_date, c.first_name AS client_first_name, c.surname AS client_surname, c.phone_number, v.license_plate_number, v.brand, v.model, i.payment_method, i.vat_rate, i.payment_status
FROM invoices i
JOIN orders o ON i.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
JOIN clients c ON v.client_id = c.client_id
WHERE i.payment_status = 'Unpaid' -- PARAM: %s (selected_payment_status)
AND i.payment_method = 'Bank Transfer' -- PARAM: %s (selected_payment_method)
ORDER BY i.issue_date DESC, i.serial_number;



-- ============================================================================
-- SIMPLE QUERY 5: Active Mechanics' Work by Service Category
-- Purpose: Lists services performed by active mechanics for a selected service category.
-- Streamlit UI: "Mechanics & Services" tab | Widget: st.selectbox (service categories)
-- Variable Parameter: s.service_category (replace test value with %s in Python)
-- ============================================================================

SELECT m.first_name AS mechanic_first_name, m.surname AS mechanic_surname, m.specialization, m.hourly_rate, s.service_name, o.checkin_date, os.hours_worked, os.labor_cost_applied
FROM orders_services os
JOIN mechanics m ON os.mechanic_id = m.mechanic_id
JOIN orders o ON os.order_id = o.order_id
JOIN services s ON os.service_id = s.service_id
WHERE m.active = TRUE
AND s.service_category = 'Engine' -- PARAM: %s (selected_category)
ORDER BY o.checkin_date DESC;


-- ============================================================================
-- SIMPLE QUERY 6: Recently Registered Clients & Their Vehicles (LEFT JOIN)
-- Purpose: Lists all clients registered since a given date alongside their vehicles,
--          including clients without any registered vehicles.
-- Streamlit UI: "Clients & Fleet" tab | Widget: st.date_input (register_date)
-- Variable Parameter: c.register_date (replace test value with %s in Python)
-- ============================================================================

SELECT c.first_name AS client_first_name, c.surname AS client_surname, c.phone_number, COALESCE(c.email, 'N/A') AS email, c.register_date, v.license_plate_number, v.brand, v.model, v.fabrication_year, v.fuel
FROM clients c
LEFT JOIN vehicles v
ON c.client_id = v.client_id 
WHERE c.register_date >= '2026-01-01' -- PARAM: %s (min_register_date)
ORDER BY c.register_date DESC, c.surname ASC;


