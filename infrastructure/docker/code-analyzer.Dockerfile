# Dockerfile for ECS Fargate Container Worker
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies & C/C++ parsers
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libxml2-dev \
    libxslt1-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app /app/app

ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "app.parsers.code_parser"]
