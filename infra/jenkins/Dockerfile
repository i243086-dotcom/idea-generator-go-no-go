FROM python:3.12.10-slim-bookworm AS python
FROM docker:29-cli@sha256:4e60c31615e83523afbb59773b25d055c0da9edcd5f80a4c6a6eebad49de1a25 AS docker_cli
FROM jenkins/jenkins:lts-jdk21@sha256:161ec15b027ea80911256552191034bf2aaede1aa39dd06ca1fef60d9b585be5
USER root
COPY --from=python /usr/local /usr/local
RUN apt-get update && apt-get install -y --no-install-recommends libsqlite3-0 libffi8 libexpat1 docker.io \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-dev.txt requirements-rag.txt /opt/p4-dependencies/
RUN python3.12 -m venv /opt/p4-venv && /opt/p4-venv/bin/pip install --no-cache-dir -r /opt/p4-dependencies/requirements.txt -r /opt/p4-dependencies/requirements-dev.txt
RUN curl -fsSL https://dl.k8s.io/release/v1.36.4/bin/linux/amd64/kubectl -o /usr/local/bin/kubectl \
    && curl -fsSL https://dl.k8s.io/release/v1.36.4/bin/linux/amd64/kubectl.sha256 -o /tmp/kubectl.sha256 \
    && echo "$(cat /tmp/kubectl.sha256)  /usr/local/bin/kubectl" | sha256sum --check \
    && chmod 755 /usr/local/bin/kubectl && rm /tmp/kubectl.sha256
ENV PATH=/opt/p4-venv/bin:$PATH
USER jenkins
RUN jenkins-plugin-cli --plugins workflow-aggregator credentials-binding git pipeline-stage-view
COPY infra/jenkins/bootstrap.groovy /usr/share/jenkins/ref/init.groovy.d/p4-bootstrap.groovy
COPY --from=docker_cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker_cli /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
