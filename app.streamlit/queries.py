"""Parameterized SQL queries (6 Simple + 4 Complex) for the Car Service application."""

# ============================================================================
# SIMPLE QUERIES
# ============================================================================

# SIMPLE QUERY 1: Vehicle Service History
SIMPLE_Q1_VEHICLE_HISTORY = """
WITH cars_clients AS (
    SELECT v.vehicle_id, v.license_plate_number, v.brand, v.model, c.first_name, c.surname
    FROM vehicles v
    JOIN clients c ON v.client_id = c.client_id
)
SELECT
    cc.license_plate_number AS "License Plate",
    cc.brand AS "Brand",
    cc.model AS "Model",
    cc.first_name AS "Client First Name",
    cc.surname AS "Client Surname",
    o.checkin_date AS "Check-in Date",
    o.checkout_date AS "Check-out Date",
    o.odometer AS "Odometer (km)"
FROM cars_clients cc
JOIN orders o ON cc.vehicle_id = o.vehicle_id
WHERE cc.license_plate_number = %s
ORDER BY o.checkin_date DESC;
"""

# SIMPLE QUERY 2: Work Orders & Assigned Mechanics by Status
SIMPLE_Q2_ORDERS_BY_STATUS = """
SELECT
    v.license_plate_number AS "License Plate",
    v.brand AS "Brand",
    v.model AS "Model",
    o.checkin_date AS "Check-in Date",
    s.service_name AS "Service",
    s.service_category AS "Category",
    m.first_name AS "Mechanic First Name",
    m.surname AS "Mechanic Surname",
    os.hours_worked AS "Hours Worked",
    os.labor_cost_applied AS "Labor Cost",
    o.status AS "Status"
FROM orders_services os
JOIN orders o ON os.order_id = o.order_id
JOIN services s ON os.service_id = s.service_id
JOIN mechanics m ON os.mechanic_id = m.mechanic_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
WHERE o.status = %s
ORDER BY o.checkin_date DESC;
"""

# SIMPLE QUERY 3: Parts Consumption Within a Date Range
SIMPLE_Q3_PARTS_CONSUMPTION = """
SELECT
    o.checkin_date AS "Check-in Date",
    v.license_plate_number AS "License Plate",
    vp.part_code AS "Part Code",
    vp.part_name AS "Part Name",
    vp.producer AS "Producer",
    op.quantity AS "Quantity",
    op.unit_price_applied AS "Unit Price Applied",
    (op.quantity * op.unit_price_applied) AS "Parts Cost"
FROM orders_parts op
JOIN vehicle_parts vp ON op.part_id = vp.part_id
JOIN orders o ON op.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
WHERE o.checkin_date BETWEEN %s AND %s
  AND o.status != 'Cancelled'
ORDER BY o.checkin_date DESC, v.license_plate_number, vp.part_name;
"""

# SIMPLE QUERY 4: Invoices Filtered by Payment Status & Method
SIMPLE_Q4_INVOICES_FILTERED = """
SELECT
    i.serial_number AS "Invoice Serial",
    i.issue_date AS "Issue Date",
    c.first_name AS "Client First Name",
    c.surname AS "Client Surname",
    c.phone_number AS "Phone",
    v.license_plate_number AS "License Plate",
    v.brand AS "Brand",
    v.model AS "Model",
    i.payment_method AS "Payment Method",
    i.vat_rate AS "VAT RATE",
    i.payment_status AS "Payment Status"
FROM invoices i
JOIN orders o ON i.order_id = o.order_id
JOIN vehicles v ON o.vehicle_id = v.vehicle_id
JOIN clients c ON v.client_id = c.client_id
WHERE i.payment_status = %s
  AND i.payment_method = %s
ORDER BY i.issue_date DESC, i.serial_number;
"""

# SIMPLE QUERY 5: Active Mechanics' Work by Service Category
SIMPLE_Q5_ACTIVE_MECHANICS_WORK = """
SELECT
    m.first_name AS "Mechanic First Name",
    m.surname AS "Mechanic Surname",
    m.specialization AS "Specialization",
    m.hourly_rate AS "Hourly Rate",
    s.service_name AS "Service",
    o.checkin_date AS "Check-in Date",
    os.hours_worked AS "Hours Worked",
    os.labor_cost_applied AS "Labor Cost"
FROM orders_services os
JOIN mechanics m ON os.mechanic_id = m.mechanic_id
JOIN orders o ON os.order_id = o.order_id
JOIN services s ON os.service_id = s.service_id
WHERE m.active = TRUE
  AND s.service_category = %s
ORDER BY o.checkin_date DESC;
"""

# SIMPLE QUERY 6: Recently Registered Clients & Their Vehicles (LEFT JOIN)
SIMPLE_Q6_RECENT_CLIENTS_FLEET = """
SELECT
    c.first_name AS "Client First Name",
    c.surname AS "Client Surname",
    c.phone_number AS "Phone",
    COALESCE(c.email, 'N/A') AS "Email",
    c.register_date AS "Registered On",
    v.license_plate_number AS "License Plate",
    v.brand AS "Brand",
    v.model AS "Model",
    v.fabrication_year AS "Year",
    v.fuel AS "Fuel"
FROM clients c
LEFT JOIN vehicles v ON c.client_id = v.client_id
WHERE c.register_date >= %s
ORDER BY c.register_date DESC, c.surname ASC;
"""

# ============================================================================
# COMPLEX QUERIES
# ============================================================================

# COMPLEX QUERY 1: High-Labor Orders Above Service Average
COMPLEX_Q1_HIGH_LABOR_ORDERS = """
WITH total_labor_costs AS (
    SELECT
        order_id,
        COUNT(service_id) AS n_services,
        SUM(labor_cost_applied) AS total_labor_cost
    FROM orders_services
    GROUP BY order_id
),
average_labor_cost AS (
    SELECT AVG(total_labor_cost) AS avg_labor
    FROM total_labor_costs
)
SELECT
    v.license_plate_number AS "License Plate",
    v.brand AS "Brand",
    v.model AS "Model",
    c.first_name AS "Client First Name",
    c.surname AS "Client Surname",
    o.checkin_date AS "Check-in Date",
    o.status AS "Status",
    t.n_services AS "Services Count",
    t.total_labor_cost AS "Total Labor Cost"
FROM vehicles v
JOIN clients c ON v.client_id = c.client_id
JOIN orders o ON v.vehicle_id = o.vehicle_id
JOIN total_labor_costs t ON t.order_id = o.order_id
WHERE t.total_labor_cost >= (SELECT avg_labor FROM average_labor_cost) * (1 + 1.0 * %s / 100)
ORDER BY t.total_labor_cost DESC, o.checkin_date DESC;
"""

# COMPLEX QUERY 2: Dead Stock Analysis (Correlated Subquery with NOT EXISTS)
COMPLEX_Q2_DEAD_STOCK = """
WITH parts_used_recently AS (
    SELECT DISTINCT op.part_id
    FROM orders_parts op
    JOIN orders o ON op.order_id = o.order_id
    WHERE o.checkin_date >= %s
      AND o.status != 'Cancelled'
)
SELECT
    vp.part_code AS "Part Code",
    vp.part_name AS "Part Name",
    vp.producer AS "Producer",
    vp.unit_price AS "Unit Price",
    vp.current_stock AS "Current Stock",
    vp.minimum_stock AS "Min Stock",
    (vp.current_stock * vp.unit_price) AS "Blocked Value"
FROM vehicle_parts vp
WHERE NOT EXISTS (
    SELECT 1
    FROM parts_used_recently pur
    WHERE pur.part_id = vp.part_id
)
ORDER BY "Blocked Value" DESC, vp.part_code ASC;
"""

# COMPLEX QUERY 3: Client Spending Ranking (Labor + Parts + VAT)
COMPLEX_Q3_CLIENT_SPENDING = """
WITH order_labor AS (
    SELECT order_id, SUM(labor_cost_applied) AS labor_cost_per_order
    FROM orders_services
    GROUP BY order_id
),
order_parts AS (
    SELECT order_id, SUM(quantity * unit_price_applied) AS part_cost_per_order
    FROM orders_parts
    GROUP BY order_id
),
invoices_complete AS (
    SELECT
        i.invoice_id,
        i.vat_rate,
        c.client_id,
        c.first_name,
        c.surname,
        c.phone_number,
        COALESCE(ol.labor_cost_per_order, 0) AS labor_cost_per_order,
        COALESCE(op.part_cost_per_order, 0) AS part_cost_per_order
    FROM invoices i
    JOIN orders o ON i.order_id = o.order_id
    JOIN vehicles v ON o.vehicle_id = v.vehicle_id
    JOIN clients c ON v.client_id = c.client_id
    LEFT JOIN order_labor ol ON o.order_id = ol.order_id
    LEFT JOIN order_parts op ON o.order_id = op.order_id
)
SELECT
    first_name AS "Client First Name",
    surname AS "Client Surname",
    phone_number AS "Phone",
    COUNT(DISTINCT invoice_id) AS "Invoices Count",
    SUM(labor_cost_per_order) AS "Total Labor",
    SUM(part_cost_per_order) AS "Total Parts",
    ROUND(SUM((labor_cost_per_order + part_cost_per_order) * (1 + vat_rate / 100.0)), 2) AS "Total Spent (incl. VAT)"
FROM invoices_complete
GROUP BY client_id, first_name, surname, phone_number
HAVING SUM((labor_cost_per_order + part_cost_per_order) * (1 + vat_rate / 100.0)) >= %s
ORDER BY "Total Spent (incl. VAT)" DESC, surname ASC;
"""

# COMPLEX QUERY 4: Mechanic Performance by Vehicle Fuel Type
COMPLEX_Q4_MECHANIC_FUEL_PERF = """
WITH mechanics_complete AS (
    SELECT
        m.mechanic_id,
        m.first_name AS mechanic_first_name,
        m.surname AS mechanic_surname,
        m.specialization,
        m.active,
        os.service_id,
        os.hours_worked,
        os.labor_cost_applied,
        v.fuel
    FROM mechanics m
    JOIN orders_services os ON m.mechanic_id = os.mechanic_id
    JOIN orders o ON os.order_id = o.order_id
    JOIN vehicles v ON o.vehicle_id = v.vehicle_id
    WHERE o.status != 'Cancelled'
)
SELECT
    mechanic_first_name AS "Mechanic First Name",
    mechanic_surname AS "Mechanic Surname",
    specialization AS "Specialization",
    active AS "Active",
    COUNT(service_id) AS "Services Completed",
    SUM(hours_worked) AS "Total Hours",
    SUM(labor_cost_applied) AS "Total Labor Revenue"
FROM mechanics_complete
WHERE fuel = %s
GROUP BY mechanic_id, mechanic_first_name, mechanic_surname, specialization, active
HAVING SUM(hours_worked) >= %s
ORDER BY "Total Labor Revenue" DESC, "Total Hours" DESC;
"""