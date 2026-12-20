FROM python:3.12-slim

LABEL org.opencontainers.image.title="RailMind AI"
LABEL org.opencontainers.image.description="Agentic AI-powered railway monitoring system"
LABEL org.opencontainers.image.authors="Lorena Gutierrez Jimenez"

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt && \
    python -m pip check

COPY app.py .
COPY src/ ./src/
COPY tests/ ./tests/
COPY .streamlit/config.toml ./.streamlit/config.toml

COPY data/knowledge_base/railway_knowledge.json \
    ./data/knowledge_base/railway_knowledge.json

RUN mkdir -p \
    data/raw \
    data/processed \
    data/knowledge_base/chroma_db \
    logs

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=5)"

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]