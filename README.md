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
[pytest output](screenshots/h3-08-pytest.png), and
[Git commit](screenshots/h3-09-commit.png).
