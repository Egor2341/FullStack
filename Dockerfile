# syntax=docker/dockerfile:1

FROM node:20.20.2-bookworm-slim@sha256:2cf067cfed83d5ea958367df9f966191a942351a2df77d6f0193e162b5febfc0 AS node-base

WORKDIR /workspace/src/frontend
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci


FROM node-base AS frontend-build

COPY src/frontend/ ./
ARG VITE_BASE_API_URL=/api
ENV VITE_BASE_API_URL=${VITE_BASE_API_URL}
RUN npm run build


FROM python:3.12.15-slim-bookworm@sha256:6a0e06f5ba0b373d051aabd3fffb9b873f27f9a2a3a14bcbe37dee6f0e3bbc70 AS python-base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir --upgrade pip
COPY src/backend/requirements.prod.txt src/backend/requirements.ci.txt /requirements/


FROM python-base AS backend-dependencies

RUN pip install --no-cache-dir -r /requirements/requirements.prod.txt


FROM postgres:15.19-bookworm@sha256:19b8449e2187e8a174b40c8832a7ed9da45813b74c2779b1c614e7e7d0ee47f0 AS postgres-binaries
FROM docker.io/pgsty/silo:RELEASE.2026-09-16T00-00-00Z@sha256:635197cb9f36d01bee221d34d1c7d7960f6a95c48b0b6c01d99cd13bdae51a46 AS silo-binary


FROM backend-dependencies AS app

RUN set -eux; \
    echo '#!/bin/sh\nexit 101' > /usr/sbin/policy-rc.d; \
    chmod +x /usr/sbin/policy-rc.d; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl nginx postgresql-15; \
    sed -i 's/^# en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen; \
    locale-gen; \
    rm -f /usr/sbin/policy-rc.d; \
    rm -rf /var/lib/apt/lists/* /var/lib/postgresql/15/main

COPY --from=postgres-binaries /usr/lib/postgresql/15/ /usr/lib/postgresql/15/
COPY --from=postgres-binaries /usr/share/postgresql/15/ /usr/share/postgresql/15/
COPY --from=postgres-binaries /usr/share/postgresql/postgresql.conf.sample /usr/share/postgresql/postgresql.conf.sample
COPY --from=silo-binary /usr/bin/silo /usr/bin/silo

COPY src/backend/app/ /app/
COPY --from=frontend-build /workspace/src/frontend/dist/ /usr/share/nginx/html/
COPY docker/app-nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/app-entrypoint.sh /usr/local/bin/app-entrypoint
RUN rm -f /etc/nginx/sites-enabled/default && \
    sed -i 's/\r$//' /usr/local/bin/app-entrypoint && \
    chmod +x /usr/local/bin/app-entrypoint

ENV DB_HOST=127.0.0.1 \
    DB_PORT=5432 \
    DB_USER=postgres \
    DB_PASSWORD=postgres \
    DB_NAME=treasurydb \
    JWT_SECRET_KEY=change_me \
    MINIO_ENDPOINT=127.0.0.1:9000 \
    MINIO_PUBLIC_ENDPOINT=localhost:9000 \
    MINIO_USER=minioadmin \
    MINIO_PASSWORD=minioadmin \
    MINIO_SECURE=false \
    MINIO_PUBLIC_SECURE=false \
    MINIO_REGION=us-east-1 \
    MINIO_BUCKET=receipts \
    CORS_ORIGINS=http://localhost:8080 \
    PUBLIC_BASE_URL=http://localhost:8080 \
    PGDATA=/var/lib/postgresql/data

VOLUME ["/var/lib/postgresql/data", "/data"]
EXPOSE 80 8000 9000 9001
HEALTHCHECK --interval=10s --timeout=5s --retries=20 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

ENTRYPOINT ["/usr/local/bin/app-entrypoint"]


FROM backend-dependencies AS tests

COPY --from=node-base /usr/local/ /usr/local/
RUN pip install --no-cache-dir -r /requirements/requirements.ci.txt

WORKDIR /workspace
COPY src/backend/app/ /workspace/src/backend/app/
COPY src/backend/pytest.ini src/backend/.black src/backend/.flake8 /workspace/src/backend/
COPY src/frontend/ /workspace/src/frontend/
COPY tests/ /workspace/tests/
RUN cd /workspace/src/frontend && npm ci

COPY docker/tests-entrypoint.sh /usr/local/bin/tests-entrypoint
RUN sed -i 's/\r$//' /usr/local/bin/tests-entrypoint && chmod +x /usr/local/bin/tests-entrypoint

ENV TESTCONTAINERS_RYUK_DISABLED=true
ENTRYPOINT ["/usr/local/bin/tests-entrypoint"]
