FROM pytorch/pytorch:2.6.0-cuda12.4-cudnn9-runtime
WORKDIR /app
COPY requirements.txt requirements.txt
COPY jobs/finetune/requirements-training.txt requirements-training.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-training.txt PyYAML==6.0.2 \
    && groupadd -g 10001 app && useradd -u 10001 -g 10001 --create-home app \
    && mkdir -p /data /output && chown 10001:10001 /data /output
COPY schemas /app/schemas
COPY services/__init__.py /app/services/__init__.py
COPY services/scorer /app/services/scorer
COPY jobs /app/jobs
COPY rubrics /app/rubrics
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/output/hf-cache
USER 10001:10001
ENTRYPOINT ["python", "-m", "jobs.finetune.train"]
