FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY backend/pyproject.toml /app/pyproject.toml
COPY backend/app /app/app
COPY config /config

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

ENV SEED_CONFIG_PATH=/config/seed_sources.yaml

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
