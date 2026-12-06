FROM python:3.12.10-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt
FROM python:3.12.10-slim-bookworm
WORKDIR /app
RUN groupadd -g 10001 app && useradd -u 10001 -g 10001 --no-create-home app
COPY --from=build /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && rm -r /wheels
COPY schemas /app/schemas
COPY services/__init__.py /app/services/__init__.py
COPY services/common /app/services/common
COPY services/scorer/contracts.py /app/services/scorer/contracts.py
COPY services/scorer/__init__.py /app/services/scorer/__init__.py
COPY services/validators /app/services/validators
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "services.validators.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
