# Car Service Management System

A full-stack automotive workshop management application built with **Python**, **Streamlit**, and **PostgreSQL**. The system models end-to-end workshop operations—client and fleet management, work order tracking, atomic parts inventory control, VAT-inclusive billing, and executive analytics—backed by a normalized 9-table relational database.

---

## Key Engineering Highlights

- **Normalized Relational Schema (3NF):** 9 tables covering `1:N`, `M:N`, and `1:1` relationships with strict `CHECK`, `UNIQUE`, and foreign key constraints, plus 6 explicit B-Tree indexes on foreign keys and high-selectivity filter columns.
- **ACID Atomic Inventory Control:** Attaching or removing parts from a work order executes inventory stock deduction/restoration (`UPDATE vehicle_parts ... WHERE current_stock >= %s`) and junction table writes inside a single PostgreSQL transaction (`commit` / `rollback`), preventing negative stock levels and partial updates.
- **Historical Price Snapshots:** Junction tables (`orders_services` and `orders_parts`) capture `labor_cost_applied` and `unit_price_applied` at execution time so future catalog price changes never alter historical invoices.
- **Cartesian-Safe Financial Aggregations:** Multi-CTE queries aggregate labor and parts costs independently per order before joining with `invoices`, avoiding row multiplication in revenue and client-spending calculations.
- **Referential Integrity & Soft Deletes:** `ON DELETE RESTRICT` protects historical clients, vehicles, parts, mechanics, and invoiced orders from accidental deletion; `ON DELETE CASCADE` cleans up line items for uninvoiced draft orders; mechanics support soft deactivation (`active = FALSE`).
- **SQL Injection & Auth Hardening:** All database queries use `psycopg2` parameterized statements (`%s`), PostgreSQL constraint errors (`23505`, `23503`, `23514`, `22003`) are mapped to user-friendly UI messages, and login validation uses constant-time comparison (`hmac.compare_digest`).

---

## Interface Preview

### Workshop Dashboard
![Workshop Dashboard](assets/dashboard.png)

### Work Orders — Atomic Service & Parts Assignment
![Orders Assignments](assets/orders_assignments.png)

### Invoices & Billing (VAT-Inclusive Calculations)
![Invoices and Billing](assets/billing.png)

### Executive Analytics & Client Spending Ranking
![Executive Analytics](assets/analytics.png)

---

## Application Modules

| Module | Core Capabilities |
| :--- | :--- |
| **Workshop Dashboard** | Live KPIs (clients, fleet size, active work orders, low-stock alerts) and recent work order feed. |
| **Clients & Fleet** | Full CRUD for clients and vehicles (17-character VIN & fuel-type validation), chronological vehicle service history, and recent client acquisition report (`LEFT JOIN`). |
| **Orders & Repairs** | Work order lifecycle management (`Scheduled` → `In Progress` / `Waiting for Parts` → `Completed` / `Cancelled`), M:N service & part assignment with automatic stock deduction/restoration, status workload view, and parts consumption by date range. |
| **Mechanics & Services** | Mechanic directory with soft-delete support, service catalog CRUD, and active mechanic output by service category. |
| **Inventory & Parts** | Stock catalog with minimum-threshold alerts, inventory valuation KPIs, and **Dead Stock Analysis** (correlated `NOT EXISTS` query identifying unused parts and blocked capital). |
| **Invoices & Billing** | `1:1` invoice issuance exclusively for uninvoiced, non-cancelled orders, automated labor + parts + VAT computation, payment tracking, and filtered billing reports. |
| **Analytics & Reports** | Interactive executive reports with charts: **High-Labor Orders** above workshop average, **Client Spending Ranking** (Labor vs. Parts + VAT), and **Mechanic Performance by Vehicle Fuel Type**. |

---

## Database Architecture

### Schema Overview (9 Tables)

- **Core Entities:** `clients`, `vehicles`, `mechanics`, `services`, `vehicle_parts`
- **Operational & Financial Entities:** `orders`, `invoices` (`1:1` with `orders` via `UNIQUE(order_id)`)
- **M:N Junction Tables:** `orders_services` (composite PK `order_id, service_id`), `orders_parts` (composite PK `order_id, part_id`)

### Seed Dataset (`sql/02_seed.sql`)

Includes a realistic, idempotent workshop dataset (`TRUNCATE ... RESTART IDENTITY CASCADE` + sequence sync):

- 12 clients (including edge cases: missing optional email, client with no vehicles yet)
- 15 vehicles across all 5 fuel types (`Petrol`, `Diesel`, `Hybrid`, `Electric`, `LPG`)
- 6 mechanics (5 active, 1 inactive with historical work orders)
- 12 catalog services and 15 inventory parts (including low-stock, out-of-stock, and unused dead-stock items)
- 18 work orders across all 5 statuses, 32 service assignments, 32 part assignments, and 12 invoices

---

## Project Structure

```text
car-service-management-system/
├── sql/
│   ├── 01_schema.sql              # DDL: 9 tables, constraints, and B-Tree indexes
│   ├── 02_seed.sql                # Idempotent seed data + IDENTITY sequence sync
│   ├── 03_simple_queries.sql      # 6 parameterized operational SQL queries
│   └── 04_complex_queries.sql     # 4 analytical SQL queries (CTEs, subqueries, HAVING)
├── app.streamlit/
│   ├── .streamlit/
│   │   └── secrets.toml.example   # Template for local PostgreSQL & auth credentials
│   ├── views/
│   │   ├── __init__.py
│   │   ├── clients_fleet.py       # Clients & Vehicles CRUD + Fleet reports
│   │   ├── orders_work.py         # Work orders CRUD + atomic M:N assignments
│   │   ├── mechanics_services.py  # Mechanics & Service catalog CRUD + reports
│   │   ├── inventory.py           # Parts inventory CRUD + Dead Stock analysis
│   │   ├── billing.py             # Invoices CRUD + VAT totals + billing filter
│   │   └── analytics.py           # Executive analytics & interactive charts
│   ├── app.py                     # Entry point, authentication, navigation & dashboard
│   ├── db.py                      # PostgreSQL connection & parameterized query helpers
│   ├── queries.py                 # Centralized parameterized SQL query definitions
│   └── requirements.txt           # Python dependencies
├── .gitignore
└── README.md
```

---

## Tech Stack

- **Backend & UI:** Python 3.11+, Streamlit, Pandas
- **Database:** PostgreSQL 15+, `psycopg2-binary`

---

## Local Setup & Installation

### 1. Clone the repository

```bash
git clone [https://github.com/Mircea06/car-service-management-system.git](https://github.com/Mircea06/car-service-management-system.git)
cd car-service-management-system
```

### 2. Create and populate the PostgreSQL database

Create a database named `car_service_db` (via `psql` or pgAdmin 4), then execute the schema and seed scripts in order:

```bash
psql -U postgres -c "CREATE DATABASE car_service_db;"
psql -U postgres -d car_service_db -f sql/01_schema.sql
psql -U postgres -d car_service_db -f sql/02_seed.sql
```

### 3. Configure local secrets

Copy the template file and fill in your PostgreSQL credentials and desired app login:

```bash
cp app.streamlit/.streamlit/secrets.toml.example app.streamlit/.streamlit/secrets.toml
```

```toml
[postgres]
host = "localhost"
port = 5432
dbname = "car_service_db"
user = "postgres"
password = "your_postgres_password"

[auth]
username = "admin"
password = "your_app_password"
```

### 4. Set up the Python environment and run the app

```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r app.streamlit/requirements.txt
cd app.streamlit
streamlit run app.py
```

The application will open at `http://localhost:8501`.