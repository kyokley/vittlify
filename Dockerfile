ARG BASE_IMAGE=python:3.10-slim-bullseye

FROM ${BASE_IMAGE} AS base
ENV VIRTUAL_ENV=/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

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

RUN uv sync --frozen --no-dev --no-install-project --active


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

COPY . /code
WORKDIR /code

CMD ["gunicorn", "-b", "0.0.0.0:8000", "--access-logfile", "-", "--log-file", "-", "--error-logfile", "-", "config.wsgi:application"]
