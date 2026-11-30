FROM node:22-bookworm-slim AS web-build
WORKDIR /app
COPY web/package.json web/package-lock.json ./web/
RUN cd web && npm ci
COPY web ./web
COPY contracts ./contracts
RUN cd web && npm run build

FROM ghcr.io/astral-sh/uv:0.10.0 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --locked --no-dev
COPY api/fooda ./fooda
COPY contracts /app/contracts
COPY --from=web-build /app/web/dist /app/web/dist
ENV FOODA_DB_PATH=/data/fooda.sqlite3
CMD ["sh", "-c", "exec .venv/bin/uvicorn fooda.hosted:app --host 0.0.0.0 --port ${PORT:-8000}"]
