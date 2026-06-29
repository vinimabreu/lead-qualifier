# Minimal image for running lead-qualifier as a batch step
# (Cloud Run Job, Kubernetes Job, ECS task, or plain CLI in CI).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --upgrade pip && pip install .

ENTRYPOINT ["lead-qualifier"]
CMD ["--help"]
