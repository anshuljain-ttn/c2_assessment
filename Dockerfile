FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY knowledge_assistant ./knowledge_assistant
COPY scripts ./scripts
COPY data/sample_docs ./data/sample_docs

ENV PYTHONPATH=/app
ENV DATA_DIR=/app/data/sample_docs
ENV INDEX_DIR=/app/data/index
ENV AUDIT_LOG_PATH=/app/logs/audit.jsonl

EXPOSE 8000

CMD ["sh", "-c", "python scripts/build_index.py && uvicorn knowledge_assistant.api:app --host 0.0.0.0 --port 8000"]