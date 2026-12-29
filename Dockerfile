# syntax=docker/dockerfile:1
FROM astral/uv:0.13.13 AS uv

FROM python:3.13.18-slim-trixie AS base

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN uv sync --locked --no-dev --no-install-project

FROM base
# Headless Chrome, below, measures and takes a picture of the slides. Liberation has the metrics of Arial and
# Helvetica, the fonts of the slide theme, and it has the Vietnamese letters.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY decks decks
# The folder of the local file storage, for a container without S3.
RUN mkdir projects && chown app:app projects
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 LANG=C.UTF-8 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
# The Chrome of the installed Playwright version, with the system libraries that it needs.
RUN playwright install --with-deps --only-shell chromium && rm -rf /var/lib/apt/lists/*
USER app
EXPOSE 8000
# One worker: the locks and the slide writers are in the memory of the process.
# On a stop, an open chat stream gets 10 seconds. Then it is cancelled, and its turn is stored.
CMD ["uvicorn", "decks.api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--timeout-graceful-shutdown", "10"]
