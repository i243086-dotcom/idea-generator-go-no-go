FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /app
COPY services/orchestrator ./services/orchestrator
COPY schemas ./schemas
RUN pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.34.0 pydantic==2.10.4 httpx==0.28.1
USER app
EXPOSE 8000
CMD ["uvicorn","services.orchestrator.app:app","--host","0.0.0.0","--port","8000"]
