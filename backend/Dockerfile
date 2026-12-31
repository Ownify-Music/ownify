# ─── Extension parts ──────────────────────────────────────────────────────────
# Module folders come from the build context "extensions" (the repository's
# extensions/ folder); only their backend parts and backend tests are kept,
# and the runtime dependencies a part lists in its requirements.txt.
FROM python:3.12-slim AS extension-parts

COPY --from=extensions . /src
RUN mkdir -p /out/app /out/tests /out/requirements \
    && for part in /src/*/backend; do \
        [ -f "$part/__init__.py" ] || continue; \
        name=$(basename "$(dirname "$part")"); \
        mkdir -p "/out/app/$name" && cp -r "$part" "/out/app/$name/backend"; \
        if [ -f "$part/requirements.txt" ]; then \
            cp "$part/requirements.txt" "/out/requirements/$name.txt"; \
        fi; \
        if [ -d "/src/$name/tests/backend" ]; then \
            mkdir -p "/out/tests/$name/tests" \
            && cp -r "/src/$name/tests/backend" "/out/tests/$name/tests/backend"; \
        fi; \
    done

# ─── Builder ──────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        g++ \
        gcc \
        python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
COPY --from=extension-parts /out/requirements ./extension-requirements
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt \
    && for file in extension-requirements/*.txt; do \
        [ -f "$file" ] || continue; \
        pip install --no-cache-dir --prefix=/install -r "$file"; \
    done

# ─── Runtime ──────────────────────────────────────────────────────────────────
# Application code and migrations only: no tests, no test or lint tools.
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /install /usr/local

WORKDIR /app

COPY app ./app
COPY --from=extension-parts /out/app ./extensions
COPY alembic/ ./alembic/
COPY alembic.ini .

RUN chown -R 1000:1000 /app
USER 1000:1000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ─── Test (docker build --target test) ────────────────────────────────────────
# The runtime image plus pytest / ruff and the test suite.
FROM runtime AS test

USER root
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
COPY --from=extension-parts /out/tests ./extensions
COPY pytest.ini ./pytest.ini
RUN chown -R 1000:1000 /app
USER 1000:1000

# ─── Production (default target — the last stage) ─────────────────────────────
# Starts as root only to create the data folders, then drops to PUID:PGID
# (docker-entrypoint.sh).
FROM runtime AS production

USER root
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/docker-entrypoint.sh \
    && chmod 0755 /usr/local/bin/docker-entrypoint.sh

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
