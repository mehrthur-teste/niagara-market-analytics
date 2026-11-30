#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
if [[ ! -f 'Task 2 Test Data and Queries.sql' || ! -f market-demo/app.py ]]; then
  echo "Extract the entire project before running this script. Keep the assignment SQL file beside market-demo." >&2
  exit 1
fi
cd market-demo

if [[ ! -d .venv ]]; then
  if command -v py >/dev/null && py -3.12 -V >/dev/null 2>&1; then
    py -3.12 -m venv .venv
  elif command -v python3 >/dev/null && python3 -V >/dev/null 2>&1; then
    python3 -m venv .venv
  elif command -v python >/dev/null && python -V >/dev/null 2>&1; then
    python -m venv .venv
  else
    echo "Install Python 3.12, reopen the terminal, and try again." >&2
    exit 1
  fi
fi

if [[ -f .venv/Scripts/python.exe ]]; then
  python_cmd=.venv/Scripts/python.exe
else
  python_cmd=.venv/bin/python
fi
if [[ ! -f "$python_cmd" ]]; then
  echo "The .venv directory does not contain a usable Python interpreter. Rename it and rerun." >&2
  exit 1
fi
"$python_cmd" -m pip install --disable-pip-version-check -r requirements.txt

if [[ -z "${DATABASE_URL:-}" ]]; then
  export PGHOST="${PGHOST:-127.0.0.1}" PGPORT="${PGPORT:-5432}" PGUSER="${PGUSER:-postgres}"
  if [[ -z "${PGPASSWORD:-}" && -t 0 ]]; then
    read -rs -p "PostgreSQL password for $PGUSER (Enter to use configured authentication): " PGPASSWORD
    echo
    if [[ -n "$PGPASSWORD" ]]; then export PGPASSWORD; else unset PGPASSWORD; fi
  fi
  "$python_cmd" - <<'PY'
import sys
import psycopg

try:
    with psycopg.connect(dbname="postgres", autocommit=True, connect_timeout=5) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname='niagara_demo'").fetchone():
            try:
                db.execute("CREATE DATABASE niagara_demo")
            except psycopg.errors.DuplicateDatabase:
                pass
except psycopg.Error as error:
    sys.exit(f"PostgreSQL setup failed. Check the service, login and database creation privileges.\n{error}")
PY
  export DATABASE_URL='dbname=niagara_demo'
fi

port="${DEMO_PORT:-8765}"
echo "Dashboard: http://127.0.0.1:$port"
echo "API documentation: http://127.0.0.1:$port/docs"
exec "$python_cmd" -m uvicorn app:app --host 127.0.0.1 --port "$port"
