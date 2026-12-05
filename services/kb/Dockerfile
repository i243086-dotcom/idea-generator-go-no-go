FROM python:3.12.10-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt requirements-rag.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements-rag.txt
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements-rag.txt
COPY config/rag-models.json /build/config/rag-models.json
COPY scripts/prepare_rag_models.py /build/scripts/prepare_rag_models.py
RUN python scripts/prepare_rag_models.py --output /models

FROM python:3.12.10-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RAG_MODEL_DIR=/opt/models
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
WORKDIR /app
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /var/lib/ingestion && chown 10001:10001 /var/lib/ingestion
COPY --from=build /wheels /wheels
COPY requirements.txt requirements-rag.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements-rag.txt && rm -r /wheels
COPY --from=build /models /opt/models
COPY config/rag-models.json /app/config/rag-models.json
COPY schemas /app/schemas
COPY services/__init__.py /app/services/__init__.py
COPY services/common /app/services/common
COPY services/kb /app/services/kb
COPY jobs /app/jobs
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "services.kb.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
