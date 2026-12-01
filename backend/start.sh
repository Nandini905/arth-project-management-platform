#!/bin/sh
set -eu
if [ -z "${SECRET_KEY:-}" ]; then
  umask 077
  if [ ! -s /run/arth/jwt.key ]; then
    python -c 'import secrets; print(secrets.token_urlsafe(48))' > /run/arth/jwt.key
  fi
  SECRET_KEY=$(cat /run/arth/jwt.key)
  export SECRET_KEY
fi
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
