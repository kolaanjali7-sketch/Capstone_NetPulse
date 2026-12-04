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

Hands-on 1: [endpoints](screenshots/01-endpoints.png),
[registration](screenshots/02-registration.png),
[offline update](screenshots/03-offline-update.png),
[single alert](screenshots/04-one-alert.png), and
[pytest output](screenshots/05-pytest.png).

Hands-on 2: [endpoints](screenshots/h2-01-endpoints.png),
[router registration](screenshots/h2-02-router.png),
[switch registration](screenshots/h2-03-switch.png),
[online summary](screenshots/h2-04-summary-online.png),
[offline summary](screenshots/h2-05-summary-offline.png),
[single alert](screenshots/h2-06-alert.png),
[simulated probe](screenshots/h2-07-probe.png),
[async demo](screenshots/h2-08-async.png), and
[pytest output](screenshots/h2-09-tests.png).

Hands-on 3: [endpoints](screenshots/h3-01-endpoints.png),
[devices](screenshots/h3-02-devices.png),
[summary](screenshots/h3-03-summary.png),
[offline update](screenshots/h3-04-offline.png),
[single alert](screenshots/h3-05-alert.png),
[devices after restart](screenshots/h3-06-after-restart-devices.png),
[alert after restart](screenshots/h3-07-after-restart-alert.png),
and [pytest output](screenshots/h3-08-pytest.png).

Hands-on 4: [endpoints](screenshots/h4-01-endpoints.png),
[response with X-Request-ID](screenshots/h4-02-request-id.png),
[JSON events for lab-trace-401](screenshots/h4-03-json-events.png),
[single offline alert](screenshots/h4-04-one-alert.png),
[masked fake token test](screenshots/h4-05-redaction.png),
[Swagger registration of SW-402 with generated request ID](screenshots/h4-07-swagger-register.png), and
[pytest output](screenshots/h4-06-pytest.png). The terminal captures
(h4-02 to h4-06) are renders of the real command output.

Hands-on 5: [pytest output](screenshots/h5-01-pytest.png),
[seed first run](screenshots/h5-02-seed-first.png),
[seed second run (idempotent)](screenshots/h5-03-seed-second.png),
[Swagger GET /devices](screenshots/h5-04-swagger-devices.png),
[Swagger GET /devices?status=offline](screenshots/h5-05-swagger-offline.png),
[API test results](screenshots/h5-06-api-tests.png),
[React dashboard](screenshots/h5-07-dashboard.png), and
[npm build output](screenshots/h5-08-npm-build.png).

### Hands-on 5 Summary

**Objective**: Verify advanced FastAPI filtering/pagination, seed 15 demo devices, and build a React dashboard.

**Completed**:

1. **Backend Enhancements**: GET /devices now supports optional query parameters:
   - `?status=online|offline` - Filter by device status
   - `?device_type=router|switch|server` - Filter by type
   - `?search=<text>` - Case-insensitive search on name or IP
   - `?limit=1-100` - Pagination size (validates range, returns 422 if invalid)
   - `?offset=>=0` - Pagination start (validates range, returns 422 if invalid)
   - Results sorted by device_id before pagination

2. **Seed Script**: Created `scripts/seed_devices.py` with 15 exact demo devices from lab spec.
   - Idempotent: identifies existing devices by name, skips on repeated runs
   - First run inserts all 15 devices (or skips if already present)
   - Second run skips all 15 (no duplicates created)
   - Reports inserted and skipped counts

3. **React Dashboard**: Created frontend with TypeScript + Vite
   - Fetches GET /devices when component mounts
   - Displays 3 summary cards: Total Devices, Online Count, Offline Count
   - Shows device inventory table (ID, Name, Type, IP, Status)
   - Handles loading, error, and empty states
   - Vite proxy configured for FastAPI at http://127.0.0.1:8000

4. **Testing Results**:
   - All 25 pytest tests pass
   - Device summary: 20 total (14 online, 6 offline)
   - Filtering verified: status filter, type filter, search, pagination
   - Idempotent seeding verified: no duplicates on repeated runs

**Database State**: 20 devices (15 from Hands-on 5 seed + 5 from previous labs)
