BEGIN;

-- Curatare tabele inainte de repopulare (permite rerularea scriptului oricand)
TRUNCATE TABLE
    invoices,
    orders_parts,
    orders_services,
    orders,
    vehicle_parts,
    services,
    mechanics,
    vehicles,
    clients
RESTART IDENTITY CASCADE;

-- 1. Clients (12 clienti; client 11 fara email, client 12 fara vehicule)
INSERT INTO clients (client_id, first_name, surname, phone_number, email, register_date) VALUES
(1,  'James',     'Carter',    '+1-555-0101', 'james.carter@email.com',    '2025-02-14'),
(2,  'Emily',     'Bennett',   '+1-555-0102', 'emily.bennett@email.com',   '2025-03-22'),
(3,  'Michael',   'Brooks',    '+1-555-0103', 'michael.brooks@email.com',  '2025-05-10'),
(4,  'Sophia',    'Turner',    '+1-555-0104', 'sophia.turner@email.com',   '2025-06-18'),
(5,  'Daniel',    'Hayes',     '+1-555-0105', 'daniel.hayes@email.com',    '2025-08-05'),
(6,  'Olivia',    'Reed',      '+1-555-0106', 'olivia.reed@email.com',     '2025-09-12'),
(7,  'William',   'Foster',    '+1-555-0107', 'william.foster@email.com',  '2025-10-29'),
(8,  'Hannah',    'Collins',   '+1-555-0108', 'hannah.collins@email.com',  '2025-11-15'),
(9,  'Alexander', 'Ward',      '+1-555-0109', 'alex.ward@email.com',       '2026-01-08'),
(10, 'Chloe',     'Morgan',    '+1-555-0110', 'chloe.morgan@email.com',    '2026-03-04'),
(11, 'Nathan',    'Price',     '+1-555-0111', NULL,                        '2026-06-21'),
(12, 'Grace',     'Mitchell',  '+1-555-0112', 'grace.mitchell@email.com',  '2026-10-30');

-- 2. Vehicles (15 vehicule; clientii 1, 2, 4 au cate 2 masini; vehiculul 15 nu are inca comenzi)
INSERT INTO vehicles (vehicle_id, client_id, license_plate_number, vin, brand, model, fabrication_year, fuel) VALUES
(1,  1,  'CA-482-KLM', 'WVWZZZ1KZAM123451', 'Volkswagen',    'Golf 7',       2018, 'Diesel'),
(2,  1,  'CA-905-BTR', 'WBAPH5C55BA123452', 'BMW',           '320i',         2020, 'Petrol'),
(3,  2,  'NY-318-HVN', 'WAUZZZ8V4FA123453', 'Audi',          'A3',           2019, 'Petrol'),
(4,  2,  'NY-774-XPL', 'JTMRFREV5GJ123454', 'Toyota',        'RAV4',         2021, 'Hybrid'),
(5,  3,  'TX-612-EVR', '5YJ3E1EA8LF123455', 'Tesla',         'Model 3',      2022, 'Electric'),
(6,  4,  'FL-209-WDF', 'WF0FXXWPMF1234566', 'Ford',          'Focus',        2017, 'Diesel'),
(7,  4,  'FL-831-MCR', 'WDD2050041F123457', 'Mercedes-Benz', 'C220d',        2019, 'Diesel'),
(8,  5,  'IL-550-SKD', 'TMBJG7NE7H0123458', 'Skoda',         'Octavia',      2020, 'Diesel'),
(9,  6,  'WA-194-LPG', 'UU15SDAG560123459', 'Dacia',         'Duster',       2021, 'LPG'),
(10, 7,  'CO-743-HND', '1HGCV1F34JA123460', 'Honda',         'Civic',        2018, 'Petrol'),
(11, 8,  'MA-628-HYN', 'KMHD84LF9JU123461', 'Hyundai',       'Tucson',       2022, 'Hybrid'),
(12, 9,  'OR-305-RNL', 'VF1RFA00755123462', 'Renault',       'Megane',       2019, 'Petrol'),
(13, 10, 'AZ-917-VLV', 'YV1CZ592X81123463', 'Volvo',         'XC60',         2021, 'Diesel'),
(14, 10, 'AZ-441-MZD', 'JM1BPAMM5K1123464', 'Mazda',         'CX-5',         2020, 'Petrol'),
(15, 11, 'NV-882-BMW', 'WBA3A5C57DF123465', 'BMW',           '520d',         2023, 'Hybrid');

-- 3. Mechanics (6 mecanici; mecanicul 6 este inactiv)
INSERT INTO mechanics (mechanic_id, first_name, surname, specialization, phone_number, hourly_rate, employment_date, active) VALUES
(1, 'Robert',  'Miller',   'Engine & Transmission',   '+1-555-0201',  95.00, '2021-04-12', TRUE),
(2, 'David',   'Anderson', 'Diagnostics & Electrical', '+1-555-0202', 105.00, '2022-01-17', TRUE),
(3, 'Lucas',   'Wright',   'Brakes & Suspension',     '+1-555-0203',  85.00, '2022-09-05', TRUE),
(4, 'Ethan',   'Parker',   'General Maintenance',     '+1-555-0204',  75.00, '2023-06-19', TRUE),
(5, 'Noah',    'Evans',    'Hybrid & EV Systems',     '+1-555-0205', 120.00, '2024-02-01', TRUE),
(6, 'Thomas',  'Bell',     'AC & Climate Systems',    '+1-555-0206',  80.00, '2021-11-08', FALSE);

-- 4. Services (12 servicii din catalog)
INSERT INTO services (service_id, service_name, service_category, standard_price, estimated_duration_hours) VALUES
(1,  'Engine Oil & Filter Change',      'Maintenance', 120.00, 1.00),
(2,  'Front Brake Pads Replacement',    'Brakes',      180.00, 1.50),
(3,  'Rear Brake Discs & Pads Service', 'Brakes',      240.00, 2.00),
(4,  'OBD-II Full System Diagnostics',  'Electrical',  110.00, 1.00),
(5,  'Battery Replacement & Coding',    'Electrical',  140.00, 1.00),
(6,  'Timing Belt & Water Pump Kit',    'Engine',      580.00, 5.00),
(7,  'Clutch Kit Replacement',          'Engine',      640.00, 6.00),
(8,  'AC System Recharge & Leak Test',  'Climate',     160.00, 1.50),
(9,  'Wheel Alignment & Balancing',     'Suspension',  130.00, 1.00),
(10, 'Front Suspension Control Arms',   'Suspension',  290.00, 2.50),
(11, 'Spark Plugs Replacement',         'Maintenance', 150.00, 1.50),
(12, 'EV High-Voltage Battery Health Check', 'Electrical', 190.00, 1.50);

-- 5. Vehicle Parts (15 piese; piesele 2, 6, 10, 13 sunt la sau sub stocul minim; piesa 15 nefolosita)
INSERT INTO vehicle_parts (part_id, part_code, part_name, producer, unit_price, current_stock, minimum_stock) VALUES
(1,  'OIL-5W30-5L',   'Synthetic Engine Oil 5W-30 (5L)',  'Castrol',     58.00, 24,  8),
(2,  'BRK-PAD-FR01',  'Front Brake Pads Set',             'Brembo',      89.00,  3,  5), -- low stock
(3,  'FLT-OIL-004',   'Oil Filter Element',               'Mann-Filter', 16.50, 32, 10),
(4,  'BRK-DSC-RR02',  'Rear Ventilated Brake Discs Pair', 'ATE',        145.00,  9,  4),
(5,  'FLT-AIR-011',   'Engine Air Filter',                'Bosch',       24.00, 18,  6),
(6,  'TIM-KIT-088',   'Timing Belt & Water Pump Kit',     'Continental',265.00,  1,  3), -- low stock
(7,  'CLT-KIT-210',   'Complete Clutch Kit',              'LuK',        390.00,  4,  2),
(8,  'FLY-DMF-211',   'Dual-Mass Flywheel',               'Sachs',      460.00,  3,  2),
(9,  'SUS-ARM-045',   'Front Lower Control Arm',          'Lemforder',  115.00,  8,  4),
(10, 'BAT-AGM-70AH',  'AGM Start-Stop Battery 70Ah',      'Varta',      195.00,  0,  2), -- out of stock
(11, 'SPK-IRD-004',   'Iridium Spark Plugs (Set of 4)',   'NGK',         68.00, 14,  5),
(12, 'FLT-CAB-019',   'Activated Carbon Cabin Filter',    'Mann-Filter', 29.00, 16,  6),
(13, 'AC-CND-301',    'AC Condenser Unit',                'Nissens',    220.00,  2,  2), -- at minimum
(14, 'BRK-FLD-DOT4',  'DOT 4 Brake Fluid (1L)',           'ATE',         18.00, 19,  6),
(15, 'WPR-BLD-650',   'AeroTwin Wiper Blades Set',        'Bosch',       36.00, 12,  4); -- nefolosita inca

-- 6. Orders (18 comenzi in 2026: 12 Completed, 2 In Progress, 2 Waiting for Parts, 1 Scheduled, 1 Cancelled)
INSERT INTO orders (order_id, vehicle_id, checkin_date, checkout_date, odometer, issue_description, status) VALUES
(1,  1,  '2026-01-14', '2026-01-15', 112400, 'Scheduled 15,000 km maintenance and brake inspection.',         'Completed'),
(2,  2,  '2026-02-03', '2026-02-04',  84500, 'Squealing noise when braking and weak cold starts.',            'Completed'),
(3,  3,  '2026-02-19', '2026-02-20',  97300, 'Check Engine light illuminated; rough idling at cold start.',   'Completed'),
(4,  4,  '2026-04-06', '2026-04-06',  61200, 'Annual hybrid maintenance and knocking noise over bumps.',      'Completed'),
(5,  5,  '2026-04-22', '2026-04-23',  42800, 'EV battery diagnostics and front brake pad wear check.',        'Completed'),
(6,  7,  '2026-05-18', '2026-05-20', 143000, 'Preventive timing belt replacement and routine oil service.',   'Completed'),
(7,  6,  '2026-06-11', '2026-06-13', 168500, 'Clutch slipping in 4th and 5th gear under acceleration.',       'Completed'),
(8,  8,  '2026-07-08', '2026-07-09', 105600, 'AC blowing warm air; suspected condenser leak.',                'Completed'),
(9,  1,  '2026-09-10', '2026-09-11', 127150, 'Follow-up oil change, front brakes, and steering pull right.',  'Completed'),
(10, 9,  '2026-10-02', '2026-10-03',  73900, 'Rear brake vibration and cabin odor on ventilation.',           'Completed'),
(11, 4,  '2026-10-19', '2026-10-20',  74800, 'Routine maintenance, spark plugs, and brake fluid flush.',      'Completed'),
(12, 10, '2026-11-12', '2026-11-14', 119200, 'Car failed to start; rear brakes worn near wear indicator.',    'Completed'),
(13, 2,  '2026-11-24', NULL,          96200, 'Timing kit service and intermittent ABS sensor warning.',       'In Progress'),
(14, 11, '2026-11-25', NULL,          58400, 'Front suspension clunking and front brake pad replacement.',    'In Progress'),
(15, 7,  '2026-11-20', NULL,         156400, 'Heavy clutch pedal and vibration on takeoff; awaiting kit.',    'Waiting for Parts'),
(16, 12, '2026-11-22', NULL,          88900, 'AC pressure drop; waiting for replacement condenser delivery.', 'Waiting for Parts'),
(17, 13, '2026-12-02', NULL,          64100, 'Upcoming winter maintenance and oil change appointment.',       'Scheduled'),
(18, 14, '2026-08-15', '2026-08-15',  51300, 'Customer cancelled appointment before vehicle drop-off.',       'Cancelled');

-- 7. Orders <-> Services (manopera alocata mecanicilor; preturi usor mai mici pe comenzile din Q1)
INSERT INTO orders_services (order_id, service_id, mechanic_id, hours_worked, labor_cost_applied) VALUES
(1,  1,  4, 1.00, 110.00),
(1,  3,  3, 2.00, 225.00),
(2,  2,  3, 1.50, 170.00),
(2,  5,  2, 1.00, 135.00),
(3,  4,  2, 1.25, 110.00),
(3,  11, 4, 1.50, 145.00),
(4,  1,  5, 1.00, 120.00),
(4,  10, 3, 2.50, 290.00),
(5,  12, 5, 1.50, 190.00),
(5,  2,  3, 1.50, 180.00),
(6,  6,  1, 5.50, 580.00),
(6,  1,  4, 1.00, 120.00),
(7,  7,  1, 6.50, 660.00),
(7,  4,  2, 0.75,  95.00),
(8,  8,  6, 2.00, 160.00), -- executat de mecanicul 6 inainte sa devina inactiv
(8,  4,  2, 1.00, 110.00),
(9,  1,  4, 1.00, 120.00),
(9,  2,  3, 1.50, 180.00),
(9,  9,  3, 1.00, 130.00),
(10, 3,  3, 2.00, 240.00),
(10, 9,  4, 1.00, 130.00),
(11, 1,  5, 1.00, 120.00),
(11, 11, 5, 1.50, 150.00),
(12, 5,  2, 1.00, 140.00),
(12, 3,  3, 2.00, 240.00),
(13, 6,  1, 3.00, 580.00),
(13, 4,  2, 1.00, 110.00),
(14, 2,  3, 1.50, 180.00),
(14, 10, 3, 2.50, 290.00),
(15, 7,  1, 1.00, 640.00),
(16, 8,  2, 1.00, 160.00),
(17, 1,  4, 1.00, 120.00);

-- 8. Orders <-> Parts (piese consumate pe comenzi; preturi istorice pe comenzile vechi)
INSERT INTO orders_parts (order_id, part_id, quantity, unit_price_applied) VALUES
(1,  1,  1,  54.00),
(1,  3,  1,  15.50),
(1,  5,  1,  22.50),
(1,  4,  1, 140.00),
(2,  2,  1,  85.00),
(2,  10, 1, 185.00),
(3,  11, 1,  65.00),
(4,  1,  1,  56.00),
(4,  3,  1,  16.00),
(4,  9,  2, 112.00),
(5,  2,  1,  89.00),
(6,  6,  1, 260.00),
(6,  1,  1,  58.00),
(6,  3,  1,  16.50),
(7,  7,  1, 385.00),
(7,  8,  1, 450.00),
(8,  13, 1, 215.00),
(9,  1,  1,  58.00),
(9,  3,  1,  16.50),
(9,  2,  1,  89.00),
(9,  12, 1,  29.00),
(10, 4,  1, 145.00),
(10, 12, 1,  29.00),
(11, 1,  1,  58.00),
(11, 3,  1,  16.50),
(11, 11, 1,  68.00),
(11, 14, 1,  18.00),
(12, 10, 1, 195.00),
(12, 4,  1, 145.00),
(13, 6,  1, 265.00),
(14, 2,  1,  89.00),
(14, 9,  2, 115.00);

-- 9. Invoices (12 facturi pentru comenzile finalizate: 10 Paid, 2 Unpaid)
INSERT INTO invoices (invoice_id, order_id, serial_number, issue_date, vat_rate, payment_method, payment_status) VALUES
(1,  1,  'SRV-2026-0001', '2026-01-15', 19.00, 'Card',          'Paid'),
(2,  2,  'SRV-2026-0002', '2026-02-04', 19.00, 'Card',          'Paid'),
(3,  3,  'SRV-2026-0003', '2026-02-20', 19.00, 'Cash',          'Paid'),
(4,  4,  'SRV-2026-0004', '2026-04-06', 19.00, 'Card',          'Paid'),
(5,  5,  'SRV-2026-0005', '2026-04-23', 19.00, 'Bank Transfer', 'Paid'),
(6,  6,  'SRV-2026-0006', '2026-05-20', 19.00, 'Bank Transfer', 'Paid'),
(7,  7,  'SRV-2026-0007', '2026-06-13', 19.00, 'Card',          'Paid'),
(8,  8,  'SRV-2026-0008', '2026-07-09', 19.00, 'Cash',          'Paid'),
(9,  9,  'SRV-2026-0009', '2026-09-11', 19.00, 'Card',          'Paid'),
(10, 10, 'SRV-2026-0010', '2026-10-03', 19.00, 'Cash',          'Paid'),
(11, 11, 'SRV-2026-0011', '2026-10-20', 19.00, 'Bank Transfer', 'Unpaid'),
(12, 12, 'SRV-2026-0012', '2026-11-14', 19.00, 'Bank Transfer', 'Unpaid');

-- Sincronizare secvente IDENTITY dupa inserarile cu ID explicit
SELECT setval(pg_get_serial_sequence('clients',       'client_id'),   (SELECT COALESCE(MAX(client_id), 1)   FROM clients));
SELECT setval(pg_get_serial_sequence('vehicles',      'vehicle_id'),  (SELECT COALESCE(MAX(vehicle_id), 1)  FROM vehicles));
SELECT setval(pg_get_serial_sequence('mechanics',     'mechanic_id'), (SELECT COALESCE(MAX(mechanic_id), 1) FROM mechanics));
SELECT setval(pg_get_serial_sequence('orders',        'order_id'),    (SELECT COALESCE(MAX(order_id), 1)    FROM orders));
SELECT setval(pg_get_serial_sequence('services',      'service_id'),  (SELECT COALESCE(MAX(service_id), 1)  FROM services));
SELECT setval(pg_get_serial_sequence('vehicle_parts', 'part_id'),     (SELECT COALESCE(MAX(part_id), 1)     FROM vehicle_parts));
SELECT setval(pg_get_serial_sequence('invoices',      'invoice_id'),  (SELECT COALESCE(MAX(invoice_id), 1)  FROM invoices));

COMMIT;