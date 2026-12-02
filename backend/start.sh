#!/bin/sh
set -eu
if [ -z "${DATABASE_URL:-}" ]; then
  DATABASE_URL="postgresql+psycopg://arth:$(cat /run/workspace-secrets/db-password)@db:5432/arth"
fi
if [ -z "${SECRET_KEY:-}" ]; then
  SECRET_KEY="$(cat /run/workspace-secrets/jwt-key)"
fi
export DATABASE_URL SECRET_KEY
if [ "${1:-}" = "worker" ]; then
  exec python -m app.services.worker
fi
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
