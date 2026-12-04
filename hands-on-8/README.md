# NetPulse Django - Hands-on 8

An independent Django project for the NetPulse scenario. It does not use the
FastAPI application or its database. The Django project configures the site;
the `devices` app contains the device model and admin registration.

## Setup (Windows PowerShell)

From this directory, with Python 3.12-3.14:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test
```

Set a private `DJANGO_SECRET_KEY` environment variable before starting the
server for sessions to remain valid across restarts. Without one, a temporary
development key is generated on each process start. Never commit your key.
These settings are for local learning, not production.

## Database and admin

`python manage.py makemigrations` creates migrations for model changes;
`python manage.py migrate` applies them to this project's own `db.sqlite3`.
Use `python manage.py makemigrations --check --dry-run` to check for missing
migrations and `python manage.py showmigrations devices` to inspect them.
Django's ORM maps `Device` objects and queries to SQLite.

Create your own admin account interactively with `python manage.py
createsuperuser`; do not share or commit the credentials. Start the server with
`python manage.py runserver 127.0.0.1:8085` and open
http://127.0.0.1:8085/admin/ to add, change, search and filter devices.

## Dashboard and MTV

- `/` displays ORM-backed device and location totals.
- `/devices/` searches device ID, name, IP or location and filters by type and
  status. Add Device opens the Django Admin creation page.
- `/admin/` provides Django's authenticated device CRUD interface.

In Django's Model-Template-View flow, the browser sends a request to a URL;
the URL selects a view, which queries the model through the ORM and SQLite.
The view renders a template and returns the resulting HTML to the browser.

## Demo data and ORM

From this directory, run:

```powershell
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create` by device ID and never overwrites existing
records. A fresh database receives 15 devices: five of each type, 11 online,
four offline and five locations. The second run creates zero; pre-existing
devices can change the dashboard totals and are retained.

Use `python manage.py shell` to explore the ORM:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Offline")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="router")
```

`all()` selects rows, `count()` translates to SQL `COUNT`, and `filter()`
adds `WHERE` conditions. `icontains` is a case-insensitive substring search.

## Evidence

- [Empty dashboard](screenshots/01-empty-dashboard.png)
- [Seeded dashboard](screenshots/02-seeded-dashboard.png)
- [Admin add and change controls](screenshots/03-admin-crud.png)
- [Admin search and filters](screenshots/04-admin-filter.png)
- [Inventory search and filters](screenshots/05-inventory-filters.png)
- [Add Device form](screenshots/06-add-device.png)
- [First seed run](screenshots/seed-run-1.txt) and
  [second seed run](screenshots/seed-run-2.txt)
- [Test screenshot](screenshots/07-test-results.png) and
  [test results](screenshots/test-results.txt)

For your submission, confirm the screenshots show your intended data and
capture additional Admin CRUD evidence if you add or change a learner device.
