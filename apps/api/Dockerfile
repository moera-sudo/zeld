# SPDX-License-Identifier: AGPL-3.0-or-later
FROM ghcr.io/astral-sh/uv:0.11 AS uv

FROM python:3.15-slim
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY . .
RUN useradd --system --no-create-home zeld && mkdir /data && chown zeld /data
USER zeld
ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --loop uvloop --http httptools"]
