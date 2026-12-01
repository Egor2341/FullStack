FROM python:3.12.15-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

RUN pip install --no-cache-dir --upgrade pip

COPY src/backend/requirements.prod.txt src/backend/requirements.ci.txt /requirements/


FROM base AS production-dependencies

RUN pip install --no-cache-dir -r /requirements/requirements.prod.txt


FROM base AS test

RUN pip install --no-cache-dir -r /requirements/requirements.ci.txt

COPY src/backend/app/ /workspace/src/backend/app/
COPY src/backend/pytest.ini src/backend/.black src/backend/.flake8 /workspace/src/backend/
COPY tests/backend/ /workspace/tests/backend/
COPY tests/__init__.py /workspace/tests/__init__.py

CMD ["sh", "-c", "python -m black --config src/backend/.black --check src/backend/app tests/backend && python -m flake8 --config src/backend/.flake8 src/backend/app && python -m pytest -c src/backend/pytest.ini tests/backend/unit tests/backend/integration"]


FROM production-dependencies AS runtime

WORKDIR /app

COPY src/backend/app/ /app/
COPY src/backend/entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh

EXPOSE 8000

CMD ["/entrypoint.sh"]
