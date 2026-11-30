#!/usr/bin/env bash
# Runs once, on first start with an empty data volume (docker-entrypoint-initdb.d).
set -euo pipefail

: "${PEOPLEDESK_APP_PASSWORD:?PEOPLEDESK_APP_PASSWORD must be set}"

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v app_password="$PEOPLEDESK_APP_PASSWORD" <<'SQL'
CREATE ROLE peopledesk_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD :'app_password';
SQL
