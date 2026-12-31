# ─── Runtime ──────────────────────────────────────────────────────────────────
# Application code only: no tests, no test or lint tools, and no models: they
# are fetched into the volume at /models when they are needed first.
FROM python:3.12-slim AS runtime

# ONNX Runtime reports its use to Microsoft unless it is told not to
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ORT_DISABLE_TELEMETRY=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# a new volume gets the owner of the folder it is mounted on
RUN mkdir /models && chown 1000:1000 /models
VOLUME /models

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
