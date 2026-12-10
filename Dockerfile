FROM node:22-alpine AS dashboard
WORKDIR /dashboard
COPY dashboard/package*.json ./
RUN npm ci
COPY dashboard/ ./
RUN npm run build

FROM python:3.11-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CHROMA_DIR=/app/chroma
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

FROM base AS test
COPY requirements-dev.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
CMD ["pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS app
COPY rag/ rag/
COPY ingest/ ingest/
COPY api/ api/
COPY evals/ evals/
COPY redteam/ redteam/
COPY data/ data/
COPY --from=dashboard /dashboard/dist dashboard/dist
RUN useradd --create-home app && mkdir -p chroma evals/runs redteam/runs && chown -R app chroma evals/runs redteam/runs
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
