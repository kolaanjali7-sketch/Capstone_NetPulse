# NetPulse

A small, single-process FastAPI monitoring exercise. It does not ping devices
or use a database; devices and alerts disappear when the process restarts.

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

## Architecture

- **Routes** validate requests using models and expose HTTP endpoints;
  application-level exception handlers map domain errors to HTTP responses.
- **Service** enforces uniqueness and detects status transitions without HTTP
  or storage details.
- **Repository** implements a `DeviceRepository` protocol, owns the in-memory
  device and alert collections, and returns copies. A database-backed
  repository implementing the same methods could replace it later without
  changing the service's business rules.
- **Event hook** creates an offline alert with a UTC timestamp and saves it
  through the repository.

FastAPI builds `/openapi.json` from the routes, response declarations, and
Pydantic models; Swagger UI presents that contract at `/docs`.
This is a modular monolith: all layers run together as one deployable app.
The in-memory implementation is for this lab, not production or multi-worker
deployment; each process has its own independent state.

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
