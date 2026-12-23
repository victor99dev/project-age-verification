# =====================================================================
# Age Verification API — Dockerfile multi-stage (CPU, sem GPU)
# =====================================================================

# ---------- Stage 1: dependências e aplicação ----------
# WORKDIR igual ao estágio final (/app) para os shebangs dos scripts
# do venv (#!/app/.venv/bin/python) continuarem válidos após o COPY.
FROM python:3.12-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

RUN pip install --no-cache-dir uv

# Camadas de cache: dependências primeiro, código depois
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY . .
RUN uv sync --frozen --no-dev

# Modelos ONNX (YuNet + MiniFASNet): baixados com hash verificado no build
# (docs/MODEL_SELECTION.md). age-v1.onnx vem embutido no pacote age-and-gender.
RUN uv run --no-sync python scripts/download_models.py

# ---------- Stage 2: runtime enxuto ----------
FROM python:3.12-slim AS runtime

# libgomp1: requerida pelo onnxruntime (inferência CPU)
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app \
    && useradd --system --gid app --home /app app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
# Projeto instalado em modo editable pelo uv: o .pth aponta para /app/src
COPY --from=builder /app/src /app/src
COPY --from=builder /app/alembic.ini /app/alembic.ini
COPY --from=builder /app/migrations /app/migrations
# Modelos de inferência baixados no estágio builder (CPU, sem GPU)
COPY --from=builder /app/models /app/models

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=12 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3).status==200 else 1)"

# Migrações antes de servir
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn presentation.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
