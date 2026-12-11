# TP6 : image finale en deux étapes (dépendances, puis exécution minimale).
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /build

COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

# PyTorch CPU pour le moteur d'embeddings du RAG.
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch
COPY requirements-rag.txt .
RUN pip install -r requirements-rag.txt
RUN pip check

ENV HF_HOME=/opt/huggingface \
    HF_HUB_DISABLE_TELEMETRY=1
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('ibm-granite/granite-embedding-107m-multilingual').float()"

COPY pyproject.toml README-PAQUET.md ./
COPY src/sentiment_app ./src/sentiment_app
RUN pip install --no-deps .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    MODEL_PATH=/models/sentiment.joblib \
    HF_HOME=/opt/huggingface \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /data/chroma \
    && chown -R appuser:appuser /data
WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=appuser:appuser /opt/huggingface /opt/huggingface
COPY api ./api
COPY llm ./llm
COPY rag ./rag
COPY data/corpus ./data/corpus

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
