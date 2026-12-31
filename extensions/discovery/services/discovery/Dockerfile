# ─── Runtime ──────────────────────────────────────────────────────────────────
# Application code only: no tests, no test or lint tools. It writes nothing, so
# it runs as an ordinary user from the start.
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

USER 1000:1000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8100/health', timeout=4)"]

CMD ["uvicorn", "app.main:app", "--factory", "--host", "0.0.0.0", "--port", "8100"]

# ─── Test (docker build --target test) ────────────────────────────────────────
FROM runtime AS test

USER root
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
COPY pytest.ini ./pytest.ini
RUN chown -R 1000:1000 /app
USER 1000:1000

# ─── Production (default target — the last stage) ─────────────────────────────
FROM runtime AS production
