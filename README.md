# NetPulse Django

An independent Django backend for managing network devices with Django's built-in
admin. This project uses its own default SQLite database and does not connect to
any other NetPulse application or database.

## Requirements and setup

Python 3.12 or newer is recommended.

Create and activate a virtual environment from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow scripts for the current process with
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
On macOS/Linux, use `source .venv/bin/activate`.

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Set a secret key in your environment before running Django. Generate a new key
with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`,
then set it in each terminal session:

```powershell
$env:DJANGO_SECRET_KEY = "your-generated-secret-key"
```

On macOS/Linux, use `export DJANGO_SECRET_KEY='your-generated-secret-key'`.
Keep the key private and use a separate key for production.

Prepare the database:

```powershell
python manage.py migrate
```

## Device model

The `devices.Device` model stores a unique device ID, name, type (Router, Switch,
or Server), IP address, status (Online by default, or Offline), location, and
creation timestamp. `device_id` is the identifier used to distinguish devices.

Example ORM use in the Django shell:

```powershell
python manage.py shell
```

```python
from devices.models import Device

Device.objects.create(
    device_id="RTR-001",
    device_name="Core Router",
    device_type=Device.DeviceType.ROUTER,
    ip_address="192.0.2.1",
    location="Network Operations Center",
)
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.get(device_id="RTR-001")
```

The ORM translates these Python QuerySets into SQL statements. For example,
`Device.objects.filter(status=Device.Status.ONLINE)` becomes a `SELECT` with a
`WHERE status = 'Online'` condition; evaluating the QuerySet executes that SQL
against the configured SQLite database.

Try these read-only ORM examples in the Django shell:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.filter(device_type=Device.DeviceType.ROUTER)
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="gateway")
```

`all()` selects rows, `count()` returns a SQL count, exact filters map to
`WHERE` conditions, and `__icontains` maps to a case-insensitive substring
search.

## Seed devices

Create the 15 predefined sample devices with:

```powershell
python manage.py seed_devices
```

The command uses each unique `device_id` with `get_or_create`; it creates only
missing seed IDs and does not overwrite or delete existing devices. It prints
created, already-existing seed, and current total counts. On a fresh database,
the dashboard shows 15 total devices, 11 online, 4 offline, and 5 locations.
When other records already exist, dashboard counts reflect the entire database.

The predefined set contains five Routers, five Switches, and five Servers in
Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. All seed IPs use private
IPv4 ranges.

## Migrations

After changing a model, create and apply its migration:

```powershell
python manage.py makemigrations
python manage.py migrate
```

Check model configuration and migration status:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

## Django admin

Create an administrator interactively (choose a username, email, and password
when prompted; do not put credentials in source code):

```powershell
python manage.py createsuperuser
```

Start the development server on port 8085 (if it is available) and open
<http://127.0.0.1:8085/admin/>:

```powershell
python manage.py runserver 8085
```

The Devices admin supports Django's built-in create, view, edit, and delete
workflows, with search by device ID/name/IP, filters by type/status, and ordering
by device ID.

## Server-rendered frontend

- <http://127.0.0.1:8085/> is the overview dashboard with live ORM counts for
  total, online, offline, and distinct locations.
- <http://127.0.0.1:8085/devices/> is the inventory. Search by device name, ID,
  IP address, or location and combine it with device-type and status filters.
  Filters are submitted with GET, so they do not modify stored records.
- The **Add device** buttons link directly to the Django Admin device creation
  form.

The pages use Django templates and plain CSS. Their request flow follows MTV:
**browser -> URL -> view -> model/ORM -> SQLite -> template -> browser**. The URL
routes the request to a view, the view queries the model through the ORM, Django
reads the independent SQLite database, and the template renders HTML for the
browser.

## Screenshot checklist

- [ ] Dashboard showing total, online, offline, and location counts.
- [ ] Inventory showing all device columns and seeded rows.
- [ ] Inventory search results and combined type/status filter results.
- [ ] Django Admin device list with search and type/status filters visible.
- [ ] Admin Add Device form reached from the frontend Add device link.

## Tests

Run the device model and admin tests:

```powershell
python manage.py test
```
