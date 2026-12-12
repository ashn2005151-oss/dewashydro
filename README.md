# GFPL | Sales Order End-to-End Monitoring (Django)

A modular Django web application for tracking GFPL Sales Orders, end-to-end process stages, delay days, raw material/consumable monitoring, executive charts, user profile management, and Excel/CSV/JSON reporting — backed by **PostgreSQL in production** (SQLite for local development), validated via **Django Forms**, and built **without DRF serializers or Django Admin**.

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

## Local Development

1. Copy `.env.example` to `.env` and set a local secret and action password.
2. With no `DATABASE_URL`, the project uses the local `db.sqlite3` database.
   To use MySQL locally instead, set `DATABASE_ENGINE=django.db.backends.mysql`
   and provide `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
3. Apply migrations and start the server:
   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/`.

## Deploying to Vercel

Vercel runs Django as a serverless function and serves collected static files
through its CDN. Django migrations create the database tables; `schema.sql` is
only for manually creating a MySQL database and is not needed for PostgreSQL.

1. Create a persistent PostgreSQL database through a Vercel integration or an
   external provider. Configure its connection string as the Vercel project
   environment variable `DATABASE_URL`. Do not use the project SQLite file on
   Vercel: function filesystems are ephemeral.
2. Configure these Vercel environment variables for each environment you use:
   - `DJANGO_SECRET_KEY`: a unique, randomly generated secret. Generate one
     locally with:
     ```powershell
     python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
     ```
   - `DJANGO_DEBUG`: `False`.
   - `DJANGO_ALLOWED_HOSTS`: your Vercel hostname and any custom domain, comma
     separated (for example `my-project.vercel.app`).
   - `GFPL_DEFAULT_ACTION_PASSWORD`: a strong, unique password. If there are no
     users yet, the first login page request creates `gfpl_admin` using this
     password; it is also the initial protected-action password.
   - `DATABASE_URL`: the PostgreSQL URL provided by your database service.
3. Before deploying a new database, install dependencies and apply migrations
   using the same production environment variables:
   ```powershell
   python -m pip install -r requirements.txt
   python manage.py migrate
   ```
   `vercel env pull .env.local` can download the Vercel variables locally; the
   settings load `.env.local` for this migration step.
4. Import/deploy this repository with Vercel. Vercel detects `manage.py` and
   `gfpl_portal.wsgi.application`, and automatically collects and serves static
   assets. No custom build command is required.

Production settings reject missing secrets and a missing persistent database.
The existing local SQLite data is not automatically copied into PostgreSQL;
only Django schema migrations run automatically during the explicit migration
step above.
