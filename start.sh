#!/usr/bin/env bash
# Render start command. Runs migrations and the idempotent demo seed on
# every boot (safe - seed_demo never duplicates data), then serves with
# gunicorn. Collects static files for whitenoise/the Django admin.
set -euo pipefail

python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_demo
exec gunicorn config.wsgi:application --bind 0.0.0.0:"${PORT:-8000}"
