#!/bin/sh
set -eu

PG_BIN=/usr/lib/postgresql/15/bin
PGDATA=${PGDATA:-/var/lib/postgresql/data}

mkdir -p "$PGDATA" /data
chown -R postgres:postgres "$PGDATA"

if [ ! -s "$PGDATA/PG_VERSION" ]; then
  echo "Initializing PostgreSQL 15..."
  su postgres -s /bin/sh -c "$PG_BIN/initdb -D '$PGDATA' --auth-local=trust --auth-host=scram-sha-256"
fi

echo "Starting PostgreSQL..."
su postgres -s /bin/sh -c "$PG_BIN/pg_ctl -D '$PGDATA' -o '-c listen_addresses=127.0.0.1' -w start"

su postgres -s /bin/sh -c "$PG_BIN/psql --set=ON_ERROR_STOP=1 --command \"ALTER USER postgres PASSWORD '${DB_PASSWORD:-postgres}'\""
if ! su postgres -s /bin/sh -c "$PG_BIN/psql --tuples-only --command \"SELECT 1 FROM pg_database WHERE datname='${DB_NAME:-treasurydb}'\"" | grep -q 1; then
  su postgres -s /bin/sh -c "$PG_BIN/createdb '${DB_NAME:-treasurydb}'"
fi

echo "Starting S3-compatible storage..."
MINIO_ROOT_USER="${MINIO_USER:-minioadmin}" \
MINIO_ROOT_PASSWORD="${MINIO_PASSWORD:-minioadmin}" \
  /usr/bin/silo server /data --console-address ":9001" &
SILO_PID=$!

echo "Applying database migrations..."
cd /app
alembic -c alembic.ini upgrade head

echo "Starting backend and frontend..."
uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$SILO_PID" 2>/dev/null || true
  su postgres -s /bin/sh -c "$PG_BIN/pg_ctl -D '$PGDATA' -m fast stop" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

nginx -g "daemon off;"
