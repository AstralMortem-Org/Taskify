# syntax=docker/dockerfile:1.10
# Build context: backend/ (compose sets `context: ..`).
ARG PYTHON_VERSION=3.14

FROM ghcr.io/astral-sh/uv:0.13.12 AS uv

# ---- Dependencies (cached layer; only re-runs when the lockfile changes) ----
FROM python:${PYTHON_VERSION}-slim AS build
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
RUN --mount=from=uv,source=/uv,target=/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# ---- Development / CI image: dev deps, uv, sources and tests ----
FROM build AS dev
COPY --from=uv /uv /bin/uv
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PATH=/app/.venv/bin:$PATH
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project
COPY . .

# ---- Production image: no uv, no tests, non-root ----
FROM python:${PYTHON_VERSION}-slim AS prod
ENV PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    PATH=/app/.venv/bin:$PATH
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY alembic.ini gunicorn.conf.py ./
COPY src ./src
# Precompiled bytecode: faster worker boot. Code stays root-owned (read-only for app).
RUN python -m compileall -q src
USER app
EXPOSE 8000 9100
CMD ["gunicorn"]
