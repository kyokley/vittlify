ARG BASE_IMAGE=python:3.10-slim-bullseye
# Pinned: uv versions can change lock semantics, breaking --frozen reproducibility
ARG UV_VERSION=0.12.3
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM ${BASE_IMAGE} AS base
ENV VIRTUAL_ENV=/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

COPY --from=uv /uv /uvx /bin/

RUN apt-get update && \
        apt-get upgrade -y && \
        apt-get install -y --no-install-recommends \
            postgresql-common \
            libffi-dev \
            libpq-dev \
            g++ \
            && \
        rm -rf /var/cache/apt/* /var/lib/apt/lists/*

WORKDIR /code
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-group dev --no-install-project --active


FROM base AS dev
ENV VIRTUAL_ENV=/venv
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

RUN apt-get update && \
        apt-get install -y ripgrep

WORKDIR /code

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --active


FROM base AS prod
ENV VIRTUAL_ENV=/venv
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# uv was only needed to build the dev/prod dependency layers
RUN rm -f /bin/uv /bin/uvx

COPY . /code
WORKDIR /code

CMD ["gunicorn", "-b", "0.0.0.0:8000", "--access-logfile", "-", "--log-file", "-", "--error-logfile", "-", "config.wsgi:application"]
