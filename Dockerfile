FROM ghcr.io/astral-sh/uv:python3.13-alpine AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev


FROM python:3.13-alpine

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY main.py ./

ENV PATH="/app/.venv/bin:$PATH" \
    CONFIG_PATH=/etc/tuya-exporter/config.yaml

EXPOSE 9000

ENTRYPOINT ["python", "main.py"]
