# Warehouse Management System - API

Django REST Framework backend for the Warehouse Management System. The UI repository (`warehouse-ui`) is the primary documentation entry point — see its `README.md`, `DESIGN.md` and `AI_USAGE.md` for the full project write-up. This file covers backend setup only.

## Runtime

- Python **3.12** (developed and tested against 3.12.10). Django 5.0.

## Setup (local)

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv\Scripts\activate.bat on cmd
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

`GET http://127.0.0.1:8000/health/` should return `{"status": "ok"}` once running.

## Environment variables

See `.env.example`. Key ones:

| Variable | Purpose | Default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Django secret key | dev-insecure default (set a real one in any shared/hosted environment) |
| `DJANGO_DEBUG` | Debug mode | `true` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hosts | `127.0.0.1,localhost` |
| `SQLITE_PATH` | SQLite database file path | `db.sqlite3` in repo root |
| `CORS_ALLOWED_ORIGINS` | Comma-separated UI origins allowed to call the API | `http://127.0.0.1:3000,http://localhost:3000` |
| `EVAL_ADMIN_USERNAME` / `EVAL_ADMIN_PASSWORD` | Demo admin credentials read by `seed_demo` | falls back to `demo_admin` / `DevPassword123!` if unset |
| `EVAL_AUDITOR_USERNAME` / `EVAL_AUDITOR_PASSWORD` | Demo auditor credentials | falls back to `demo_auditor` / `DevPassword123!` |
| `EVAL_TECHNICIAN_USERNAME` / `EVAL_TECHNICIAN_PASSWORD` | Demo technician credentials | falls back to `demo_technician` / `DevPassword123!` |

The dev-fallback password is only ever used when the corresponding `EVAL_*` variable is unset — it is never used when real evaluation credentials are supplied, and it is not a hosted/production password.

## Seeding and resetting demo data

- `python manage.py seed_demo` — **idempotent**. Creates/updates the three demo accounts, the 25 locations, ~10 sample pallets, the shuttle row, and 6 days of synthetic occupancy history. Safe to run on every deploy/setup; never duplicates accounts or destroys unrelated data.
- `python manage.py reset_demo --yes-i-am-sure` — **destructive**. Wipes all warehouse data (pallets, movements, shuttle, locations, history) and re-seeds from scratch. Requires the explicit flag; intended only for a disposable evaluation database, never run automatically.

## API summary

Base path `/api/`. JWT auth (`djangorestframework-simplejwt`), access token 60 min / refresh 1 day with rotation+blacklist.

| Endpoint | Roles | Notes |
| --- | --- | --- |
| `POST /api/auth/login/` | any | `{username, password}` -> `{access, refresh, user}` |
| `POST /api/auth/refresh/` | any | `{refresh}` -> `{access}` |
| `POST /api/auth/logout/` | any | blacklists the refresh token |
| `GET /api/auth/me/` | authenticated | current user + role |
| `GET /api/locations/` | authenticated | all 25 locations, plain array |
| `GET /api/locations/{code}/` | authenticated | single location |
| `POST /api/pallets/load/` | TECHNICIAN, ADMIN | `409` if occupied/duplicate pallet number, `400` for A1/invalid input |
| `POST /api/pallets/unload/` | TECHNICIAN, ADMIN | `409` if already free |
| `GET /api/shuttle/` | authenticated | single shuttle's stored status/battery |
| `GET /api/dashboard/stats/` | AUDITOR, ADMIN | current occupied/free/total |
| `GET /api/dashboard/history/` | AUDITOR, ADMIN | 7-day occupancy, see note below |
| `GET /api/dashboard/movements/` | AUDITOR, ADMIN | paginated load/unload audit trail |
| `GET /api/users/`, `POST`, `PATCH /api/users/{id}/`, `DELETE /api/users/{id}/` | ADMIN | `DELETE` deactivates (`is_active=False`), does not hard-delete |
| `GET /health/` | none | readiness probe |

**Historical chart data**: the 6 days before today come from seeded `DailyOccupancySnapshot` rows (deterministic synthetic values, re-seeded identically every time via `seed_demo`); today's entry is always computed live from current `Pallet` rows. This is documented again, with the reasoning, in the UI repo's `DESIGN.md`.

Errors are DRF-standard: `{"detail": "..."}` for simple cases, or DRF's field-error dict for serializer validation failures.

## Architecture notes

- Two apps: `accounts` (roles/users/auth) and `warehouse` (locations/pallets/shuttle/dashboard).
- Business logic for load/unload lives in `warehouse/services.py` as `LoadPalletOperation`/`UnloadPalletOperation` (a shared `PalletOperation` abstract base), not in views — views stay thin HTTP adapters. Occupancy checks run inside `transaction.atomic` with `select_for_update` to avoid race conditions on concurrent requests for the same location.
- Role checks are small, composable DRF permission classes in `accounts/permissions.py` (`IsAdmin`, `IsAuditorOrAdmin`, `IsTechnicianOrAdmin`).

## Tests

```bash
python manage.py test
```

17 tests covering load/unload success and conflict paths, role permission denial, and auth. All passing as of this commit.

## Hosting (Render)

`render.yaml` defines a free Render web service plus a free Render-managed Postgres database. To deploy:

1. Push this repo to GitHub (already done for the submission).
2. On [render.com](https://render.com), **New → Blueprint**, point it at this repo. Render reads `render.yaml` and provisions both the web service and the database together.
3. After the first deploy, set the three `EVAL_*_PASSWORD` values in the service's Environment tab (marked `sync: false` in `render.yaml` so they're never committed) — pick disposable passwords, 12-128 chars, no whitespace.
4. Once the UI is deployed (see its README), update `CORS_ALLOWED_ORIGINS` on this service to the real UI origin and redeploy.
5. `start.sh` runs `migrate` and `seed_demo` on every boot — safe to redeploy repeatedly; `seed_demo` never duplicates data.

### Local vs. hosted — material differences

| | Local evaluation | Hosted (Render) |
| --- | --- | --- |
| Database | SQLite file at `SQLITE_PATH` | Managed Postgres, via `DATABASE_URL` (takes priority over `SQLITE_PATH` when set) |
| Static files | Served by `runserver` directly | Collected by `collectstatic` and served via WhiteNoise (`start.sh` runs this on boot) |
| Process model | `runserver` (dev server, single-threaded) | `gunicorn` (production WSGI server) |
| TLS | None (plain HTTP on 127.0.0.1) | Terminated by Render's proxy; `SECURE_PROXY_SSL_HEADER` tells Django to trust `X-Forwarded-Proto` |
| Cold starts | None | Render's free web service spins down after ~15 min idle; first request after that takes ~30-60s |
| Free Postgres lifetime | N/A | Render's free database is deleted after 30 days — fine for this submission's ~2-week evaluation window, but not for long-term use |

## Known limitations

- No rate limiting or audit log export is implemented beyond the `PalletMovement` table.
- `createsuperuser` is **not** part of the role workflow — all demo/admin accounts should be created via `seed_demo` or the `/api/users/` endpoint so they get a `UserProfile` with a role.
