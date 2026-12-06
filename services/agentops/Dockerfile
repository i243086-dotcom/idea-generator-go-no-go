FROM python:3.12.10-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:3.12.10-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /var/lib/agentops /var/lib/orchestrator \
    && chown -R 10001:10001 /var/lib/agentops /var/lib/orchestrator
COPY --from=build /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && rm -r /wheels
COPY schemas /app/schemas
COPY config/engine-v1.json /app/config/engine-v1.json
COPY services/__init__.py /app/services/__init__.py
COPY services/common /app/services/common
COPY services/agentops /app/services/agentops
COPY rubrics /app/rubrics
COPY services/scorer/core.py /app/services/scorer/core.py
COPY services/ideation/app.py /app/services/ideation/app.py
COPY services/validators/app.py /app/services/validators/app.py
ENV TRACE_STORE=/var/lib/agentops/traces.jsonl ORCHESTRATOR_STORE=/var/lib/orchestrator/state.sqlite3
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "services.agentops.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
