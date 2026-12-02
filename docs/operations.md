# Operations handbook

How to run, deploy, back up and monitor FPMS. Development setup lives in the
[README](../README.md); this page is the checklist for a real installation.

## Environment matrix

| Variable | Development | Production | Notes |
| --- | --- | --- | --- |
| `DEBUG` | `True` (default) | `False` | Required for a safe deployment. |
| `SECRET_KEY` | built-in fallback | unique value | Startup fails with `DEBUG=False` and no key. |
| `ALLOWED_HOSTS` | `localhost`, `127.0.0.1`, `[::1]` | hostnames | Startup fails with `DEBUG=False` and an empty list. |
| `CSRF_TRUSTED_ORIGINS` | empty | `https://fpms.example.com` | Scheme is required. |
| `CORS_ALLOWED_ORIGINS` | Vite dev server | SPA origin, or empty for same-origin | Wildcards are never enabled. |
| `DB_ENGINE` | MySQL (default) or `sqlite` | MySQL | `sqlite` is for tests only. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | local MySQL | production MySQL | Charset `utf8mb4`. |
| `HTTPS` | `0` | `1` | SSL redirect, secure cookies, HSTS. |
| `USE_X_FORWARDED_PROTO` | `0` | `1` behind a proxy | The proxy must overwrite the header. |
| `REDIS_URL` | unset (LocMem) | optional | Enables the shared cache. |
| `USE_MANIFEST_STATIC` | `0` | `1` | Hashed static assets for long caching. |

Copy `.env.example` to `.env` (git-ignored) as the starting point. Real
environment variables take precedence over the file.

## First deployment

```powershell
# 1. Dependencies
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Environment
Copy-Item .env.example .env
#    edit .env: DEBUG=False, SECRET_KEY, ALLOWED_HOSTS, DB_*, HTTPS=1

# 3. Database schema and base data
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_base            # MAIN warehouse
.venv\Scripts\python manage.py createsuperuser      # email + password

# 4. Static assets (WhiteNoise serves them from the WSGI process)
.venv\Scripts\python manage.py collectstatic --noinput

# 5. Start a WSGI server (install gunicorn/waitress separately) and point the
#    reverse proxy at it. `runserver` is for development only.
```

The Vue client is built separately:

```powershell
cd FPMS\client
npm ci
npm run build          # output in FPMS\client\dist
```

Serve `dist/` from the same origin as the API (recommended) so CORS can stay
empty. If the SPA runs on another origin, list it in `CORS_ALLOWED_ORIGINS`.

### HTTPS checklist

* `HTTPS=1` enables `SECURE_SSL_REDIRECT`, secure session/CSRF cookies and HSTS
  for one year (`SECURE_HSTS_SECONDS`).
* Enable `SECURE_HSTS_PRELOAD=1` only after the domain is permanently HTTPS.
* Behind a proxy, set `USE_X_FORWARDED_PROTO=1` and make sure the proxy
  overwrites `X-Forwarded-Proto`; never trust a client-supplied value.
* Set `CSRF_TRUSTED_ORIGINS` to the public origin so admin POSTs pass CSRF.

Review `python manage.py check --deploy` and accept only warnings that do not
apply to the chosen proxy/TLS setup.

## MySQL

Create a dedicated database and user (MySQL 8):

```sql
CREATE DATABASE fpms CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'fpms'@'127.0.0.1' IDENTIFIED BY 'use-a-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES,
      DROP, CREATE TEMPORARY TABLES, LOCK TABLES
  ON fpms.* TO 'fpms'@'127.0.0.1';
FLUSH PRIVILEGES;
```

Verify the connection and encoding after `migrate`:

```powershell
mysql -u fpms -p fpms -e "SHOW VARIABLES LIKE 'character_set_database';"
mysql -u fpms -p fpms -e "SELECT COUNT(*) FROM inventory_material;"
.venv\Scripts\python manage.py check
```

`DB_CONN_MAX_AGE` (default `60`) reuses connections; `CONN_HEALTH_CHECKS` is on.
The database client uses `utf8mb4`, so Arabic names and emoji round-trip.

Time zone: `USE_TZ=True` with `TIME_ZONE='UTC'` keeps every timestamp in UTC and
converts it in Python, so MySQL's time-zone tables are not required. The UI
formats dates with `Intl.DateTimeFormat`, which renders them in the browser's
local time zone, and shift start/end values are stored as wall-clock times.

### Moving data from a development database

The recommended path for this project is a **fresh database plus seed**:

```powershell
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_base --demo
```

`seed_base` is idempotent. Without `--demo` it only creates the `MAIN`
warehouse; `--demo` adds two materials, opening stock, a BOM, a routing, a
production line and the `PO-DEMO-0001` order. Running it twice changes nothing.
It also repairs empty or `?????` Arabic labels on the rows it owns, so
re-running it heals databases that were seeded before the UTF-8 fix.

For the feed-mill scenario run `python manage.py seed_feed_demo --days 30`
(optionally `--end-date YYYY-MM-DD` or `--reset`). It is transactional and
idempotent: a second run is refused until `--reset` removes the `FF-` rows.
See [`mes-execution.md`](mes-execution.md#feed-mill-demo-data) for details.

To carry development data over instead, export and import a `mysqldump` (below)
and never mix the two approaches on the same database.

## Backup and restore

Take a consistent logical backup (schema + data) without locking writes for the
whole dump:

```powershell
mysqldump --single-transaction --routines --triggers --default-character-set=utf8mb4 `
  --result-file=backups\fpms-2026-12-01.sql -u fpms -p fpms
```

`--result-file` avoids PowerShell's UTF-16 redirection, so the dump stays in
UTF-8.

Back up user uploads as well:

```powershell
Compress-Archive -Path media\* -DestinationPath backups\media-2026-12-01.zip
```

Restore into an empty database and verify before switching traffic:

```powershell
mysql -u fpms -p -e "CREATE DATABASE fpms_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
mysql -u fpms -p fpms_restore -e "source backups/fpms-2026-12-01.sql"
$env:DB_NAME = 'fpms_restore'
.venv\Scripts\python manage.py migrate --check
Remove-Item Env:DB_NAME
```

* Keep daily backups for at least 14 days and one monthly archive off-site.
* Perform a restore drill after any schema change; a backup that has never been
  restored is not a backup.
* The built-in `/api/admin/backups/` feature and `run_scheduled_backups` cover
  the same database from inside the app; off-site copies still matter.

## Health checks

`GET /health` and `GET /health/` are public, do not touch application data and
return:

```json
{"status": "ok", "database": "ok"}
```

They answer `503` with `{"status": "error", "database": "unavailable"}` when the
database is unreachable. Point the load balancer or uptime monitor at
`/health/`; no authentication is needed.

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

* **Backend** (SQLite): `manage.py check`, `makemigrations --check --dry-run`
  and the full test suite.
* **Frontend**: `npm ci`, `npm run type-check`, `npm run build`.

The status badge is in the README. Run the same commands locally before
committing:

```powershell
.venv\Scripts\python manage.py check
.venv\Scripts\python manage.py makemigrations --check --dry-run
.venv\Scripts\python manage.py test
cd FPMS\client
npm run type-check
npm run build
```
