FROM ghcr.io/astral-sh/uv:0.10.0 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --locked --no-dev
COPY api/fooda ./fooda
COPY contracts/demo-catalog.json /app/contracts/demo-catalog.json
COPY contracts/izipizi-catalog.json /app/contracts/izipizi-catalog.json
CMD [".venv/bin/uvicorn", "fooda.main:app", "--host", "0.0.0.0", "--port", "8000"]
