# syntax=docker/dockerfile:1.7
# Imagens fixadas por digest (linux/amd64 e linux/arm64). Atualize somente em tarefa própria.
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.9.17@sha256:5cb6b54d2bc3fe2eb9a8483db958a0b9eebf9edff68adedb369df8e7b98711a2
ARG PYTHON_IMAGE=python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7

FROM ${UV_IMAGE} AS uv

FROM ${PYTHON_IMAGE} AS document-runtime
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

FROM document-runtime AS builder

COPY --from=uv /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_NO_CACHE=1
WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

FROM builder AS test
RUN uv sync --frozen --all-groups --no-install-project
ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp
COPY manage.py ./
COPY config ./config
COPY base ./base
COPY modules ./modules
USER 10001:10001
CMD ["python", "-m", "pytest", "-p", "no:cacheprovider"]

FROM document-runtime AS runtime
LABEL org.opencontainers.image.version="0.2.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:${PATH}" \
    DJANGO_SETTINGS_MODULE=config.settings \
    TMPDIR=/tmp

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /app/media /app/var \
    && chown -R app:app /app

WORKDIR /app

COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app manage.py ./
COPY --chown=app:app config ./config
COPY --chown=app:app base ./base
COPY --chown=app:app modules ./modules

USER 10001:10001

EXPOSE 8000

STOPSIGNAL SIGTERM

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
