# GFPL | Sales Order End-to-End Monitoring (Django + MySQL)

A modular Django web application for tracking GFPL Sales Orders, end-to-end process stages, delay days, raw material/consumable monitoring, executive charts, user profile management, and Excel/CSV/JSON reporting — backed by **MySQL**, validated via **Django Forms**, and built **without DRF serializers or Django Admin**.

## Left Sidebar Navigation

1. **Overall** (`/` and `/overall/`) — Full Sales Order End-to-End Monitoring page (Action Toolbar, 7 KPI Cards, 4 Analytics Cards, Search & Filters, Sales Order Details Table, RM Quick-Manage, Modals).
2. **Dashboard** (`/dashboard/`) — Executive Analytics page with interactive SVG charts (Overall Status Donut, RM Health Donut, Process Stage Grouped Bar Chart, Stage Delay Bottlenecks, Top Customers Delayed vs Non-Delayed, Monthly Order Intake vs Dispatch Trend, plus Urgent & Overdue Watchlists).
3. **Profile Management** (`/accounts/profile/`) — Manage operator profile details, change login password, and inspect **Last Login**, **Last Logout**, and recent Login/Logout activity history.
4. **Logout** — Sidebar footer displays **Last Login** and **Last Logout** timestamps and provides a CSRF-protected Logout button.

## Modular App Architecture

- **`accounts/`** — Authentication (`login`, `register`, `logout`), `UserProfile`, `LoginActivity` (last login / last logout tracking), and profile management.
- **`dashboard/`** — Overall Monitoring view (`/`), Analytics Charts view (`/dashboard/`), and server-side KPI/chart aggregation.
- **`orders/`** — `SalesOrder` model, `SalesOrderForm` validation, automatic delay/status calculation engine, Create/View/Edit/Delete/Clear-All views.
- **`rm_monitoring/`** — `RMItem` model linked to `SalesOrder`, `RMItemForm` validation, Received/Overdue/Pending tracking.
- **`excel_sync/`** — Pure-Python OpenXML (`.xlsx`) reader/writer, `.xlsx`/`.csv` tracker upload with row-level validation, formatted Excel report export, sample `.xlsx` template download, CSV export, and JSON backup.
- **`security/`** — Hashed password management (`ActionPasswordConfig`) protecting Edit, Delete, Clear All Data, and Replace-mode imports.

## MySQL Setup & Run Instructions

1. **Create the MySQL database** (`schema.sql`):
   ```sql
   CREATE DATABASE IF NOT EXISTS gfpl_monitoring
       CHARACTER SET utf8mb4
       COLLATE utf8mb4_unicode_ci;
   ```

2. **Configure `.env`** in `c:\Users\ashn2\dewashydro\.env` with your MySQL credentials.

3. **Apply migrations & start the server**:
   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/`.

## Default Credentials
- **Initial Login Account** (auto-seeded if no users exist): Username `gfpl_admin`, Password `gfpl@2026` (or register a new operator account from `/accounts/register/`).
- **Initial Edit / Delete / Clear-All Action Password**: `gfpl@2026` (changeable via **Change Edit/Delete Password**).
