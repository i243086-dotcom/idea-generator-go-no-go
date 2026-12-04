FROM python:3.12.10-slim-bookworm AS build
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:3.12.10-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home app
COPY --from=build /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && rm -r /wheels
COPY schemas /app/schemas
COPY services/__init__.py /app/services/__init__.py
COPY services/common /app/services/common
COPY services/profile /app/services/profile
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "services.profile.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
