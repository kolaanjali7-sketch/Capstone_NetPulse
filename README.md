# NetPulse

A learning capstone for network operations: register devices, track status
changes, review alerts and analytics, and protect the dashboard with
role-based authentication.

**Main application:** FastAPI, SQLAlchemy, SQLite and React

**Hands-on 8:** a separate Django exercise in [`hands-on-8/`](hands-on-8/README.md)

> The exercises are for local learning, not production deployment. Probes are
> simulated; they do not contact network devices.

## Quick start

### FastAPI backend

From the repository root, create a Python environment, install dependencies
and start the API:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8001
```

Open [Swagger UI](http://127.0.0.1:8001/docs). Run the backend tests in another
terminal from the repository root:

```powershell
python -m pytest -q
```

If PowerShell activation is restricted, use `.\.venv\Scripts\python.exe`
instead of `python`.

### React dashboard

Install the frontend dependencies once. In a separate terminal, start Vite
with its proxy pointed at the API:

```powershell
cd frontend
npm install
npm run build
$env:NETPULSE_API_TARGET = "http://127.0.0.1:8001"
npm run dev
```

Open the local URL printed by Vite (by default
http://127.0.0.1:5173). The `.env` file and local SQLite database are ignored
by Git; never commit secrets or local data.

## Hands-on progression

### Hands-on 1 — Device registration and status tracking

Start with a FastAPI API backed by SQLite. Register devices, read inventory,
change status and create an alert when a device transitions from online to
offline. Duplicate device IDs return `409`; repeating the same status does not
create a duplicate alert.

**Evidence:** [API endpoints](screenshots/01-endpoints.png) ·
[device registration](screenshots/02-registration.png) ·
[status update](screenshots/03-offline-update.png) ·
[alert](screenshots/04-one-alert.png) ·
[tests](screenshots/05-pytest.png)

### Hands-on 2 — Summary and simulated probes

Add inventory summary counts and a simulated probe endpoint. A probe waits
briefly and returns a result without pinging a device, changing its status or
creating an alert. Compare sequential and concurrent waits with
`python -m examples.async_probe_demo`.

**Evidence:** [endpoints](screenshots/h2-01-endpoints.png) ·
[router](screenshots/h2-02-router.png) · [switch](screenshots/h2-03-switch.png) ·
[online summary](screenshots/h2-04-summary-online.png) ·
[offline summary](screenshots/h2-05-summary-offline.png) ·
[alert](screenshots/h2-06-alert.png) · [simulated probe](screenshots/h2-07-probe.png) ·
[async example](screenshots/h2-08-async.png) ·
[tests](screenshots/h2-09-tests.png)

### Hands-on 3 — Persistence and restart recovery

Store devices and alerts in the project-root `netpulse.db` SQLite database.
Data survives application restarts. Tests use temporary isolated databases,
not the local inventory.

**Evidence:** [API](screenshots/h3-01-endpoints.png) ·
[inventory](screenshots/h3-02-devices.png) ·
[summary](screenshots/h3-03-summary.png) ·
[status update](screenshots/h3-04-offline.png) ·
[alert](screenshots/h3-05-alert.png) ·
[inventory after restart](screenshots/h3-06-after-restart-devices.png) ·
[alert after restart](screenshots/h3-07-after-restart-alert.png) ·
[tests](screenshots/h3-08-pytest.png)

### Hands-on 4 — Request tracing and structured logging

Attach an `X-Request-ID` to each request and include it in structured JSON
application events. Safe request IDs supplied by clients are retained;
invalid values are replaced. Logs should contain event names and identifiers,
not passwords, tokens, request bodies or connection URLs.

For a simple trace against this workspace's default API port:

```powershell
$headers = @{"X-Request-ID" = "lab-trace-401"}
Invoke-WebRequest -Uri "http://127.0.0.1:8001/health" -Headers $headers
```

Search the server output for `lab-trace-401`. A device status workflow also
produces status and alert events, but status writes require an authenticated
admin in Hands-on 9.

**Evidence:** [endpoints](screenshots/h4-01-endpoints.png) ·
[request ID](screenshots/h4-02-request-id.png) ·
[trace events](screenshots/h4-03-json-events.png) ·
[alert workflow](screenshots/h4-04-one-alert.png) ·
[redaction](screenshots/h4-05-redaction.png) ·
[tests](screenshots/h4-06-pytest.png) ·
[Swagger registration](screenshots/h4-07-swagger-register.png)

### Hands-on 5 — Filtering and seed data

Filter inventory by status, type and search text, with bounded pagination.
The device seed script provides repeatable local demo data.

**Evidence:** [Swagger](screenshots/h5-01-swagger-main.png) ·
[filter parameters](screenshots/h5-02-swagger-parameters.png) ·
[offline filter](screenshots/h5-03-swagger-offline-filter.png) ·
[router filter](screenshots/h5-04-swagger-router-filter.png) ·
[tests](screenshots/h5-05-pytest-output.txt) ·
[first seed run](screenshots/h5-06-seed-run-1.txt) ·
[idempotent seed run](screenshots/h5-07-seed-run-2-idempotent.txt) ·
[API tests](screenshots/h5-08-api-tests.txt)

### Hands-on 6 — React device-management interface

Connect a React dashboard to the API. Add devices through a form and search
or filter the inventory. React renders API values as text; backend validation
remains authoritative.

**Evidence:** [Swagger](screenshots/h6-01-swagger-main.png) ·
[register device](screenshots/h6-02-swagger-post-devices.png) ·
[device filters](screenshots/h6-03-swagger-get-devices-filters.png) ·
[response](screenshots/h6-04-swagger-response.png) ·
[tests](screenshots/h6-05-pytest-output.png) ·
[React components](screenshots/h6-06-react-components.png) ·
[implementation summary](screenshots/h6-07-implementation-summary.png) ·
[verification](screenshots/h6-08-verification-report.png)

### Hands-on 7 — SQLite analytics

Add read-only analytics for device totals and status, device types, alert
counts, repeated alerts and the latest alert per device. The dashboard shows
the results alongside the searchable inventory.

The analytics repository uses SQLAlchemy expressions: a left join includes
devices with no alerts, while a grouped inner join and `HAVING COUNT(...) > 1`
find repeated alerts. The latest-alert query breaks equal-timestamp ties by
alert ID. Its timestamp ordering assumes UTC ISO-8601 values. The current
schema does not enforce an alert-to-device foreign key; total alerts therefore
includes orphaned rows, while per-device analytics include only matching
devices.

No analytics index was added for the small demo dataset. Re-evaluate indexing
the alert device and timestamp columns if measured workload and data volume
justify a schema change.

**Evidence:** [analytics response](screenshots/h7-swagger-analytics.png) ·
[dashboard](screenshots/h7-dashboard.png) ·
[analytics details](screenshots/h7-analytics-details.png) ·
[tests](screenshots/h7-pytest.png) ·
[test output](screenshots/h7-pytest-output.txt) ·
[seed verification](screenshots/h7-seed-verification.txt) ·
[frontend build](screenshots/h7-frontend-build.txt)

#### Reversible demo alerts

`python -m scripts.seed_alerts` adds up to four marked alerts without changing
devices or unmarked alerts. It creates a timestamped database backup first.
The command is idempotent; use `--cleanup` to remove only its exact demo
markers. At least one device must already exist.

```powershell
python -m scripts.seed_alerts
python -m scripts.seed_alerts
python -m scripts.seed_alerts --cleanup
```

Use `--database <path>` to target another existing database. Keep backups
private because they contain a copy of local data.

### Hands-on 8 — Separate Django exercise

Hands-on 8 is an independent Django workspace under
[`hands-on-8/`](hands-on-8/README.md). It has its own SQLite database,
migrations, Django Admin, inventory dashboard and seed command. It does not
use or modify the FastAPI application or its database. Follow the
[Hands-on 8 README](hands-on-8/README.md) for setup, tests and its evidence.

**Evidence:** [empty dashboard](hands-on-8/screenshots/01-empty-dashboard.png) ·
[seeded dashboard](hands-on-8/screenshots/02-seeded-dashboard.png) ·
[admin CRUD](hands-on-8/screenshots/03-admin-crud.png) ·
[admin filters](hands-on-8/screenshots/04-admin-filter.png) ·
[inventory filters](hands-on-8/screenshots/05-inventory-filters.png) ·
[add-device form](hands-on-8/screenshots/06-add-device.png) ·
[tests](hands-on-8/screenshots/07-test-results.png)

### Hands-on 9 — Authentication and secure coding

Add Argon2 password hashing and 30-minute HS256 JWTs. Public health and login
remain available; authenticated users can read inventory, alerts and analytics.
Only admins can register devices or change device status. The API checks the
user's current active state and role on each request; hiding a React control is
not the security boundary.

| Access | Anonymous | Viewer | Admin |
| --- | --- | --- | --- |
| Health, login and local docs | Public | Public | Public |
| Profile and device, alert, analytics, probe reads | `401` | Allowed | Allowed |
| Register device or update status | `401` | `403` | Allowed |

#### Configure and run demo accounts

On startup, SQLAlchemy `create_all()` adds the users table if missing; it does
not migrate or replace existing tables. Back up `netpulse.db` before schema
changes. The API generates a random signing secret in the ignored local `.env`
when one is absent. Keep `.env` private and preserve its signing key across
restarts. An explicitly configured signing key must be at least 32 characters.

Set `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` in local `.env` (at least
12 characters each). Do not share passwords or commit `.env`. Seed safely and
repeatably:

```powershell
python -m scripts.seed_users
python -m scripts.seed_users
```

The script creates missing `admin` and `viewer` users. It skips existing users
without changing their password or role. Password hashes are never returned
by profile responses. Argon2 hashes passwords for storage; JWT signing protects
token integrity. The browser keeps the token and profile in memory only, so a
refresh requires another login.

#### Run and verify

Start the backend on port `8001`, then in a separate terminal:

```powershell
$env:NETPULSE_API_TARGET = "http://127.0.0.1:8001"
cd frontend
npm run build
npm run dev
```

Log in as `admin` to see registration and status controls. Log out and sign in
as `viewer` to confirm read-only access. Tests also verify expired and tampered
tokens, inactive or deleted accounts, validation, CORS, security headers,
secret-safe errors and seeding in isolated databases.

**Evidence:** [login screen](screenshots/h9-login.png) ·
[admin dashboard](screenshots/h9-admin-dashboard.png) ·
[viewer dashboard](screenshots/h9-viewer-dashboard.png) ·
[401/403 and seed results](screenshots/h9-api-evidence.txt) ·
[isolated live admin writes](screenshots/h9-isolated-live-api.txt) ·
[browser 401/403 handling](screenshots/h9-browser-checks.txt) ·
[pytest results](screenshots/h9-pytest-output.txt) ·
[frontend build](screenshots/h9-frontend-build.txt)

The dashboard screenshots use fictional demo inventory and documentation-only
IP addresses. In the verified local database, the original 20 devices and
6 alerts were preserved, alongside 2 active demo users. Local HTTP, MFA,
refresh tokens, revocation, password reset and production rate limiting remain
limitations. Use HTTPS and deployment secret management outside the lab.

## Database and runtime reference

The FastAPI application creates `netpulse.db` in the project root. It is local
data and ignored by Git. Each request uses one SQLAlchemy session: success
commits, while an exception rolls back both status changes and alerts. For a
separate CRUD demonstration using a temporary database, run:

```powershell
python -m examples.sqlite_crud_demo
```

FastAPI runs as an ASGI application. Its synchronous database operations run
in a thread pool, allowing async endpoints such as the simulated probe without
blocking the event loop.

## Logging and request tracing reference

Application events are JSON written to stdout by structlog through standard
logging, configured in `app/logging_config.py` for `app.*` loggers. Uvicorn
startup and access lines remain plain text; use `--no-access-log` if
`request_completed` events are sufficient.

Middleware in `app/middleware/request_id.py` binds one request ID per HTTP
request and returns it in `X-Request-ID`. A supplied ID is accepted only if it
contains 1–64 letters, digits, underscores or hyphens; otherwise a UUID hex is
generated. INFO records normal workflow and request completion; WARNING logs
handled domain errors; unexpected exceptions are logged with a stack trace and
re-raised.

The redaction processor masks exact top-level keys `password`, `token`,
`api_key`, `authorization` and `secret` (case-insensitive). It is only a
last-resort safeguard: it does not inspect nested data, request bodies, URLs or
arbitrary exception text. Never put secrets in logs.

## Architecture

- **Routes** validate requests and expose HTTP endpoints.
- **Services** enforce business rules without HTTP or storage details.
- **Repositories** implement storage protocols with SQLAlchemy and convert
  database rows to API models; an in-memory implementation supports service
  tests.
- **Event hook** creates a UTC-timestamped alert on an online-to-offline
  transition.

FastAPI generates `/openapi.json` from routes and Pydantic models; Swagger UI
serves the local API contract at `/docs`. The SQLite implementation is for
learning, not production deployment.
