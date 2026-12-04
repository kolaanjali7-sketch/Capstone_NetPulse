# NetPulse

A small FastAPI monitoring exercise. Devices and alerts are stored in a local
SQLite database, so they survive restarts. Probes are simulated, not real pings.

## Run

Create and select a Python virtual environment in VS Code, then from the
project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI. Run tests in another terminal
with `python -m pytest -q`. If PowerShell activation is restricted, use
`.\.venv\Scripts\python.exe` instead of activating the environment.

## Swagger walkthrough

After a fresh server start, submit this to `POST /devices`:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

Expect 201. In `PATCH /devices/{device_id}/status`, enter `RTR-101` and submit
`{"status":"offline"}` twice; each response is 200. `GET /alerts` contains
exactly one alert. Registering the same ID again returns 409. A new
online-to-offline transition after the device comes back online creates
another alert. Initial offline registration does not create an alert.

Register a second device with ID `SW-102`, type `switch` and IP address
`192.168.10.2`. `GET /devices/summary` reports total, online and offline
counts plus sorted unique device types. `GET /devices/RTR-101/probe` waits
briefly and returns a simulated result; it does not contact the device,
change its status or create alerts.

Compare sequential and concurrent simulated waits from the project root:

```powershell
python -m examples.async_probe_demo
```

For a separate Create, Read, Update and Delete demonstration using a temporary
database (without deleting NetPulse data), run:

```powershell
python -m examples.sqlite_crud_demo
```

## Database and runtime

The app creates `netpulse.db` in the project root on startup. It is local data
and is ignored by Git. Each request uses one SQLAlchemy session; a successful
request commits, while an exception rolls back both status changes and alerts.
Tests use isolated temporary databases, not the local app database.

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports
async endpoints such as the simulated probe. Its synchronous database lookup
runs in a thread pool so it does not block the async event loop. The older WSGI
interface is synchronous and does not provide ASGI's async support.

## Logging and request tracing

Application events are JSON, one object per line, written to stdout by
structlog through standard logging (configured once in `app/logging_config.py`
for the `app.*` loggers). Uvicorn startup and access lines remain plain text;
add `--no-access-log` to hide the access lines once `request_completed` is
enough. Sample event:

```json
{"device_id": "RTR-401", "previous_status": "online", "new_status": "offline", "request_id": "lab-trace-401", "event": "device_status_changed", "logger": "app.services.device_service", "level": "info", "timestamp": "2026-12-04T03:50:00.000000Z"}
```

Middleware (`app/middleware/request_id.py`) binds one `request_id` per HTTP
request and returns it in the `X-Request-ID` response header. A client-supplied
value is accepted only if it is 1-64 letters, digits, `_` or `-`; otherwise a
UUID hex is generated. `request_id` identifies one request (use it to trace a
workflow across route, service and completion events); `device_id` identifies
the device an event is about. Investigate with a custom header:

```powershell
$r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/devices/RTR-401/status" -Method Patch -Headers @{"X-Request-ID"="lab-trace-401"} -ContentType "application/json" -Body '{"status":"offline"}'; $r.Headers["X-Request-ID"]
```

Then search the console for `lab-trace-401`: `device_status_changed`,
`offline_alert_created` and `request_completed` share the ID.

Levels: INFO for normal workflow events and request completion; WARNING for
handled domain errors (404/409, one event each with `error_type` and
`device_id`); ERROR (with stack trace) for unexpected exceptions, which are
re-raised for FastAPI to handle.

Safe logging rules: log event names and identifiers only; never request bodies,
query strings, passwords, tokens or connection URLs. A redaction processor
masks the exact top-level keys `password`, `token`, `api_key`, `authorization`
and `secret` (case-insensitive) as `***`. It is a last-resort safety net: it
does not inspect nested structures, whole bodies or personal data, so avoid
logging those.

Trade-off: routes and services are synchronous SQLAlchemy code run by FastAPI in
a thread pool inside an ASGI app. Request context propagates to those threads
through `contextvars`, so `request_id` appears on events from every layer.

## Architecture

- **Routes** validate requests using models and expose HTTP endpoints;
  application-level exception handlers map domain errors to HTTP responses.
- **Service** enforces uniqueness and detects status transitions without HTTP
  or storage details.
- **Repository** implements the `DeviceRepository` protocol using SQLAlchemy
  and converts database rows to the same API models. An in-memory implementation
  remains available for service tests.
- **Event hook** creates an offline alert with a UTC timestamp and saves it
  through the repository.

FastAPI builds `/openapi.json` from the routes, response declarations, and
Pydantic models; Swagger UI presents that contract at `/docs`.
This is a modular monolith: all layers run together as one deployable app.
The SQLite implementation is for this lab, not a production deployment.

## Lab evidence

**Hands-on 1: Device Registration and Status Tracking**
Basic FastAPI implementation with SQLite database. Endpoints for registering devices, tracking status changes, and generating alerts. Evidence: [endpoints](screenshots/01-endpoints.png),
[registration](screenshots/02-registration.png),
[offline update](screenshots/03-offline-update.png),
[single alert](screenshots/04-one-alert.png),
[pytest output](screenshots/05-pytest.png).

**Hands-on 2: Device Summary and Simulated Probes**
Added summary endpoint for device counts and types, plus simulated network probing capability. Evidence: [endpoints](screenshots/h2-01-endpoints.png),
[router registration](screenshots/h2-02-router.png),
[switch registration](screenshots/h2-03-switch.png),
[online summary](screenshots/h2-04-summary-online.png),
[offline summary](screenshots/h2-05-summary-offline.png),
[single alert](screenshots/h2-06-alert.png),
[simulated probe](screenshots/h2-07-probe.png),
[async demo](screenshots/h2-08-async.png),
[pytest output](screenshots/h2-09-tests.png).

**Hands-on 3: Database Persistence and Restart Recovery**
Data persistence with SQLite. Database survives application restarts; devices and alerts remain after restart. Evidence: [endpoints](screenshots/h3-01-endpoints.png),
[devices](screenshots/h3-02-devices.png),
[summary](screenshots/h3-03-summary.png),
[offline update](screenshots/h3-04-offline.png),
[single alert](screenshots/h3-05-alert.png),
[devices after restart](screenshots/h3-06-after-restart-devices.png),
[alert after restart](screenshots/h3-07-after-restart-alert.png),
[pytest output](screenshots/h3-08-pytest.png).

**Hands-on 4: Request Tracing and Security Logging**
Request ID tracking for tracing workflows across events. Structured JSON logging with security (token masking). Evidence: [endpoints](screenshots/h4-01-endpoints.png),
[response with X-Request-ID](screenshots/h4-02-request-id.png),
[JSON events for lab-trace-401](screenshots/h4-03-json-events.png),
[single offline alert](screenshots/h4-04-one-alert.png),
[masked fake token test](screenshots/h4-05-redaction.png),
[Swagger registration with request ID](screenshots/h4-07-swagger-register.png),
[pytest output](screenshots/h4-06-pytest.png).

**Hands-on 5: Advanced Filtering and Seed Data**
Query parameter filtering (by status, device type, search). Seed script for generating test data. Evidence: [Swagger main](screenshots/h5-01-swagger-main.png),
[filter parameters](screenshots/h5-02-swagger-parameters.png),
[status=offline filter](screenshots/h5-03-swagger-offline-filter.png),
[device_type=router filter](screenshots/h5-04-swagger-router-filter.png),
[pytest output](screenshots/h5-05-pytest-output.txt),
[seed run 1](screenshots/h5-06-seed-run-1.txt),
[seed run 2 (idempotent)](screenshots/h5-07-seed-run-2-idempotent.txt),
[API tests](screenshots/h5-08-api-tests.txt).

**Hands-on 6: React Frontend - Device Management (Form + Search/Filters)**
React components for device registration form and advanced search/filtering UI. Full integration with FastAPI backend. Features include form validation, real-time filtering, and device management dashboard.

Evidence - API and Components:
- [h6-01-swagger-main.png](screenshots/h6-01-swagger-main.png) - Swagger UI main page showing all 7 endpoints
- [h6-02-swagger-post-devices.png](screenshots/h6-02-swagger-post-devices.png) - POST /devices endpoint for device creation
- [h6-03-swagger-get-devices-filters.png](screenshots/h6-03-swagger-get-devices-filters.png) - GET /devices with filter parameters
- [h6-04-swagger-response.png](screenshots/h6-04-swagger-response.png) - API response showing 20 devices

Evidence - Frontend and Testing:
- [h6-05-pytest-output.png](screenshots/h6-05-pytest-output.png) - Backend tests: 46 tests passing
- [h6-06-react-components.png](screenshots/h6-06-react-components.png) - React components implementation (AddDeviceForm.tsx, SearchFilters.tsx)
- [h6-07-implementation-summary.png](screenshots/h6-07-implementation-summary.png) - Implementation checklist and verification
- [h6-08-verification-report.png](screenshots/h6-08-verification-report.png) - Final verification report

**Implementation Details:**
- Level 1 (Device Registration): Modal form with validation, error handling, and backend integration
- Level 2 (Search & Filters): Status filter, device type filter, text search, and clear filters button
- Full integration with existing backend API and database

**Hands-on 7: Advanced SQLite Analytics**
Added a read-only analytics endpoint and dashboard views for device distribution,
repeated alerts, and latest alerts.

Evidence: [Swagger response](screenshots/h7-swagger-analytics.png),
[dashboard summary](screenshots/h7-dashboard.png),
[device and alert analytics](screenshots/h7-analytics-details.png),
[pytest screenshot](screenshots/h7-pytest.png),
[pytest output](screenshots/h7-pytest-output.txt),
[repeated seed and query results](screenshots/h7-seed-verification.txt),
and [frontend build](screenshots/h7-frontend-build.txt).

**Run the dashboard:**

Start the API as above. In a separate terminal, install Node.js and run:

```powershell
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL. The development proxy uses `http://127.0.0.1:8000` by
default; set `NETPULSE_API_TARGET` before starting Vite to use a different
local API address. The analytics and summary cards are independent of inventory
filters and refresh after registration.

**Analytics implementation:**

`GET /analytics/devices` is read-only. For example, an empty database returns:

```json
{
  "total_devices": 0, "online_count": 0, "offline_count": 0,
  "by_type": [], "by_status": {}, "total_alerts": 0,
  "alerts_per_device": [], "repeated_alert_devices": [], "latest_alerts": []
}
```

The actual tables are `devices(device_id, name, device_type, ip_address,
status)` and `alerts(id, device_id, message, timestamp)`. The join uses
`alerts.device_id = devices.device_id`; the current schema does not enforce a
foreign key. `total_alerts` counts all alerts, including any orphaned rows,
while per-device and latest-alert results include only matching devices.
The left join includes devices with zero alerts. Grouping by device type and
status supplies the bars, and an inner join, `GROUP BY`, and `HAVING
COUNT(alerts.id) > 1` find repeat offenders. A correlated subquery uses
`AND`/`OR` comparisons to select the latest alert per device, breaking equal
timestamps by the highest ID, and the final results are ordered newest first.
The timestamp comparison assumes the application's UTC ISO-8601 timestamp
format; normalize any externally inserted timestamps to UTC before importing.

On the small local database, `EXPLAIN QUERY PLAN` showed an automatic covering
index for the left join, a scan of alerts and a temporary grouping B-tree for
the inner join, and correlated scans for the latest-alert subquery. No index
was added for this small dataset; re-evaluate an index on alert device and
timestamp when data volume and measured workload justify a schema change.

**Reversible demo alerts:**

The seed requires at least one existing device. It creates up to four marked
alerts, including two for one device; with fewer than three devices it creates
fewer alerts. It never changes devices or unmarked alerts. Each invocation
first creates a timestamped SQLite backup beside the database and prints its
path. Backups and the database are ignored by Git.

From the project root:

```powershell
python -m scripts.seed_alerts
python -m scripts.seed_alerts          # same IDs, no duplicates
python -m scripts.seed_alerts --cleanup  # removes only exact demo markers
```

For another existing database, pass `--database <path>` on each command.
Keep the backup securely: it contains the same local data as the database.
To restore it, stop all application writers, verify the backup, and replace
the database only after deciding to discard changes made since the backup.
The cleanup command is preferred when only the demo alerts should be removed.

In the recorded run, the database retained its two existing alerts and gained
demo IDs 3-6. It contained 20 devices (14 online, 6 offline), six total alerts,
and one repeated-alert device (`R-Branch-Router-02`, two alerts). These values
depend on local data, not fixed fixtures. The pre-seed backup was
`netpulse.backup-20261204T063010423970Z.db`.
