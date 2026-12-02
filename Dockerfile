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


FROM backend-dependencies AS backend

WORKDIR /app
COPY src/backend/app/ /app/
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]


FROM nginx:1.27.5-alpine@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10 AS app

COPY src/frontend/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-build /workspace/src/frontend/dist/ /usr/share/nginx/html/
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]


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
