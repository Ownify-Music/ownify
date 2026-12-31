# ─── Extension parts ──────────────────────────────────────────────────────────
# Module folders come from the build context "extensions" (the repository's
# extensions/ folder); only their bot parts, bot texts and bot tests are kept —
# never a module's Mini App part.
FROM python:3.12-slim AS extension-parts

COPY --from=extensions . /src
RUN mkdir -p /out/app /out/tests \
    && for part in /src/*/tg_bot; do \
        [ -f "$part/__init__.py" ] || continue; \
        name=$(basename "$(dirname "$part")"); \
        mkdir -p "/out/app/$name" && cp -r "$part" "/out/app/$name/tg_bot"; \
        for texts in "/src/$name"/locales/*/common.ftl "/src/$name"/locales/*/bot.ftl; do \
            [ -f "$texts" ] || continue; \
            locale=$(basename "$(dirname "$texts")"); \
            mkdir -p "/out/app/$name/locales/$locale" \
            && cp "$texts" "/out/app/$name/locales/$locale/"; \
        done; \
        if [ -d "/src/$name/tests/tg_bot" ]; then \
            mkdir -p "/out/tests/$name/tests" \
            && cp -r "/src/$name/tests/tg_bot" "/out/tests/$name/tests/tg_bot"; \
        fi; \
    done

# ─── Runtime ──────────────────────────────────────────────────────────────────
# Application code only: no tests, no test or lint tools.
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY --from=extension-parts /out/app ./extensions
# the shared text catalogs (build context "locales"), without the Mini App's
COPY --from=locales . ./locales
RUN rm -f locales/*/mini_app.ftl locales/GLOSSARY.txt

RUN chown -R 1000:1000 /app
USER 1000:1000

CMD ["python", "-m", "app.main"]

# ─── Test (docker build --target test) ────────────────────────────────────────
# The runtime image plus pytest / ruff and the test suite.
FROM runtime AS test

USER root
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
COPY --from=extension-parts /out/tests ./extensions
COPY pytest.ini ./pytest.ini
RUN chown -R 1000:1000 /app
USER 1000:1000

# ─── Production (default target — the last stage) ─────────────────────────────
FROM runtime AS production
